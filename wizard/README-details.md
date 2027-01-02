# The wizard: the builder's details

This is the builder's document for the wizard. The guide beside it,
[README.md](README.md), is what the owner reads and decides from; where the two differ, the
guide is right and this file is to be corrected. Of the wizard, these are built, and their
sections say what is true of them as built:
[The project and its tools](#the-project-and-its-tools), with the build and the seams;
the inputs of [the trials](#how-the-trials-and-measurements-are-run), both trials and the
geometry the second tried ([The geometry, in a worker](#the-geometry-in-a-worker));
[The panel as a whole](#the-panel-as-a-whole);
[Every request: headers, answers and retrying](#every-request-headers-answers-and-retrying);
who the user is and the configuration, as phase 2 has them ([The configuration in use](#the-configuration-in-use),
[The configuration and the table of settings](#the-configuration-and-the-table-of-settings));
[What the browser keeps](#what-the-browser-keeps), `signInTrip` with it; the trip itself
in its phase 2 form ([Signing in and signing out](#signing-in-and-signing-out)); the
worker's reading of a part and its picture ([The geometry, in a worker](#the-geometry-in-a-worker));
[What the wizard reports about itself](#what-the-wizard-reports-about-itself);
[The Parts step](#the-parts-step); [The Settings step](#the-settings-step) with advanced settings;
[The Layout step](#the-layout-step); [Progress streams](#progress-streams);
[The Preview step](#the-preview-step) with [the layer preview](#the-layer-preview);
[The Send step](#the-send-step) in its phase 2 form; [When a user comes back](#when-a-user-comes-back)
but for the printer's row; and [Reloading for a new version](#reloading-for-a-new-version):
every item of phase 2 in [By phase](#by-phase) but item 19, which needs a second release. Of
phase 5, items 1 to 8 are built, against the fake front servers: the fake front servers' printer
requests, following a delivery job ([Progress streams](#progress-streams), the exception for the
printer's polling in [Retrying](#retrying)) and [The printer-status icon](#the-printer-status-icon)
with the printer details, each as its "As built" paragraph under
[The printer, from phase 5](#the-printer-from-phase-5) says; [Pairing a printer](#pairing-a-printer)
with unpairing, as its "As built" paragraph says; [The Send step](#the-send-step) with a printer,
with [When Send is not offered](#when-send-is-not-offered), as "As built, phase 5" under The Send
step says; [After Send](#after-send) and [A print that has gone quiet](#a-print-that-has-gone-quiet),
each as its "As built" paragraph says; and the printer's row of
[When a user comes back](#when-a-user-comes-back) with [The user's last print](#the-users-last-print),
as "As built, phase 5" there says; and item 9, the joined walk over the real front server and the
real relay with the connector and the simulated printer, built against the simulated printer and
unproven at the H2S. Item 10, the paired printer's name on the Layout step's figures line, is
replaced by stage 2's figures line of sizes only and will not be built. Of printer delivery after the first prints, items 11 to 16 are built against the fake front
servers (the print card's ticks, "not known yet" and the wait in the printer's words; the card
for a user who did not send the print; one line for how a print ended; Stop print; the nozzle
turning Send off; "Print from"), in the sections named there. Of a printer that cannot be connected to, items 17 to
22 are built against the fake front servers, in
[A printer that cannot be connected to](#a-printer-that-cannot-be-connected-to). Of the last print's
ending, item 23 is built against the fake front servers, in
[The last print's ending](#the-last-prints-ending). What waits for the real printer is in "What waits for the real printer" under
[Phase 5, the real printer](#phase-5-the-real-printer).
Of phase 3, everything its item in [By phase](#by-phase) lists is built against the fake front
servers, each as its "As built, phase 3" paragraph says: the page's home, a trip that failed and the
quiet moment ([Signing in and signing out](#signing-in-and-signing-out)), and [Sign-out](#sign-out); with the
command that measures progress through the hosts
([How the trials and measurements are run](#how-the-trials-and-measurements-are-run)).
Of phase 4, everything its item in [By phase](#by-phase) lists is built against the fake front
servers and the fake Onshape's page, as "As built, phase 4" under
[Inside Onshape's panel](#inside-onshapes-panel-phase-4) says, with the panel's rows of
[The configuration in use](#the-configuration-in-use) and [The Parts step](#the-parts-step) and the third
source of the build in [The project and its tools](#the-project-and-its-tools); the joined run
with the real front server is unit JOIN's. It met real Onshape on Sun 2026-12-06; what that use
changed is built against the fakes, as the end of [Phase 4, inside Onshape](#phase-4-inside-onshape)
says, with [Retrying](#retrying) as built for the one policy.
Of stage 1 of [the plan before other Onshape groups](../docs/plans/2026-12-17-before-other-groups-plan.md),
the configuration read is built (Thu 2026-12-17) against the fake front servers and joined with
the real front server and slice service, as item 24 under
[Before other Onshape groups, stage 1](#before-other-onshape-groups-stage-1) lists it:
[The configuration and the table of settings](#the-configuration-and-the-table-of-settings) and
[The profile's value of a setting](#the-profiles-value-of-a-setting), the
choice kept by id in [The configuration in use](#the-configuration-in-use), the Filament menu with no colour in
[The Settings step](#the-settings-step), the configuration's ids and the filament changes in
[Submitting a plate](#submitting-a-plate) and [What the browser keeps](#what-the-browser-keeps).
Of stage 2, several printers and the configuration area are built (Thu 2026-12-17) against the
fake front servers and the fake host, and joined with the real front server, relay and printer
connector against two simulated printers, as item 25 under
[Before other Onshape groups, stage 2](#before-other-onshape-groups-stage-2) lists it:
[The configuration area](#the-configuration-area) with For download and
[The Printers section](#the-printers-section);
[The printers list and which printer a plate is for](#the-printers-list-and-which-printer-a-plate-is-for);
the configuration per plate in [The configuration and the table of settings](#the-configuration-and-the-table-of-settings);
[Filament, Printer and Nozzle](#filament-printer-and-nozzle) on the Settings step; the summary's
third line and the gear in [The header](#the-header); the figures line and the centre move in
[What is on the step](#what-is-on-the-step); [The printer choice](#the-printer-choice) at the Send
step; the "As built, several printers" paragraphs of [The printer-status icon](#the-printer-status-icon)
and [A printer that cannot be connected to](#a-printer-that-cannot-be-connected-to); the page lines
of several printers in [What the wizard reports about itself](#what-the-wizard-reports-about-itself);
`single` and `PATCH` in [What every request carries](#what-every-request-carries); and the stored
plate's target and `lastPrinter` in [What the browser keeps](#what-the-browser-keeps). The page
slices for the plate's own printer type and nozzle.
Of [the import's build](#the-imports-build), built Fri 2027-01-01:
[Import from Bambu Studio or Orca Slicer](#import-from-bambu-studio-or-orca-slicer).
Of stage 3, the screens that edit filaments, profiles and the history are built (Sun 2026-12-20)
against the fake front servers and the fake host, the History's save, Download and Put back from
a file joined with the real front server, as item 26 under
[Before other Onshape groups, stage 3](#before-other-onshape-groups-stage-3) lists it:
[Stage 3's sections and the host](#stage-3s-sections-and-the-host),
[A filament's section and Add a filament](#a-filaments-section-and-add-a-filament),
[A profile's screen and its advanced settings](#a-profiles-screen-and-its-advanced-settings) and
[The History](#the-history) in the configuration area; the Filament tab and Save as profile in
[Advanced settings](#advanced-settings) ("As built, stage 3"); and
[A plate that is open when the configuration changes](#a-plate-that-is-open-when-the-configuration-changes)
with `filament_overrides_flows` in
[The configuration and the table of settings](#the-configuration-and-the-table-of-settings).
Of the printer choice, the configuration in use, the Printer menu, the last printer and the header are
built against the fake front servers, as
[The printer choice's build](#the-printer-choices-build) lists.
Of the user documentation, the help icon and the help overlay are built (Mon 2026-12-21, not yet
shipped) against the rendered help texts and joined with the real front server for the help
link, as the item under [The user documentation](#the-user-documentation) lists it:
[The help icon and the help overlay](#the-help-icon-and-the-help-overlay) with `docs-links.js`
and the pictures command, the help lines in
[What the wizard reports about itself](#what-the-wizard-reports-about-itself), and `docs-pictures`
in [The project and its tools](#the-project-and-its-tools).
The owner's review of phase 2 (Wed 2026-12-02), items 1 to 9 and 27, is built in the Parts step,
the Settings step and advanced settings as their sections say, each departure from the mockup
listed under [Departures on the owner's order](#departures-on-the-owners-order); and items 15,
17, 20 and 21: the slicing card with the time taken and no time left
([The slicing card](#the-slicing-card)), the Send step's shorter message with no printer paired
([When Send is not offered](#when-send-is-not-offered)), [Sizes](#sizes) with the part's limits
of 7,864,320 bytes and 157,284 triangles, and the two kinds of failure with the service's words
and the walk over every sentence file
([Who writes the sentences of a failure](#who-writes-the-sentences-of-a-failure)).
Everything else here is the design to build in later phases: every screen, state and message of the guide, in
the builder's terms, with the names the guide leaves out (requests, fields, error codes,
constants, stored records, tests), the figures, the tests each part needs, and an order in
which to build phase 2.

The **wizard** is the code in the browser. It talks to one thing only, the **front
server**, everything behind PenguinSlicer's one address ([its guide](../front/README.md)).
Every request and answer between the two is fixed by
[the contract between the wizard and the front server](../contracts/wizard-front-server.md),
and every shape that passes through it by the data contracts it names:
[the configuration](../contracts/configuration.md), [the part set](../contracts/part-set.md),
[the plate configuration](../contracts/plate-configuration.md),
[the table of settings](../contracts/settings-table.md),
[the error report](../contracts/error-report.md),
[the progress report](../contracts/progress-report.md) and
[the sliced file](../contracts/sliced-file.md). Where this file and a contract differ on a
name or a shape, the contract is right. From phase 4 the **Onshape integration**, the
component that makes PenguinSlicer work inside Onshape, hands the wizard the parts a user
picks there.

The phases are those of [the plan](../docs/plans/penguin-slicer-plan.md): phase 2, one
machine, parts from files, no sign-in and no printer; phase 3, hosted, with Onshape
sign-in; phase 4, inside Onshape's panel; phase 5, the real printer.

**How this file cites its sources.**

- "[decision N](../docs/mockups/print-wizard/DECISIONS.md#every-decision)" is numbered
  decision N of the mockup's decisions, version 8; "M18" is a question of
  [its "Please react to these"](../docs/mockups/print-wizard/DECISIONS.md#please-react-to-these),
  and "fake N" an item of
  [its "What is fake and could mislead"](../docs/mockups/print-wizard/DECISIONS.md#what-is-fake-and-could-mislead).
  A screen with a decision number follows that decision except where
  [Where this guide departs from the mockup's decisions](#where-this-guide-departs-from-the-mockups-decisions)
  says otherwise. A screen with no number is one the guide designed and the mockup never
  drew ([Screens designed in the guide](#screens-designed-in-the-guide)).
- A request is named by its method and path in the contract (`POST /api/slices`); an error
  code by its full name (`slice.busy`).
- "Open:" starts a line that names an item the guide or a contract leaves undecided or
  unmeasured, with a link to it. Do not build past it: build what the line says is safe and
  leave the rest.
- A name marked *proposed* (a constant, a stored record, a module, a test) is the builder's
  to choose. Names of requests, headers, fields and error codes are the contracts' and carry
  no mark. Every sentence in quotation marks is one the user reads, copied from the guide;
  a sentence another component writes is quoted as an example of its kind.

## Contents

- [Terms used below](#terms-used-below)
- [Constants](#constants)
- [The requests the wizard makes](#the-requests-the-wizard-makes)
- [The mockup: what is taken over and what is not](#the-mockup-what-is-taken-over-and-what-is-not)
- [The panel as a whole](#the-panel-as-a-whole)
- [Who writes the sentences of a failure](#who-writes-the-sentences-of-a-failure)
- [Every request: headers, answers and retrying](#every-request-headers-answers-and-retrying)
- [Progress streams](#progress-streams)
- [Signing in and signing out](#signing-in-and-signing-out)
- [The configuration in use](#the-configuration-in-use)
- [The configuration and the table of settings](#the-configuration-and-the-table-of-settings)
- [The configuration area](#the-configuration-area)
- [The printers list and which printer a plate is for](#the-printers-list-and-which-printer-a-plate-is-for)
- [The Parts step](#the-parts-step)
- [The Settings step](#the-settings-step)
- [The Layout step](#the-layout-step)
- [The geometry, in a worker](#the-geometry-in-a-worker)
- [The Preview step](#the-preview-step)
- [The layer preview](#the-layer-preview)
- [The Send step](#the-send-step)
- [The printer, from phase 5](#the-printer-from-phase-5)
- [When a user comes back](#when-a-user-comes-back)
- [Reloading for a new version](#reloading-for-a-new-version)
- [What the browser keeps](#what-the-browser-keeps)
- [Inside Onshape's panel and in a tab](#inside-onshapes-panel-and-in-a-tab)
- [Browsers](#browsers)
- [Accessibility](#accessibility)
- [Security](#security)
- [What the wizard reports about itself](#what-the-wizard-reports-about-itself)
- [What the other components must still provide](#what-the-other-components-must-still-provide)
- [Performance targets](#performance-targets)
- [The project and its tools](#the-project-and-its-tools)
- [How it is tested](#how-it-is-tested)
- [How the trials and measurements are run](#how-the-trials-and-measurements-are-run)
- [By phase](#by-phase)
- [Where this guide departs from the mockup's decisions](#where-this-guide-departs-from-the-mockups-decisions)
- [Screens designed in the guide](#screens-designed-in-the-guide)
- [Open items](#open-items)

## Terms used below

The plan's terms, the architecture's ([the architecture](../docs/architecture.md#terms))
and the guide's ([its terms](README.md#the-terms-this-guide-uses)) hold here. The ones this
file leans on:

- The **page** is the wizard as loaded in one browser tab or in Onshape's panel; the
  **panel** is the area it draws in.
- The **browser's storage** is the storage a browser gives a page that outlasts a refresh
  and a closed tab, kept for each browser and each address. What the wizard keeps there
  belongs to the signed-in user.
- A **plate** is the printer's bed and everything on it; each tab works with a plate of its
  own, named in the code by its **plate id** (the plate configuration's `plate_id`). A
  **stored plate** is a plate's record in the browser's storage.
- A **group** is the users who share one configuration and one printer; the **current
  group** is the one the user works in now. Every sentence a user reads says "Onshape group"
  (`YOUR_GROUP`, "your Onshape group"), never "group" alone. Advanced settings' collapsible
  sets of settings are **setting groups**, so that "group" has one meaning.
- The **user key** is the signed-in user's Onshape id, which the front server takes from
  the cookie. The page never names a user in a request.
- The **part store** is the slice service's cache of uploaded parts, each named by the user
  key, the SHA-256 hash of its bytes and its units label.
- A **slice job** is one plate configuration being sliced; a **submission** is one
  `POST /api/slices`, named by its `submission_id`. A **delivery job** is one sliced file on
  its way to one printer. The panel never says "job": it says "a slice", "a print", "a
  sliced plate".
- The **sliced file's details** are the object of that name in the contract
  ([The sliced file's details](../contracts/wizard-front-server.md#the-sliced-files-details)):
  the summary, the size, and the moment of expiry.
- A **progress stream** is one connection on which the page follows a slice job or a
  delivery job ([Progress streams](#progress-streams)).
- A **quiet retry** is a retry the user does not see for the first 20 seconds, as the
  contract defines it
  ([Retrying](../contracts/wizard-front-server.md#retrying-and-why-every-request-is-safe-to-repeat)).
- A **quiet moment** is one with no pointer down; no menu, joined box or confirmation open;
  and no field being typed in.
- The ways the panel says something are the guide's six: **notification**, **message**,
  **card**, **joined box**, **line** and **confirmation**
  ([How the panel tells the user something](#how-the-panel-tells-the-user-something)). The
  **panel line** is the one line under the step tabs.
- The **worker** is the second thread on which every heavy geometric job runs
  ([The geometry, in a worker](#the-geometry-in-a-worker)).
- The **fake clock** is the one clock every timer of the page reads, which a test moves;
  the **fake front server** is the stand-in a test drives, which answers, holds, drops or
  repeats each request and each event in the order the test sets. No test of the wizard
  uses the wall clock or a real network.

## Constants

Every figure the page is held to, in one place, read through the fake clock where it is a
time. Most are names in the page's code. Of the rest, `STALE_S` and `OFFLINE_S` are printer
delivery's figures, which the page reads from the answers and never times itself;
`MAX_SLICED_FILE_MB`, `FPS_GRAPHICS_CARD`, `FIRST_LAYER_S` and `POINTER_LINE_PX` are
figures the measurements and the style sheet hold the page to, not names in its code (the pointer
line's 11 px is the mockup's style sheet's). The names are the builder's (*proposed*) except those the plate configuration's
contract fixes (`MAX_*`, `MARGIN_MM`, `SPACING_*`). As built, the figures of the panel, of
retrying and of a part's picture (`PANEL_MIN_PX` to `PANEL_LINE_PASSING_S`, `ROW_SLOW_S` to
`ATTEMPT_TIMEOUT_S` with `ONSHAPE_TRIES`, `PICTURE_CSS_PX`, `PART_COLOURS`, `MAIN_THREAD_HOLD_MS`), of progress
streams (`STREAM_REOPEN_FAIL_S`, `STREAM_SILENT_S`, `POLL_S`) and of submitting a plate
(`MAX_PLATE_CONFIGURATION_BYTES`, `PART_MISSING_TRIES`, `SLICED_FILE_KEEP_S`,
`RECONNECTED_LINE_S`), of reloading (`RELOAD_IDLE_S`) and of the printer (`PRINTER_POLL_S`,
`DETAILS_OPEN_MS`, `DETAILS_CLOSE_MS`, `NEWS_WINDOW_H`, `EXACT_WITHIN_S`, `PAIRING_RATE_LIMIT_FALLBACK_S`) are in `wizard/src/page-constants.js`; `MAX_PART_BYTES`, `MAX_PART_TRIANGLES`, `MAX_PARTS` and
`MAX_INSTANCES` in `wizard/src/geometry/constants.js`; `PLATE_UNUSED_H` is in `wizard/src/storage.js`, `REPORTS_PER_MIN`
in `wizard/src/reports.js`, `HEARTBEAT_MS` in `wizard/src/hold-meter.js`; and the geometry's in
`wizard/src/geometry/constants.js` and, for the picture, `wizard/src/geometry/picture.js`.

| Name | Figure | What it bounds | From |
|---|---|---|---|
| `PANEL_MIN_PX` | 320 | The narrowest panel, with no sideways scroll | The plan |
| `WIDTH_TABS_PX`, `WIDTH_FIGURES_PX`, `WIDTH_COLUMNS_PX` | 480, 520, 680 | The three widths at which the layout changes, each including itself | [decision 6](../docs/mockups/print-wizard/DECISIONS.md#whole-panel) |
| `TOOLTIP_DELAY_MS` | 150 | Rest before a tooltip shows | [decision 63](../docs/mockups/print-wizard/DECISIONS.md#whole-panel) |
| `TOOLTIP_EDGE_PX` | 6 | Least gap between a tooltip and the panel's edge | [decision 63](../docs/mockups/print-wizard/DECISIONS.md#whole-panel) |
| `DETAILS_OPEN_MS`, `DETAILS_CLOSE_MS` | 150, 300 | The printer details opening on rest, closing after the pointer leaves | [decision 44](../docs/mockups/print-wizard/DECISIONS.md#the-printer-status-icon) |
| `PANEL_LINE_PASSING_S` | 8 | The panel line's passing use, when the user does not move ("a few seconds"; the mockup's own 8) | [decision 3](../docs/mockups/print-wizard/DECISIONS.md#whole-panel) |
| `ROW_SLOW_S` | 4 | A part's row says "Taking longer than usual; still trying…" | [decision 17](../docs/mockups/print-wizard/DECISIONS.md#parts-step-step-1) |
| `RETRY_QUIET_S` | 20 | Failed retries before the panel line shows | The guide |
| `RETRY_TOTAL_S` | 300 | Retrying in all, before "could not be reached"; also the resubmitting while the slice service stops | The guide |
| `RETRY_FIRST_WAIT_S`, `RETRY_RATIO`, `RETRY_MAX_WAIT_S` | 1, 1.414, 60 | The waits between attempts, each the one before it times the ratio, from the first to the ceiling (1, 1.4, 2, 2.8, 4, 5.7, 8, 11, 16, 23, 32, 45, then 60); a page whose `<meta name="penguinslicer-retry-first-wait-s">` holds seconds above zero, which the front server writes only when its `PENGUIN_RETRY_FIRST_WAIT_S` is given (a joined run that waits on no real time), grows from that instead (`retry.js`, `retryFirstWaitOf` and `setRetryFirstWaitS`, set once by `main.js`) | [The policy of Sun 2026-12-06](../docs/specs/2026-12-06-phase-4-after-first-use-design.md#retrying-one-policy), rules 1 and 2; [the contract](../contracts/wizard-front-server.md#the-wizards-built-files) |
| `RETRY_SPREAD` | 0.1 | A random spread on each wait, up to a tenth either way, so that many pages do not retry in step after a restart | The policy, rule 1 |
| `RETRY_WINDOW_ATTEMPTS`, `RETRY_WINDOW_S` | 12, 60 | The most attempts one failing request makes in any 60 seconds, whatever wakes it | The policy, rule 8 |
| `RETRY_LONG_WAIT_S` | 15 | While the wait before the next attempt is longer than this, the amber line offers Try now and Stop | The policy, rule 9 |
| `ONSHAPE_TRIES` | 3 | The tries of a request that spends a call to Onshape: every attempt the front server received, but a `front.too_many_requests` | The policy, rule 5 |
| `PICKS_AT_ONCE` | 3 | Inside Onshape's panel, the most picks sent to the front server at once (`onshape-panel.js`'s `atOnce`); a further click waits its turn | The fixes after the second use, Sun 2026-12-06 |
| `ATTEMPT_TIMEOUT_S`, `UPLOAD_ATTEMPT_TIMEOUT_S` | 15, 60 | An attempt whose headers do not arrive in this time from sending, or whose body then brings no bytes for this time, counts as failed ("the time the builder sets" in the contract) | This file |
| `STREAM_REOPEN_FAIL_S` | 20 | A progress stream failing to reopen this long counts as a failed request | The guide |
| `STREAM_SILENT_S` | 45 | An open progress stream carrying nothing, not even a comment line, this long counts as failed | The guide; three times the front server's 15 seconds |
| `POLL_S` | 2 | Asking for the latest progress report in place of a stream ("every second or two") | The guide |
| `PART_MISSING_TRIES` | 2 | The times one submission's missing parts are uploaded again; a third `slice.part_missing` is shown as a failure | This file |
| `RECONNECTED_LINE_S` | 5 | The slicing card's line "Reconnected at …" stays this long | The mockup's |
| `PRINTER_POLL_S` | 10 | Asking for the printer's status (phase 5), within the user's 120 status requests a minute; a page whose `<meta name="penguinslicer-printer-poll-s">` holds seconds above zero, which the front server writes only when its `PENGUIN_PRINTER_POLL_S` is given (a joined run that waits on no real time), asks that often instead (`printer.js`, `pollSecondsOf`) | [The contract](../contracts/wizard-front-server.md#get-apiprinter--the-printers-status) |
| `PAIRED_POLL_S` | 1 | Asking for the printer's status in the tab that has just paired, until its state is no longer `not_heard_from`; a page whose own interval is shorter (the tag above) keeps its own, so the asking is never slower after a pairing | [The contract](../contracts/wizard-front-server.md#get-apiprinter--the-printers-status) |
| `PAIRED_POLL_FOR_S` | 30 | The longest the tab that paired asks every `PAIRED_POLL_S`; then at the page's own interval again | [The contract](../contracts/wizard-front-server.md#get-apiprinter--the-printers-status) |
| `RELOAD_IDLE_S` | 120 | Time since the user last interacted before a reload for a new version | The guide; the contract |
| `PLATE_UNUSED_H` | 12 | A stored plate no tab holds, unused this long, is dropped; a new tab takes up only a plate used more recently | The guide |
| `SLICED_FILE_KEEP_S` | 7,200 | Two hours: the page's rule for telling the two "unknown" rows of a returning page apart | The guide |
| `NEWS_WINDOW_H` | 12 | The news window: the badge, the ending at the head of the plate-clear line, the sender's card of the last print and the last-print note; each module takes it as the setting `newsWindowMs` | [The design of Mon 2026-12-07](../docs/specs/2026-12-07-last-print-and-printer-state-design.md), "News"; [decision 60](../docs/mockups/print-wizard/DECISIONS.md#the-users-last-print-version-7) |
| `EXACT_WITHIN_S` | 40 | A last ending's time is exact when the print was last heard going at most this long before its end was read | The contract's "When it ended" |
| `PAIRING_RATE_LIMIT_FALLBACK_S` | 60 | The pairing form, or Send, off after a `429` `delivery.rate_limited` whose `Retry-After` is missing or cannot be read: the longest the contract names (1 to 60) | This file |
| `CONNECTION_CHANGE_KEEP_S` | 600 | The longest the tab keeps the value of a change of the access code or the IP address it sent, and sends it again ([A printer that cannot be connected to](#a-printer-that-cannot-be-connected-to)) | The contract's "What the tab does", the relay's 10 minutes |
| `STALE_S`, `OFFLINE_S` | 40, 120 | A print gone quiet; a printer Not connected. The page shows what `GET /api/printer` and the delivery job's reports say (`stale`, `offline`) and does not time these itself | Printer delivery's figures |
| `MAX_PART_BYTES`, `MAX_PART_TRIANGLES` | 7,864,320 (7.5 × 1,048,576), 157,284 (the most a binary STL holds in it: 84 + 50 × 157,284 = 7,864,284) | One part | [The plate configuration's limits](../contracts/plate-configuration.md#limits) |
| `MAX_PARTS`, `MAX_INSTANCES` | 25, 150 | Different parts, and instances, on one plate | The same |
| `MAX_PLATE_CONFIGURATION_BYTES` | 1,048,576 | One submission's body | [Limits in phase 2](../contracts/plate-configuration.md#limits-in-phase-2) |
| `MARGIN_MM`, `SPACING_MM`, `SPACING_RAFT_MM`, `SPACING_SUPPORTS_MM` | 3, 5, 8, 12 | The placement rules | [The plate configuration's limits](../contracts/plate-configuration.md#limits) |
| `MAX_SLICED_FILE_MB` | 50 | The largest sliced file kept: the slice service ends a slice whose file would be larger and the front server never returns one, so the page does not check it again | The slice service's and the front server's figure |
| `MAIN_THREAD_HOLD_MS` | 250 | The longest the main thread may be held | The guide |
| `PATCHES_MS` | 100 | Patches appear after selecting one instance | The guide |
| `AUTO_ORIENT_MS` | 1,000 | A new part lies its best way after it arrives | The guide |
| `ARRANGE_MS` | 2,000 | Arrange at 150 instances | The guide |
| `FPS_GRAPHICS_CARD`, `FPS_SOFTWARE` | 30, 10 | The Layout view and the layer preview while moving | The guide |
| `FIRST_LAYER_S` | 5 | The first layer drawn after the Preview step opens on a sliced plate | The guide |
| `PAGE_MEMORY_MB` | 1,024 | The page at the largest plate with the layer preview of a 14.1 MB sliced file | The guide ("under 1 GB") |
| `REPORTS_PER_MIN` | 4 | The page's reports about itself ("a few a minute"), in any 60 seconds | The guide; the front server has its own limit |
| `HEARTBEAT_MS` | 10 | The heartbeat that measures the main thread's longest hold | The second trial |
| `PICTURE_CSS_PX` | 44 | A part's picture on its row; drawn at the screen's density, up to three times (132 pixels) | [decision 18](../docs/mockups/print-wizard/DECISIONS.md#parts-step-step-1), the mockup's `.part-item .thumb` |
| `PART_COLOURS` | `#b4bf96`, `#d6a6c8`, `#9cc9b0`, `#d6c08f`, `#c9a0a0`, `#e0b090`, `#b0b0b0` | A part's colour in its picture and in the Layout view, by its place on the plate, in turn; each at least 30 (CIEDE2000) from `SELECTED` and `SELECTED_BAD` and 25 from `BAD` (`tests/layout-colours.test.js`) | The mockup's parts, but for its `#9fb4c8`, `#b7a6d6` and `#8fc3d6` (19, 26 and 23 from the selection blue), replaced on the owner's order (feedback item 29) |
| `SELECTED`, `BAD`, `SELECTED_BAD` | `#2f81f7`, `#d1242f`, `#7a0f1a` | The Layout view's body colour of a selected instance, of one that breaks a rule, and of one that is both (`panel/layout-colours.js`) | The mockup's accent and danger; the selection colour and the darker red on the owner's order (feedback item 29) |
| `PATCH_REST`, `PATCH_HOVER` | 0.3, 0.75 | The face patches' opacity, white over the selection's blue, at rest and under the pointer | The mockup's blue patches at 0.22 and 0.55, made white on the owner's order (feedback item 29) |
| `BESIDE_GAP_MM` | 20 | How far right of the plate an instance waiting beside it stands | The second trial |
| `POINTER_LINE_PX` | 11 | The pointer line's text, the one text under 14 px | [The Terms](../docs/mockups/print-wizard/DECISIONS.md#terms) |
| `HULL_EPS_MM` | 1e-6 | A corner this close to the hull is on it: far below the rounding of a single-precision STL coordinate, so that no corner of a real part is left outside its hull (1e-3 mm left corners up to 0.006 mm out) | The second trial |
| `FACE_JOIN_DEG` | 0.06 | Hull triangles joined into one flat face ("a fraction of a degree") | [The note on hull faces](../docs/research/2026-11-21-lay-on-face-hull-faces.md) |
| `FLAT_GAP_MM`, `FLAT_TURN_DEG` | 0.01, 1 | What lies on a face: a strip of the hull within this distance of a larger neighbour's plane and this angle of its direction is part of that face; a triangle of the part this near a hull face is the part's own surface there | The second trial |
| `MIN_FACE_MM2`, `MAX_FACES`, `SLIVER_DEG` | 5, 254, 1 | Faces dropped as too small, beyond the largest 254, or with a sliver corner | The guide; the sliver angle from the note |
| `ROUND_SIDE_DEG` | 20 | A facet among its like (a face it reaches through faces bending less than this is at least half its size) | The guide |
| `BBOX_COVER_DEG` | 30, plus 0.5 for rounding | A bounding-box side with no kept face within this angle gets a patch | The guide; [M29](../docs/mockups/print-wizard/DECISIONS.md#please-react-to-these) |
| `REST_AREA_MM2`, `ON_THE_PLATE_MM`, `FIRST_LAYER_MM`, `FIRST_LINE_MM` | 0.01, 0.001, 0.3, 0.62 | A hull face is not offered when the part laid on it has under 0.01 mm² of its own faces within 0.001 mm of the plate and no disc 0.62 mm across fits in its section 0.15 mm up | The slice service's `slice.rests_on_an_edge`, its figures and the default process's first layer |
| `MIN_CONTACT_MM2` | 25 | A resting candidate counts for auto-orient; a flat face of the part this large is never dropped beside a hull face that bridges | The guide |
| `CONTACT_GAP_MM`, `OVERHANG_DEG` | 0.1, 45 | A triangle this close to the plate touches it; a downward triangle within this of straight down hangs over air | The mockup's score, kept |
| `HEIGHT_CHARGE_PER_MM`, `NO_CONTACT_PENALTY` | 0.01, 100 | Auto-orient's small charge for height and large penalty under `MIN_CONTACT_MM2` | The mockup's score, kept |
| `AS_MODELLED_MARGIN` | 0.05 | The part as modelled is kept when its cost is within this share of the best | The second trial |
| `PILE_GRID_MM`, `PILE_REFINE_MM` | 5, 1 | The pile packer's grid and refinement | The guide |
| `ARRANGE_CELL_MM`, `ARRANGE_SLACK_MM` | 0.5, 0.05 | Arrange's map of the plate in squares this wide; the room it leaves beyond the spacing | The second trial |
| `MENU_READ_GAP_MS` | 1,000 | The least time between two reads of the configuration started by the Filament or Profile menu opening (`wizard/src/opening.js`, the parameter `menuGapMs`) | [The editing design's details](../docs/specs/2026-12-15-editing-a-groups-configuration-design-details.md#the-configuration-button-and-the-area) ("at most once a second") |
| `DEFAULT_TARGET` | `Bambu Lab H2S 0.6 nozzle`, `high_flow` | The printer type and nozzle the configuration is worked out for until the plate has its own (`wizard/src/configuration.js`); the same as the rule's last fallback, `BUILT_IN_TARGET` (`wizard/src/printer-choice.js`) | The plan before other Onshape groups, decision 3 |
| `VALUES_ATTEMPT_S` | 30 | The one attempt of the fetch of a printer's serial number, IP address and access code; past the relay's own 15 s wait for the printer connector, so its `504` arrives first (`src/config/printers/printer-form.js`) | Stage 2's build (2W2) |
| `ADDITION_RESEND_FOR_S` | 600 | How long after the press Add a printer sends its addition again when two lists in a row lack it (`src/config/printers/add-printer-task.js`) | Several printers' details |
| `NAME_MAX`, `NOZZLES_MAX` | 40, 8 | A printer's or a printer connector's name in characters; the nozzles of one printer (`src/config/printers/printers-model.js`) | Several printers' details |
| `DIAMETER_TOLERANCE_MM` | 0.01 | Two nozzle diameters this close are one size (`src/printer-type.js`) | Stage 2's seams (2A) |
| `BUILT_IN_START` | `dpetg`, `dpetgstruct` | The ids of the filament and profile a new plate starts on, PETG · Structural, when the configuration offers them and they fit (`wizard/src/configuration.js`) | Stage 1's joins: listing by name must not move the start |

## The requests the wizard makes

Every request the page makes, in the contract's words, with the place in this file that
uses it and the phase that builds it. The page makes no other request, and never one to
another site.

| Request | For | Here | Phase |
|---|---|---|---|
| `GET /app` | The page; at `/` with `in=onshape`, the Connect page from phase 4 | [Signing in](#signing-in-and-signing-out) | 2 |
| `GET /assets/<file>` | The page's code, styles and fonts, all fetched at load | [Reloading](#reloading-for-a-new-version) | 2 |
| `GET /signin?return=…` | The trip to Onshape; in phase 2 it signs in the development identity at once | [Signing in](#signing-in-and-signing-out) | 2, 3 |
| `POST /api/signout`, then `GET /signed-out` | Sign out, outside Onshape | [Sign-out](#sign-out) | 3 |
| `GET /api/me` | The user, their `configurations` and `last_printer` | [The configuration in use](#the-configuration-in-use) | 2 |
| `GET /api/configurations` | The printer types for download of every configuration of the user's | [The order of the opening](#the-order-of-the-opening) | The printer choice |
| `GET /api/configuration?shape=new` | The merged configuration of the one the request names (format 2), with `name`, `revision` and `default_version`; without `shape=new`, the format 1 document a page of before reads | [The configuration](#the-configuration-and-the-table-of-settings) | 2; `shape=new` from stage 1 |
| `GET /api/settings-table?format=2` | The table of settings and the catalog's printer types and nozzles, each with its usable area; without `format=2`, format 1 with the process values | [The configuration](#the-configuration-and-the-table-of-settings) | 2; `format=2` from stage 1 |
| `POST /api/catalog/entries` | The catalog's entries for the configuration's catalog filaments on one printer type and nozzle: each filament profile and where it fits, the row of the table of layers, and the Orca print settings' values; acts for no group | [The configuration](#the-configuration-and-the-table-of-settings) | stage 1 |
| `POST /api/parts?units=…` | One part, checked and kept; answers its record | [Uploading a part](#uploading-a-part) | 2 |
| `POST /api/slices` | A plate configuration | [Submitting a plate](#submitting-a-plate) | 2 |
| `GET /api/slices/<slice>` | What became of a slice job; the fallback for its progress | [When a user comes back](#when-a-user-comes-back), [Progress streams](#progress-streams) | 2 |
| `GET /api/slices/<slice>/events` | A slice job's progress stream | [Progress streams](#progress-streams) | 2 |
| `GET /api/slices/<slice>/summary` | The sliced file's details | [The result](#the-result) | 2 |
| `GET /api/slices/<slice>/file` | The sliced file, for the layer preview and for Download | [The layer preview](#the-layer-preview), [The Send step](#the-send-step) | 2 |
| `POST /api/reports/failure`, `POST /api/reports/drawing` | The page's reports about itself | [What the wizard reports about itself](#what-the-wizard-reports-about-itself) | 2 |
| `GET /api/printer` | The printer's status, its current print and its last print | [The printer-status icon](#the-printer-status-icon) | 5 |
| `POST /api/printer/pairing`, `DELETE /api/printer/pairing` | Pair and unpair | [Pairing a printer](#pairing-a-printer) | 5 |
| `POST /api/printer/deliveries` | Send; from stage 2 naming the `printer` | [After Send](#after-send), [The Send step](#the-send-step) | 5 |
| `GET /api/printer/deliveries/<delivery>`, `…/events` | A delivery job's progress | [After Send](#after-send) | 5 |
| `POST /api/printer/deliveries/<delivery>/cancel` | Cancel sending | [After Send](#after-send) | 5 |
| `POST /api/printer/deliveries/<delivery>/stop-following` | Stop following, by the sender | [A print that has gone quiet](#a-print-that-has-gone-quiet) | 5 |
| `GET /api/printer/mine` | The user's live delivery job and last print, for a returning page | [When a user comes back](#when-a-user-comes-back) | 5 |
| `POST /api/printer/connection-change` | A new access code or IP address for a printer, from stage 2 naming the printer | [A printer that cannot be connected to](#a-printer-that-cannot-be-connected-to), [The Printers section](#the-printers-section) | 5 |
| `PUT /api/configuration` | A save of the configuration area: the Onshape group's differences, `based_on` and the save id | [The configuration area](#the-configuration-area) | stage 2 |
| `POST /api/profiles/check` | The check of a profile's changes for the plate's printer type and nozzle | [The Settings step](#the-settings-step), [The Send step](#the-send-step) | stage 2 |
| `GET /api/printers` | The printers list: printer connectors, printers, additions in hand and removals; with `?slice=` while the Send step shows a sliced plate | [The printers list](#the-printers-list) | stage 2 |
| `POST /api/printer/connectors`, `PATCH /api/printer/connectors/<id>`, `DELETE /api/printer/connectors/<id>?pairing=…` | Pair, rename and remove a printer connector | [The Printers section](#the-printers-section) | stage 2 |
| `POST /api/printer/printers`, `PATCH /api/printer/printers/<id>`, `DELETE /api/printer/printers/<id>` | Add, change (name, nozzles) and remove a printer | [The Printers section](#the-printers-section) | stage 2 |
| `GET /api/printer/printers/<id>/values` | A printer's serial number, IP address and access code, fetched once as its screen opens | [The Printers section](#the-printers-section) | stage 2 |
| `GET /api/catalog/offered` | The catalog filaments PenguinSlicer offers, for Add a filament's search; acts for no group | [A filament's section and Add a filament](#a-filaments-section-and-add-a-filament) | stage 3 |
| `GET /api/filament-values?alias=&printer=&nozzle_flow=` | One catalog filament's values, for advanced settings' Filament tab and a profile's advanced settings | [Advanced settings](#advanced-settings), [A profile's screen and its advanced settings](#a-profiles-screen-and-its-advanced-settings) | stage 3 |
| `GET /api/configuration/history`, `GET /api/configuration/history/<entry>`, `GET /api/configuration/history/<entry>/file` | The History's entries, one save's differences for Put back, and an entry's configuration file for Download and for the built-in default's version at Put back | [The History](#the-history) | stage 3 |
| `POST /api/configuration/file-preview` | What a file chosen for Put back from a file holds, checked as its save would be | [The History](#the-history) | stage 3 |
| `PUT /api/configuration` with `put_back` or `from_file` | The History's Put back and Put back from a file, sent by the History itself | [The History](#the-history) | stage 3 |

There is no request to cancel a slice job and none to read a user's groups again. From stage 2
the page reads `GET /api/printer` and pairs with `POST /api/printer/pairing` only against a front
server of before ([The printers list](#the-printers-list)). Every route stage 3's screens call
shipped with stage 1
([the contract's section](../contracts/wizard-front-server.md#the-configuration-format-2-its-history-and-the-catalog)).

## The mockup: what is taken over and what is not

[The mockup](../docs/mockups/print-wizard/index.html), version 8, is the reference for the
look: the wizard looks the same, with the same layout, elements, order, colours, type and
wording at each width; small differences of pixels are acceptable where there is a good
reason ([The mockup, this guide and Orca](README.md#the-mockup-this-guide-and-orca)). Its
scripts were faked, so the behaviour is built from the guide and this file. For the Layout
and Preview steps, where neither says what should happen, the behaviour is Orca's; an
implementer may read Orca's source to understand a method and never copies its code
(Orca is under the AGPL and PenguinSlicer under MIT).

| File of the mockup | What it carries | Taken over |
|---|---|---|
| [index.html](../docs/mockups/print-wizard/index.html), from `#wizard` down | The markup of every screen of the panel: `#wiz-header` (with `#pstat`, `#config-info`, `#stepbar`, `#step-why`, `#pstat-pop`), `#wiz-body` (`#wiz-summary`, `#chg-pop`, `#last-print`, `#notices`), each step's body, `#wiz-nav` (`#btn-back`, `#btn-next`, `#final-action`), `#advanced` | Its structure and wording, as the template of each screen. The rest of the file (`#scenario`, `#frame`, `#standalone`) is the mockup's stand-in page and is not taken |
| [css/panel.css](../docs/mockups/print-wizard/css/panel.css) | The panel's whole look: PenguinCAM's light theme, the header and the compact stepper, the printer-status icon and its details, the body and plate summary, notifications, each step, the panel's own tooltip, the Send step's cards, Back and Next, advanced settings, the wider panel | Taken over as the wizard's style sheet, the cheap way to match, its type and spacing since set by the type scale ([Type and spacing](#type-and-spacing)). Its rules are on the panel by container queries |
| [css/frame.css](../docs/mockups/print-wizard/css/frame.css) | The page around the panel: the scenario strip and the stand-in Onshape tab | Not taken |
| [js/wizard.js](../docs/mockups/print-wizard/js/wizard.js) | How each screen is put together and changes: the steps, advanced settings, the faked export, progress, the Send step, the printer-status icon | A reference for the look and order of each screen and state; the behaviour is this file's |
| [js/layout3d.js](../docs/mockups/print-wizard/js/layout3d.js) | The Layout view: selecting, dragging, the rotation handle, the patches, the view buttons, the gestures | A reference for how the gestures feel; rewritten against real parts, in the worker's terms |
| [js/plate.js](../docs/mockups/print-wizard/js/plate.js) | The placement rules and Arrange on the mock parts | A reference; its outlines were thinned to 40 points (fake 10) and are not to be kept |
| [js/hullfaces.js](../docs/mockups/print-wizard/js/hullfaces.js) | Faces on the hull, written from the project's own note | A reference for the method of [Finding the faces](#finding-the-faces-a-part-can-lie-on) |
| [js/preview3d.js](../docs/mockups/print-wizard/js/preview3d.js) | Faked toolpaths and a layer preview drawn as flat strips | The colours and the controls only; its method of drawing is known not to be good enough |
| [js/parts.js](../docs/mockups/print-wizard/js/parts.js), [js/settings.js](../docs/mockups/print-wizard/js/settings.js), [js/frame.js](../docs/mockups/print-wizard/js/frame.js) | The mock parts, a sample of settings, the stand-in Onshape tab | Not taken |

Each screen below names the mockup's decision it follows; its markup is the matching part
of `index.html` and its style the matching section of `css/panel.css`.

## The panel as a whole

**As built.** `wizard/src/index.html` is the mockup's markup from `#wizard` down, as far as the
panel as a whole (`#wiz-header` with `.brand`, `#config-info`, `#stepbar`, `#step-why`;
`#wiz-body` with `.summary-wrap`, `#wiz-summary`, `#chg-pop`, `#notices` and one
`section.step` for each step holding only its title; `#wiz-nav` with `#btn-back`, `#btn-next`
and `#final-action`; and `#advanced`, with the Settings step). The printer-status icon (`#pstat`,
in `.brand-row`, and `#pstat-pop` after `#step-why`) is phase 5's, built
([The printer-status icon](#the-printer-status-icon)), and each step's body comes with its step;
`tests/page.test.js` checks every id of the page is one of the mockup's, in the mockup's order,
apart from phase 3's and the owner's own, and the gear `#config-open` with the
configuration area's ids (`#config`, `#cfg-band`, `#cfg-line`, `#cfg-close`, `#cfg-menu`,
`#cfg-nav`, `#cfg-head`, `#cfg-body`), which come from the mockup of the plan before other
Onshape groups (`docs/mockups/before-other-groups/`). `wizard/src/css/panel.css` is
the mockup's style sheet with its type and spacing set by `wizard/src/css/type.css`
([Type and spacing](#type-and-spacing)), and
`wizard/src/css/wizard.css` holds only what the mockup never drew: the page's own background,
the panel line's amber and its link and button, the configuration's name as plain text, the
Send step's one button with both corners rounded, and the confirmation. `wizard/src/css/config.css`
holds the configuration area's rules, the menu of rows, the grey lines under the Settings step's
fields, the Send step's nozzle lines and the printer details' list, each taken from that later
mockup's `css/config.css`. The panel is drawn by
`wizard/src/panel/panel.js` from one store, `wizard/src/state.js` (the step, the configuration in use,
the configuration's `name`, the plate summary's figures, the Layout step's first problem and
whether the plate is sliced), so every part shows the same state; the later items fill the
store. Its parts are `panel/steps.js` (the five steps and the rule for a held click),
`panel/panel-line.js`, `panel/summary.js`, `panel/tooltips.js` and `panel/telling.js` (the six
ways of telling). `main.js` exports the running wizard (`wizard`: the version, the store, the
module that makes every request and the panel), which the browser tests reach by importing
the page's own entry module, never through a global. Tests: `tests/panel.test.js` without a
browser window (the passing line, the held click, the summary's lines, the tooltip's timing
and place) and `tests_browser/test_panel.py` in Chromium, on Playwright's fake clock
(`page.clock`), for everything below.

### Width, look and the three widths

- The panel is fluid, measured on the panel by container queries and never on the window,
  so dragging Onshape's panel wider changes the layout exactly as widening a window would
  ([decision 6](../docs/mockups/print-wizard/DECISIONS.md#whole-panel)). It works at 320 px
  with no sideways scroll and nothing cut off.
- The look is PenguinCAM's light theme
  ([decision 1](../docs/mockups/print-wizard/DECISIONS.md#whole-panel)), as `css/panel.css`
  holds it: background `#f6f8fa`, cards `#ffffff`, controls `#eef1f4`, lines `#d0d7de`, text
  `#1f2328` and `#5a6570`, accent `#2f81f7`; PenguinCAM's font stack (which starts with the
  system's font, so the panel differs slightly by system); buttons 8 by 12 px, radius 6 px;
  body padding 16 px; sizes, weights and white space as [Type and spacing](#type-and-spacing)
  says. Amber text is `#9a6700` (the borders keep `#d29922`), and a step tab's hover
  is light. The project documents' dark house style does not apply to the wizard.

| From | What changes | Mockup |
|---|---|---|
| 480 px | The step circles become named tabs. Advanced settings: the rail of section names in place of the accordion | [decision 3](../docs/mockups/print-wizard/DECISIONS.md#whole-panel), [decision 6](../docs/mockups/print-wizard/DECISIONS.md#whole-panel), [decision 12](../docs/mockups/print-wizard/DECISIONS.md#settings-step-step-2), [decision 13](../docs/mockups/print-wizard/DECISIONS.md#settings-step-step-2) |
| 520 px | The Send step's print figures (percent, layer, time left) in one row. The Layout and Preview views 4:3 instead of square | [decision 6](../docs/mockups/print-wizard/DECISIONS.md#whole-panel), [decision 25](../docs/mockups/print-wizard/DECISIONS.md#layout-step) |
| 680 px | The Send step in two columns | [decision 6](../docs/mockups/print-wizard/DECISIONS.md#whole-panel) |

The Parts step and the Settings step are one column at every width, at most 480 px wide and held
at the left (`section.step[data-step=parts]` and `[data-step=settings]` with `max-width: 480px`,
the mockup's two columns from 680 px and side-by-side menus from 480 px undone, in
`css/wizard.css`), as advanced settings' `.adv-col` is: the owner's order of Wed 2026-12-02
([departures on the owner's order](#departures-on-the-owners-order)). The 3D views and their
cards keep the panel's full width.

Tests: each width at its own figure and one pixel under it (320, 479, 480, 519, 520, 679,
680), every step rendered and checked for no sideways scroll; a panel resized across 480 px
keeps advanced settings' open and closed sections (built with advanced settings:
[Advanced settings](#advanced-settings)). As built, every step's panel as a whole is checked at the seven
widths, with no element reaching past the panel's right edge, and the step tabs below and
from 480 px and across a widening; `make -C wizard look` writes pictures of the panel beside
the mockup's at 320, 480, 520 and 680 px into `docs/orchestration/phase-2/look/wizard-2/`, with
an `index.html` that shows each pair side by side, for a person to look at.

### Type and spacing

Every font size, line height, weight and letter spacing of the panel is a token of
`wizard/src/css/type.css` (the owner's request of Tue 2026-12-22: a small number of consistent
patterns, so that the panel looks professional). `index.html` links it before `panel.css`; the
Connect page's `onshape/src/open/open.css`, which loads no other style sheet, copies the tokens
it uses under the same names. Five sizes serve the panel, each with its line height: micro 11/16,
small 12/16, body 14/20, lead 16/24 and title 18/24 (h2 22/28 and h1 30/36 are the documentation
site's); two weights, regular 400 and strong 600; one letter spacing, `--caps-spacing` 0.04em,
for capital labels. The same role always takes the same token, on every screen:

| Role | Token |
|---|---|
| A screen's title: a step's title, advanced settings', a configuration screen's (in its head from 480 px, in the band below), the help overlay's | title, strong |
| A section's heading inside a screen: "What it changes", "For download", advanced settings' section (the accordion's card and the column's head), the slicing card's and the print card's head and percentage, the busy printer's card, "Send again" | lead, strong |
| A box's own heading: the printer details' "Printers", "What to do", Save as profile's title, Print from, the count over Add a filament's rows, "Troubleshooting details" | body, strong |
| A capital label over a group: the configuration band's caption, FILAMENTS in the list and the menu, a setting group in advanced settings, a group in a menu of rows, the help overlay's kind | micro, strong, uppercase, `--caps-spacing` |
| Body text: sentences, a message's and a notification's text, the line under a screen's title, list rows, menu items, tabs, a popover's text, the tooltip, field values, buttons (all regular, the primary one too), a link alone on its line | body, regular |
| Emphasis inside body text: a part's or a printer's name, a message's first sentence, the current menu item, a figure's value, the header's "PenguinSlicer" | body, strong |
| Secondary text: field labels, hints and notes under a field, a refusal under a field, a row's second line, a figure's label, the plate summary, the step pills, the printer-status icon, the panel line, the Sign out line, a small button, a message's Details, advanced settings' units and "Profile 6 Reset" | small, regular |
| A link inside a line | the line's own |
| A count badge, the compact stepper's number, the print card's stage track, the labels over the 3D views | micro |

A glyph takes the token whose line height fits its box: × is title in its 24 px box, › and ▾
lead, the "?" body. Three glyphs whose box is smaller than any line height keep a value of their
own, each listed with its reason in `tests/type-scale.test.js` (`EXCEPTIONS`): the printer
glyph's corner badge (8 px in a 10 px circle), the badge beside a printer's name in the printer
details (a 14 px line in a 14 px circle) and the Layout view's face marks (a 14 px line in a
16 px square).

White space between text and blocks uses the steps 2, 4, 6, 8, 12, 16, 24 and 36 px, each
relationship always the same step: the panel's edges 16 (the header and footer bars 12 above and
below); a screen's title to what follows 12; block to block (fields, cards, message groups,
notifications) 12; a section heading 16 above and 8 below; row to row (parts, configuration
rows, history entries, stacked messages) 8; a label to its field and a field to its hint or
refusal 4; a sentence to the next inside a box and list item to list item 4; a box's actions or
Details after its sentences 8; the padding of messages, notifications and popovers 8 by 12 and of
cards 12; paragraphs in the help overlay 12; list indents 16. The inside of a control (a field's
or a button's padding, a pill's) keeps its own geometry, as do the 3D views, icon boxes and
borders.

`tests/type-scale.test.js` reads every `.css` under `wizard/src/css/` and `open.css` and fails,
naming file and line, on a `font-size`, `line-height`, `font-weight`, `letter-spacing`, `font` or
`font-family` whose value is not a token of `type.css` (or `inherit`, or an exception), on a size
set without its own line height in the same rule, on h2 or h1 in the panel, and on a copy in
`open.css` that differs from `type.css`. The mockup stays the reference for layout, elements,
order, colours and wording, and is never edited.

### The header

The same on every step ([decision 2](../docs/mockups/print-wizard/DECISIONS.md#whole-panel)):
the top line `.brand-row` with "PenguinSlicer" and, at its right, the help icon, the gear, which
opens the configuration area ([The configuration area](#the-configuration-area)), and the
printer-status icon; then the step tabs. No configuration is named here
([The configuration in use](#the-configuration-in-use)).

**The step tabs** ([decision 3](../docs/mockups/print-wizard/DECISIONS.md#whole-panel)).
From 480 px: number, name, and a check mark after a finished step's name; no tooltip.
Below 480 px: five numbered circles joined by a line, a check in each finished one, the
current one filled in the accent blue with its name beside it. Every circle is clickable;
every circle but the current one has its step's name as its tooltip ("3. Layout"), shown at
once on keyboard focus. A click goes to the step when every step before it allows it.

**The panel line**, one line under the tabs (`#step-why` in the mockup), has two uses.

| Use | Shows | Goes | Mockup |
|---|---|---|---|
| Passing | The step that holds a click on a tab, and why: "Layout first: 23 instances are closer than 12 mm with supports on." | At the user's next move, or after `PANEL_LINE_PASSING_S` | [decision 3](../docs/mockups/print-wizard/DECISIONS.md#whole-panel) |
| Lasting | The retry messages ([Retrying](#retrying)), with their link or button | When a request is answered | None: designed in the guide |

When both apply, the lasting use is shown and the passing one is not.

The line is drawn over the top of the body (`css/wizard.css`: `#step-why` absolute at the
header's lower edge, on the panel's white with a hairline under it), so `#wiz-header` keeps its
height when the line comes and goes, for a reason of any number of lines, and nothing in the body
moves; this departs from the mockup, whose line grows the header, because the Layout step's view
must never move on the page by itself. The line takes no press (`pointer-events: none`) but for
its link and button, so the press that ends the passing use reaches the view under it (tests:
`test_the_panel_line_coming_and_going_never_moves_the_view_and_the_handle_turns_at_the_next_press`,
at 320 and 680 px).

**The plate summary** ([decision 4](../docs/mockups/print-wizard/DECISIONS.md#whole-panel)).
On every step, the Parts step included, three lines (the third below), updated at once: "1 part · 1
instance"; then "PETG · Structural" and, while there are changes, the pill "+2 changes". A
filament or profile name too long is cut with an ellipsis, never wrapped, its full name its
tooltip; the pill is never cut; the second line is as tall as the pill without it. No plate
area, print time or grams. The pill is a button that opens the **change details**, a
joined box: one plain line for each change, "Quality › Resolution: 0.014 mm (profile 0.012
mm)", a setting with a quick change named in the quick change's words, "Others › Bed adhesion: Off
(profile Auto)"; closed by a click elsewhere, Escape or the pill again. Built in stage 2, a third
line `.sum-target` names the plate's target and the nozzle chosen, "Shop H2S · 0.6 mm High Flow
nozzle" (`SUMMARY_TARGET`), or "… · Nozzle not known" (`SUMMARY_NOZZLE_NOT_KNOWN`), then " · Textured PEI", the build
plate (`SUMMARY_BUILD_PLATE`), where the printer type gives a choice, a printer by
its name and a printer type by its model; a printer chosen at the Send step whose printer type
lacks the nozzle chosen is named in its place while it is held (`plate.heldTarget`,
[The Send step](#the-send-step)). With no printers list (a front server of phase 2) it names the
built-in default's printer type. Opening the printer
details closes it ([decision 44](../docs/mockups/print-wizard/DECISIONS.md#the-printer-status-icon)).
The section and label of each line come from the table of settings; "profile" is the
profile's value as [The profile's value of a setting](#the-profiles-value-of-a-setting)
defines it.

**Back and Next** at the bottom of every step: Next off until the step's rules pass, the
step saying why; a part still arriving never holds Next; Back off on the Parts step
([decision 5](../docs/mockups/print-wizard/DECISIONS.md#whole-panel)).

As built: the gear is `#config-open` ([The configuration area](#the-configuration-area)), and the panel's
`reloadConfiguration()` runs the opening's read of the configuration, given to the panel through
`panel.onReloadConfiguration` ([The configuration in use](#the-configuration-in-use)). The top line
and the summary are held on every step by
`tests_browser/test_panel.py::test_the_top_line_and_the_summary_on_every_step`. The reasons a step gives for a
held click are, until each step brings its own rules, the mockup's: the Parts step "add a
part." with no part, arrived or arriving, and "up to 150 instances can be printed together."
(`INSTANCES_HELD`) over the limit, the parts still arriving counted; the Layout step
"there are no instances." and its first problem; the Preview step "the plate is not sliced
yet."; Next follows the same rules. Tests reach each reason, a plate of exactly 150
instances going on and one of 151 held. The user's next move is the next pointer press or key in
the panel, or a move to another step. Each tab is worked by Enter or Space as well as a click.
Every `title` in the panel, a title set later included, becomes the panel's own tooltip and,
unless the element's name already says it, its accessible description, as the mockup does.

Tests: the summary updates on every change; the pill opens and closes the change details by
each of its three ways; a long profile name is cut and has its tooltip; nothing below the
summary moves when the pill comes or goes; a held tab click shows the passing line, which
goes at the next move and after `PANEL_LINE_PASSING_S` on the fake clock; with the retry
message showing, a held click shows no passing line. Built, with the change details kept
inside a 320 px panel and a hostile configuration name shown as text.

### The help icon and the help overlay

Guide: [The help icon and the help overlay](README.md#the-help-icon-and-the-help-overlay).
Built with the user documentation (Mon 2026-12-21, [its plan](../docs/plans/2026-12-21-documentation-plan.md);
design: [the documentation's details](../docs/specs/2026-12-21-documentation-design-details.md),
"The help icon and the help overlay"). Every new name is prefixed `screen-help` or `SCREEN_HELP_`,
never `help` alone, so it is never confused with the view tips' `help-btn`, `help-pop` and `HELP`,
which stay as they are.

- **The markup** (`index.html`): `#screen-help-open` in the header's `.brand-row` before
  `#pstat`, `#adv-screen-help-open` in `#adv-brand` and `#cfg-screen-help-open` in the
  configuration area's brand line, each a `button.screen-help-open` with
  `aria-haspopup="dialog"`, `title="Help"`, `aria-label="Help"` and Material's "help outline"
  path; the overlay sets the name "Help: <title>" at once and keeps it in step. The dialog
  `#screen-help.screen-help-sheet` follows `#config` inside `#wizard`, with `.screen-help-kind`,
  `h2#screen-help-title`, `#screen-help-close`, `#screen-help-body` and `#screen-help-foot`;
  `tests/page.test.js` lists the eight ids among those not in the mockup.
- **The style** (`css/screen-help.css`, linked last): the 20 px glyph in
  `--accent` with `margin: -4px 0`, a 32 px `::before` as its target, hover and focus; the dialog
  covers the panel below 480 px and is a sheet at the right edge from 480 px, `clamp(420px, 66.667cqw, 800px)` wide (a container
  query on `wiz`), backdrop `rgba(31, 35, 40, 0.35)`, body 14/20, title 18/24 of the type scale, the body
  scrolling and the foot at the bottom.
- **The choice** (`help/screen-help-choice.js`, pure): `screenKeyOf(state)` gives `config:<section>/<screen>`
  while the area is open (the store's `configScreen`, told by `config/area.js` in `setFlags`, null
  once closed; every filament's section is `filament`; before the area has read its configuration,
  the screen it opens on, and with the area open and no `configScreen`, `config:printers/list`),
  else `advanced` while advanced settings is open, else `step:<step>`; `screenHelpFor(state, texts)`
  picks the help text whose `screens` names it. `config/printers/section.js` exports
  `PRINTERS_SCREENS`, from which it builds its screens.
- **The overlay** (`help/screen-help-overlay.js`, `createScreenHelp({doc, store, reports, texts,
  inOnshape})`, made by `main.js` after the configuration area): the choice at each press; the
  dialog filled with `textContent` only (a paragraph, a list, `span` for a text run and `strong`
  for a bold run; `panel/telling.js`'s builders draw no run of text and bold); `showModal()`, focus
  on ×; closing by ×, Escape and a press whose target is the dialog and whose point is outside its
  box (so a press on its own padding keeps it open), focus back to the icon that opened it;
  `screenHelpOpen` in the store. **Tab is wrapped by the overlay's own `keydown`**, from the last
  control to the first and Shift+Tab back: Chromium moves the focus out of a modal dialog from its
  last control. The link's address is the help text's `href` with `from=help` added before the
  fragment (`docsHrefOf`), refused unless it is a relative `/docs` address, with
  `target="_blank"` and `rel="noopener"`.
- **The help texts** are `help/screen-help-texts.js` (`SCREEN_HELP_TEXTS`), written by
  `docs/user/render.py` from `docs/user/help/*.md` ([its README](../docs/user/README.md#a-help-text-source)),
  never by hand; the sentences of the overlay itself are `sentences/screen-help-sentences.js`
  (`SCREEN_HELP_TIP`, `SCREEN_HELP_NAME`, `SCREEN_HELP_KIND`, `SCREEN_HELP_CLOSE`).
- **The reload's wait** (`reloading.js`): `screenHelpOpen` holds both moments as `configDirty`
  does, and the idle moment counts from when neither holds.
- **The help lines** are page lines with their own budget and family
  ([What the wizard reports about itself](#what-the-wizard-reports-about-itself)).
- **The links to documentation pages** are `docs-links.js`: `DOCS_LINKS` (ten addresses: the
  printer connector's check and start, restart, after the update, start, moving and update; the
  pairing page `set-up-a-printer`; the two modes' change and where to find them; the models list)
  and `FAMILY_LINKS` (five families of `printer-models`), each a whole `/docs/...` string literal,
  which the renderer reads into `docs/user/published.json`. `outage-model.js`, `printer-model.js`
  (`PAIRING_GUIDE`, `UPDATE_GUIDE`), `send-choice.js` (`guideOf`), `sending.js` and
  `config/printers/section.js` take their links from it.

Tests: `tests/screen-help-choice.test.js` (every registered screen, `advanced` and every step
named by exactly one help text, no help text naming a key the panel cannot be on, the key
following the state), `tests/screen-help-overlay.test.js` (text drawn as text, every rendered
help text opened with its link a relative `/docs` address carrying `from=help`, each line once per
help id, `screenHelpOpen`), `tests/screen-help-texts.test.js` (the module equal to its sources),
`tests/docs-links.test.js` (each address's page and anchor in the rendered pages),
`tests/reloading-config.test.js` (no reload while help is open),
`tests/config-area-stage3.test.js` (`configScreen`), and in the browser
`tests_browser/test_screen_help.py`: one test parametrized by width, three page loads at 320,
480 and 640 px, each moving across the header, advanced settings and the configuration area, the
icon's place, the header's and brand lines' height the same with the icon as without it (a
planted 28 px icon made the line 28 px against 22 px and failed), no sideways scroll, the
dialog's width (the panel's below 480 px; two thirds of the panel, 420 to 800 px, at the right edge from 480 px, tried at 480, 640 and 1400 px), opening, every
way of closing, focus in and back, Tab kept inside, and one wiring case each; about 1.7 s.

**The pictures command** (`make -C wizard docs-pictures [CHECK=1] [ONLY="<name> …"]`,
`tests_browser/docs_pictures.py` with its scene `tests_browser/docs_scene.py`) takes the
documentation's pictures; what it does and its checks are in
[the documentation's README](../docs/user/README.md#the-pictures). Choices of its build: the scene
attaches to the fake front server by swapping its request handler for a subclass
(`docs_scene.attach`), answering every `/api/` request alone and refusing, recording and
answering `404` any other; it answers the table of settings, the catalog's entries and the
offered list from the slice service's own `penguin_slice.catalog` (standard library only), one
catalog filament's values from `contracts/examples/slice-http/filament-values.json`, and reads
the error sentences from the components' error modules, never writing one; the configuration is
the built-in default kept by the browser suite's `KeptConfiguration`; a plate starts on Lab P1S
and each step's reach chooses Shop H2S as a user does; the layer preview draws
`tests/sliced/spacer-1.gcode.3mf` (13 layers), since a sliced file of the scene's parts needs the
real Orca; send-nozzle-held uses the Bambu Lab A1 kept for download, the only catalog printer type
without a High Flow nozzle; the clock is fixed at Tue 2026-12-15 10:30 America/Los_Angeles; the
window is 640 CSS pixels tall at twice the density, cropped to the panel (or `#wiz-header` for
`header`); `DOCS_PICTURES_HANG_GUARD_S` shortens the 60 s hang guard and
`DOCS_PICTURES_FAILED=<folder>` saves a screenshot where a reach stopped, for writing a reach. The
text check reads `innerText` and every `title`, `data-tip`, `aria-label`, `placeholder` and value,
with rule 1 imported from `check_docs.py` (`NEVER_USED_RE`) and `check_user_words.py`, never
copied, and each setting's Orca `explanation` set aside first; since the review fixes of Mon
2026-12-21 it also refuses a name in any case, a serial number in lower case or of figures only,
an email address, a host name but `OWN_HOSTS`, a home folder's path and an IPv6 address, and a
fast test runs `take()` with its browser, page and panel stood in for. A picture is written, or
named by `CHECK=1`, only when it shows something else (`same_picture`: a different size, or more
than `PIXELS_PAST_TOLERANCE`, 16, pixels with a colour channel more than `PIXEL_TOLERANCE`, 8,
apart; the PNG decoded by the standard library),
since Chromium rasterises a blurred shadow a level apart from take to take under load; the layer
preview's rest (`at_rest`) is bounded by `HANG_GUARD_S` of the machine's time; and `Panel` opens
the page on a clock that stands, and moves it to the scene's time once it has opened, as the
browser suite's `Wizard` does (`Wizard.move`). Tests in
`tests/python/test_docs_pictures.py` (59, in the tools' suite): the scene's answer to each of 24
routes, five other requests refused and recorded, a refusal over loopback, the text check
refusing each of 15 planted texts and passing every name, address and serial of the scene, the
budget, only changed files written with the manifest, `CHECK` writing nothing in the checkout
and removing its scratch folder in the test, the make target, every picture's reach in `REACHES`
and every reach used, and no import of the four look targets recorded as broken.

### How the panel tells the user something

Each kind of news always uses the same way. The page's code has one builder for each, in
`wizard/src/panel/telling.js` (`notification`, `message`, `card`, `joinedBox`, `line`,
`confirmation`), each setting every sentence as text, and every screen below names which it
uses. The panel keeps the notifications of the step it is on (`panel.notify`,
`panel.dropNotice`), and drops them all when the user leaves the step. A message's four
colours are the mockup's classes `error`, `warn`, `info` and `ok`; "grey when it only
informs" is the mockup's `info`, a grey box with the accent's edge. A red message holds the
user on its step; on the Parts step every red message sits at the top of the step, under its
title (`.step-holds`), and one for something that happened once (a part refused for the limit
on different parts) is drawn with `message`'s `onClose`, a × at its top right in the
notification's look, labelled "Close this message" (`CLOSE_MESSAGE`); closed by the keyboard,
it hands the focus to the next refusal's ×, else to the upload area (`#dropzone`). A message's
and a notification's words break anywhere (`overflow-wrap: anywhere`), so a part's name that is
one long word wraps inside the box. `.step-holds` is a polite live region, so `drawHolds` knows
each message by what it says (`data-hold`) and leaves one already shown in its element and
its place while others come or go: a message taken out and put back would be read out again.
The Parts step's `.step-holds` is pinned at the top of `#wiz-body` while the list scrolls
(`position: sticky`, covering the body's top padding, at most 200 px of messages tall,
scrolling inside itself past that), so a quantity
raised low in a long list that passes 150 instances shows its reason where the user is (test:
`test_the_red_message_that_holds_next_comes_into_sight_when_a_quantity_low_in_the_list_makes_it`).
On the Layout step, what holds Next is said at the top of the step by the one-line status
(`#layout-alert`), above the view, red in the red message's style while it is not ok; the red
messages (`#layout-errors`) sit under the view, where the mockup has them, and everything that
holds Next has a red message there ([What is on the step](#what-is-on-the-step)). A confirmation is placed
under its control, or above it where the panel ends below (Remove all parts under a long list),
inside the panel by 6 px, with the button that keeps things first and
focused, so Enter never drops work by accident; its look is that of the panel's other boxes
(`.confirm-pop` in `css/wizard.css`).

| Way | What it is | Used for | Mockup |
|---|---|---|---|
| Notification | A card at the top of a step, under the plate summary, closed with × | Something that happened and is on no row. It belongs to its step and goes when the user leaves the step or as soon as it stops being true | [decision 7](../docs/mockups/print-wizard/DECISIONS.md#whole-panel) |
| Message | A block in a step's body: one sentence of what happened, one of what to do, its buttons. Red when it holds the user on the step, amber for a caution, grey when it only informs, green when something was done | Too many instances or different parts, a problem on the plate, a slice that failed, a printer that cannot take a send, a sign-in that could not be made | [decision 32](../docs/mockups/print-wizard/DECISIONS.md#preview-step) |
| Card | A white bordered box that holds a state for as long as it lasts | The slicing card, the print card | [decision 30](../docs/mockups/print-wizard/DECISIONS.md#preview-step), [decision 41](../docs/mockups/print-wizard/DECISIONS.md#send-step) |
| Joined box | A small box joined to the header element or icon it belongs to | The printer details, the change details, the colour key | [decision 4](../docs/mockups/print-wizard/DECISIONS.md#whole-panel), [decision 44](../docs/mockups/print-wizard/DECISIONS.md#the-printer-status-icon) |
| Line | One short sentence in a fixed place | A consequence the user cannot see; the panel line | [decision 59](../docs/mockups/print-wizard/DECISIONS.md#words-on-the-panel-version-6) |
| Confirmation | A small box joined to the pressed control: the question in one or two sentences, a button that goes ahead and one that keeps things; Escape or a click elsewhere keeps things | Remove all parts, Reset all, Stop following, Unpair | None: designed in the guide |

"Details", with a capital, is only the folded part of a message, opened by the word
"Details" ([decision 58](../docs/mockups/print-wizard/DECISIONS.md#words-on-the-panel-version-6)).
Exactly three messages carry it: the two empty-layers slice failures and a failed print
([decision 32](../docs/mockups/print-wizard/DECISIONS.md#preview-step)).

**Tooltips** ([decision 63](../docs/mockups/print-wizard/DECISIONS.md#whole-panel)): the
panel's own white box (1 px `#d0d7de` border, radius 8 px, the printer details' shadow), at
14 px, after `TOOLTIP_DELAY_MS` of rest, and at once on keyboard focus of an icon or a step
circle; gone on leave, press, Escape or loss of focus; under its element, or above where the
panel ends, at least `TOOLTIP_EDGE_PX` inside the panel. A tooltip says only what is not on
screen: an element whose text shows in full has none, and one whose text is cut short shows
the whole text. Options inside an open menu keep the browser's tooltip. Touch shows none, so
nothing a user needs is in a tooltip alone.

Tests: a tooltip at 150 ms of rest and not at 149 on the fake clock; at once on keyboard
focus; at a panel edge it stays 6 px inside a 320 px panel; an element whose text shows in
full has none; each confirmation keeps things on Escape and on a click elsewhere, and opens
with its keep button first and focused, so that Enter keeps things. Built,
with each of the six ways drawn and a hostile sentence shown as text.

### The words it uses

- **No role words:** no sentence the wizard writes says "student", "mentor", "team" or
  "administrator"
  ([decision 58](../docs/mockups/print-wizard/DECISIONS.md#words-on-the-panel-version-6),
  with the departure for "administrator"). A group's name is shown as the group wrote it.
- **Little help text, generous errors**
  ([decision 59](../docs/mockups/print-wizard/DECISIONS.md#words-on-the-panel-version-6)):
  no line under a step title or under a control; a line only where an action has a
  consequence the user cannot see, each named at its step. Errors say what is specific
  (which part, what about it, where to look), never generic troubleshooting or internals.
- **Nothing is said about orientation**
  ([decision 59](../docs/mockups/print-wizard/DECISIONS.md#words-on-the-panel-version-6)):
  only a move the wizard made that the user did not ask for.
- **The Parts step's own words never call the user's work "a plate"**: Remove all parts and its
  confirmation, and the two limits' sentences, which say what "can be printed together" (the
  owner's order, phase 2 review, items 1 and 2). Where a remedy is to print some instances
  another time in another sentence (the slice service's, the Layout step's), it is "print the
  rest later" or "print them later", never "a new plate" or "a second plate"; no plate is
  numbered.

### Units

A part's units (`"in"` or `"mm"`) are a label that travels with it: the Part Studio's or
Assembly's from phase 4, or for an uploaded file the switch beside the upload area. The
wizard never guesses units from a part's size
([decision 50](../docs/mockups/print-wizard/DECISIONS.md#units-version-6)).

| What | Shown in | Mockup |
|---|---|---|
| A part's own size, the selected instance's footprint and height, a patch's pointer line | The part's units: inches to three decimals ("2.000 × 2.000 × 0.188 in"); millimetres to 0.1 mm | [decision 52](../docs/mockups/print-wizard/DECISIONS.md#units-version-6), [decision 53](../docs/mockups/print-wizard/DECISIONS.md#units-version-6), [decision 54](../docs/mockups/print-wizard/DECISIONS.md#units-version-6) |
| Printer and plate figures: plate size, height limit, spacing, distances between instances, a height above the plate, the layer readout | Millimetres; heights and spacing to 1 mm, distances to 0.1 mm | [decision 55](../docs/mockups/print-wizard/DECISIONS.md#units-version-6) |
| A part's figure set against a printer's | Both in millimetres, the part's inches in brackets: "stands 352.7 mm (13.885 in) tall; the printer prints up to 340 mm" | [decision 54](../docs/mockups/print-wizard/DECISIONS.md#units-version-6) |
| Slicing settings, and Orca's own sentence under Details | Millimetres | [decision 56](../docs/mockups/print-wizard/DECISIONS.md#units-version-6) |

A size is rounded once, from the exact millimetres, in the unit shown, by one function
(`formatSize` in `wizard/src/units.js`) used on every step, so a part has one size everywhere; a
size wraps and is never cut short. Millimetres drop a trailing zero, as the mockup's do ("50.8 ×
50 × 4.8 mm"). As built it serves the Parts step's rows, from the part's record's `size_mm`.

Tests: the 6.35 mm Gusset Plate reads 0.250 in on every step; a part in millimetres shows
millimetres; a too-tall instance of an inch part shows both units; the layer readout is in
millimetres on an inch plate. As built: the formatting in `tests/units.test.js`, the too-tall
message in `tests/layout.test.js`, and a Gusset Plate of 76.2 × 50.8 × 6.35 mm read in inches
through the Parts step's row, the Layout step's selection line and the Preview step's readout in
millimetres in `tests_browser/test_result_send.py`.

### Sizes

Every size of a file the wizard shows is written by one function, `fileSize(bytes)` in
`wizard/src/units.js`, by the contracts' rule
([Sizes a user reads](../contracts/README.md#sizes-a-user-reads); phase 2 review, item 20): a
kilobyte is 1,024 bytes and a megabyte 1,048,576, "kB" and "MB"; under 1,024 bytes the size is
in bytes ("1 byte", "684 bytes", "1,000 bytes"); otherwise `t = ceil(10 n / 1,024)` tenths of a
kilobyte while `t` is under 10,240 ("1 kB", "12.4 kB", "1,023.9 kB"), else
`ceil(10 n / 1,048,576)` tenths of a megabyte ("1 MB", "7.5 MB", "50 MB", "51.3 MB"). The tenth
is written only when it is not 0, thousands take a comma. Rounding is always up, so 7,864,320
bytes reads "7.5 MB" and 7,864,321 "7.6 MB"; 52,428,800 reads "50 MB". It serves the refusal of
a part over the limit (`wizard.part_over_size`, its size and the limit) and Download's
notification (`DOWNLOADED`, the details' `size_bytes`, left out when that is not a whole number
of bytes from 0 up). Anything that is not a whole number of bytes from 0 up throws: a fault of
the page.

Tests (`tests/units.test.js`): each boundary the contract names, each side of it (1,023 and
1,024 bytes; 1,048,473 and 1,048,474 bytes; the two limits and one byte over each), the
comma and the dropped tenth, and the refusal of a size that is not a whole number of bytes;
Download's notification at the sliced file's limit, at the kilobytes' last figure and in bytes
(`tests/result.test.js`).

## Who writes the sentences of a failure

**The component that failed writes the sentences.** Every failure arrives as an
[error report](../contracts/error-report.md). The wizard shows its `message` and `remedy` as
they are, as text: it never rewords them, never replaces them with its own made from the
`code`, and never shows `detail`. The one other field of a report a user may read is
`orca_sentence`, on the two empty-layers failures only, under their Details, marked as
Orca's ([Orca's own sentence under Details](#orcas-own-sentence-under-details)). What the
wizard adds is its own: where the report appears, its colour, a button for the report's
`action`, and its own buttons for moving about (Back to Layout, Back to Parts, Back to
Settings). The page acts on a report's `code` and `retryable`, never on the status alone.

| The failure is | Codes | Sentences by | The wizard |
|---|---|---|---|
| The slice service's: a part refused or warned about, a plate refused, a slice that fails, runs too long, runs out of memory or would give too large a file, no room to wait, the slicer stopping | `slice.*` | The slice service | Shows them as they are |
| Printer delivery's, from phase 5: a send refused, a print that failed or waits for a person, a wrong pairing code, a limit passed | `delivery.*` | Printer delivery | Shows them as they are |
| The front server's own: a sign-in that could not be made, a group the user is not in, a sliced file that has expired or would be too large | `front.*` ([its list](../contracts/wizard-front-server.md#the-front-servers-error-reports)) | The front server | Shows them as they are |
| The Onshape integration's, from phase 4: a part Onshape cannot export | Named in phase 4 | The Onshape integration | Shows them as they are |
| In the browser: no answer from the front server, an answer of the front server the page cannot read, the page's own checks before sending (a file over the size limit, a twenty-sixth part, a plate over 150 instances, a setting's value that does not fit), every placement problem on the Layout step, a file the page itself cannot read, a 3D view that is lost, storage that fails | `wizard.*` (`wizard.bad_answer`, `wizard.layout_failed`, `wizard.part_not_drawable`, `wizard.part_over_size`, `wizard.file_unreadable`, `wizard.too_many_parts`, `wizard.too_many_instances`, `wizard.setting_refused`, `wizard.plate_not_ready`, `wizard.plate_configuration_over_size`, `wizard.preview_unreadable`, `wizard.preview_failed`, `wizard.preview_not_drawable`): the wizard's own, gathered in `wizard/src/sentences.js`, for the Preview step's checks before sending (`wizard.plate_not_ready`, `wizard.plate_configuration_over_size`) in `wizard/src/slicing-sentences.js`, for the geometry, `wizard/src/geometry/errors.js` (not `messages.js`, a name the worker's module has), and for the layer preview `wizard/src/preview/preview-errors.js` ([The layer preview](#the-layer-preview)) | The wizard | Writes them |

**Two kinds of failure, and the service's words** ([the error report's contract](../contracts/error-report.md#two-kinds-of-failure);
phase 2 review, item 21). Every code is a failure the user can act on or a failure of the
service. The wizard's own codes of the service's kind are `wizard.bad_answer` (`retryable`
true), `wizard.plate_configuration_over_size` (false), `wizard.layout_failed`,
`wizard.preview_failed` and `wizard.preview_unreadable` (each true): each carries exactly
`SERVICE_WORDS` (`wizard/src/service-words.js`, a module with no imports so that the workers'
sentence files take it), "Something went wrong inside PenguinSlicer." and "Tell
PenguinSlicer developers what you were doing when it happened.", what went wrong being in its
`detail` only. The other component's failures of the service arrive in the same words, which
the wizard shows as they are. On a slice, a failure of the service (`SERVICE_CODES` and
`isServiceFailure` in `wizard/src/slicing.js`, the contract's table of kinds; `slice.part_missing`
only without `where.missing_parts`) has **Slice again** when `retryable` is true and no button
when it is false, no button for its `action`, and no Details.

**Nothing of the inside.** No sentence the wizard writes says anything the contract's
[What a user never reads](../contracts/error-report.md#what-a-user-never-reads) lists. The
one panel line the wizard writes for no answer at all, "The server could not be reached.",
stays: it names no part of the service and cannot tell the user's own connection from the
service's. The printer details' "PenguinSlicer needs to be paired with a printer." stays too:
it asks the user to pair a printer, not to mend the service.

States that are not failures are the wizard's to put into words, from the figures it is
sent: a slice waiting behind others or waiting while the slicer restarts, a busy printer, a
printer not heard from, a print gone quiet, no printer paired, a sliced plate that expired
while the page was open. A sentence written on a server says "your CAD program" or "in CAD",
never "Onshape"; only the Onshape integration's name Onshape. The slice service's sentences
call it "the slicer" and its machine "the server". A failure the user can act on says what to
change; every failure of the service carries the service's words (`SERVICE_WORDS`: "Something
went wrong inside PenguinSlicer." and "Tell PenguinSlicer developers what you were doing when it
happened."), the one sentence that names people to tell
([contracts/error-report.md](../contracts/error-report.md), "Two kinds of failure"). Printer
delivery's sentences say no role word either, which its own test reads.

Tests: for each kind of error report, the fake front server answers with sentences the test
made up, and the test checks that exactly those sentences appear, as text and not markup,
with the button the report's `action` calls for and the wizard's own buttons for that code;
a report's `detail` never appears; an `orca_sentence` appears only on the two empty-layers
codes, under Details; a code the page does not know is shown as the last row of
[When a slice fails](#when-a-slice-fails) and not retried. Each failure of the service a slice
can meet has Slice again exactly when it is retryable and no Details, and the wizard's set of
the service's codes equals the contract's table (`tests/slicing.test.js`). `tests/user-words.test.js`
walks every export of every sentence file (`sentences.js`, `slicing-sentences.js`,
`result-sentences.js`, `printer-sentences.js`, `layout-sentences.js`, `service-words.js`,
`geometry/errors.js`, `preview/preview-errors.js`): a string as it is, an object through its
values, a function called with sample arguments and with each of the file's codes; it fails on
any word of the inside (the contract check's words and the rest of the contract's list put as
words: the service needing anything, a part of it crashing, stopping or starting, the names of
components, routes and codes, the wire's words), on any role word but "the PenguinSlicer
team", and on the printer connector's old names: those of the contracts'
`NOT_THE_CONNECTORS_WORDS` but "beside it", with "beside a printer" added, and "connector"
without "printer" before it. "Beside it" is left out because an instance waits "beside it",
beside the plate; a computer beside anything is caught by "computer beside". It checks that every one
of the thirteen codes of the contract's table "The wizard's own" is made, the service's in
exactly `SERVICE_WORDS`; that a planted word of each kind is caught, and that "Pairing is
not finished. The printer connector has not connected yet.", "beside the plate" and "your CAD program" are not; and
it reads [the pointer "How to pair a printer"](../docs/guides/how-to-pair-a-printer.md), which
pages of before link to on GitHub and which now sends the reader to the documentation page,
paragraph by paragraph, each paragraph's lines joined so that a name wrapped across a line
break is read whole, outside its code, fenced and inline, for the same words
(`guideParagraphs`).

## Every request: headers, answers and retrying

### What every request carries

The contract's [Rules for every request](../contracts/wizard-front-server.md#rules-for-every-request)
hold for every request the page makes; one module, `wizard/src/api.js`, makes every request,
so that each rule is written once. It reaches the network only through the transport seam
(`wizard/src/seams/transport.js`, `fetch` with the page's own cookie and `cache: 'no-store'`)
and the time only through the clock seam (`wizard/src/seams/clock.js`). A request resolves to
`{ok: true, status, body}` or `{ok: false, status, report}`, the report shown as it is; a
report about the page itself (`once`) to `{ok: false, dropped: true}` on any failure. Built in
stage 2 of the plan before other Onshape groups: the option `single` makes one attempt and gives
its answer, a success or a refusal, as it is, and `{ok: false, dropped: true}` when none came; only
the fetch of a printer's serial number, IP address and access code uses it, with
`timeoutS: VALUES_ATTEMPT_S`, and is never retried but by the user's Try again
([The Printers section](#the-printers-section)). The option `group` sends another configuration's id in
place of that of the configuration in use, for a request about a printer or a print, which names its
own, and for the configuration area ([The configuration area](#the-configuration-area));
`api.forConfiguration(id)` is the same module with every request made so.

| Header | Sent | Meaning |
|---|---|---|
| `X-PenguinSlicer-Page` | On every request | The page's own version, from the `<meta name="penguinslicer-version">` of the page it loaded |
| `X-PenguinSlicer-Group` | On every request that acts for a group: as built, every request once the configuration in use is known, except `GET /api/me`, `GET /api/settings-table` and `POST /api/signout` | The `id` of the configuration in use or of the one the request names, exactly as `GET /api/me` gives it. For a plain download link, the query parameter `group` instead (`api.link`) |
| `X-PenguinSlicer-Wizard: 1` | On every `POST`, `PUT`, `PATCH` and `DELETE`, from phase 2 (`PATCH` from stage 2, for a printer's form and a printer connector's rename; without it the front server refuses `front.not_from_wizard`) | The wizard's mark. The front server checks it, and the origin, from phase 3 |
| `X-PenguinSlicer-In: onshape`, `X-PenguinSlicer-Onshape-Document`, `X-PenguinSlicer-Onshape-User` | From the page in Onshape's panel, phase 4 | See [Inside Onshape's panel](#inside-onshapes-panel-phase-4) |

The page never reads the cookie or `Set-Cookie`; the browser attaches the cookie. Every
answer of the front server carries `X-PenguinSlicer-Version`; the page compares it with its
own and acts as [Reloading for a new version](#reloading-for-a-new-version) says. A
successful answer is JSON except the sliced file and the progress streams; the page ignores
any field it does not know. An answer of the front server that the page cannot read (a body
that is not JSON where JSON is due, or a failure whose body is not an error report) is the
wizard's own report `wizard.bad_answer`, a failure of the service in the service's words
(`SERVICE_WORDS`, "Something went wrong inside PenguinSlicer.", "Tell PenguinSlicer developers
what you were doing when it happened."), `retryable` true (the same request may be answered
readably next time, so the Preview step offers Slice again), its `detail` the path, the status
and the first `BAD_ANSWER_BODY_CHARS` (200) characters of the body; shown and never retried by
the page itself. A time is RFC 3339 in UTC; a length of time is whole seconds in a
field ending `_s`; where the page must act at a moment the front server reckons, it counts the
answer's seconds on its own clock from the moment the answer arrived.

### Retrying

**The page retries,** so that a request falling in the gap of a deploy is repeated and the
user sees a pause, not an error
([When the server is slow or cannot be reached](README.md#when-the-server-is-slow-or-cannot-be-reached)).

**What is a quiet retry** (the contract's list): an attempt with no answer within
`ATTEMPT_TIMEOUT_S` (`UPLOAD_ATTEMPT_TIMEOUT_S` for `POST /api/parts`) or whose connection
fails; an answer without `X-PenguinSlicer-Version`, which is not the front server's; and an
error report with code `front.slice_unreachable`, `front.state_bucket_unreachable`,
`front.onshape_unreachable` (on an `/api/` request), `front.too_many_requests` or
`front.unexpected`. An answer with `Retry-After` is not tried again before that many
seconds. Every other error report, `retryable` or not, is shown and not retried by itself:
`slice.busy` above all, and printer delivery's refusals of a send, since nothing queues.
One exception, from phase 5: a `429` `delivery.rate_limited` to `GET /api/printer`,
`GET /api/printer/mine` or `GET /api/printer/deliveries/<delivery>` is shown nowhere and asked
again once its `Retry-After` has passed, as the contract's table of codes says, since these are
the page's own polling; it neither counts toward `RETRY_TOTAL_S` nor brings up the panel line.
The same code to a send, cancel, stop-following, unpairing or pairing is shown, as below.
As built (`isRateLimitedPoll` in `wizard/src/api.js`): the request leaves the retry board, the
answer counts as the front server's answer (a waiting request not yet woken is sent again, as for
any answer), and the same request is made again after the `Retry-After`, or after one
second (`RATE_LIMITED_FALLBACK_S`, *proposed*) when the header is missing or cannot be read; its
caller's `signal` ends the wait at once. The request's window of attempts is kept across these
pauses, so however short the `Retry-After` it is asked at most 12 times in any 60 s (rule 8).
Tested in `tests/printer-following.test.js` and `tests/retry.test.js`.
For those shown, a refusal whose answer has a `Retry-After` carries its seconds to the caller
(`retryAfterS`), which keeps the pairing form or Send off that long; and a caller that must know
whether its request was sent again after a lost answer (a pairing, a send) passes `onAttempt`,
told before each attempt (both tested in `tests/api.test.js`).
`slice.stopping` is resubmitted by its own rule
([While the slice service is stopping](#while-the-slice-service-is-stopping)). The page's
reports about itself are never retried, and a progress stream is reopened, not retried.

| Time since the request first failed | What the user sees |
|---|---|
| Up to `RETRY_QUIET_S` (20 s) | Nothing, except on the thing that is waiting: a part's row says "Taking longer than usual; still trying…" after `ROW_SLOW_S` (4 s) |
| 20 to 300 s | The panel line, in amber: "The server is being slow. Your browser is retrying in 28 s.", the figure counting down each second to the next attempt; while that attempt's whole wait is longer than `RETRY_LONG_WAIT_S` (15 s), two links after it, **Try now** and **Stop**, the mockup's `linkish` with a middle dot between them |
| After `RETRY_TOTAL_S` (300 s), or after Stop | The panel line, in red: "The server could not be reached.", with one button, **Try again**, which makes an attempt at once and starts the 300 seconds afresh |

The rules are [the one policy of Sun 2026-12-06](../docs/specs/2026-12-06-phase-4-after-first-use-design.md#retrying-one-policy);
its rule numbers are cited below.

- **Waits** between attempts (rules 1 and 2): each is the one before it times
  `RETRY_RATIO` (1.414), from `RETRY_FIRST_WAIT_S` (1 s), up to `RETRY_MAX_WAIT_S` (60 s),
  each with a random spread of up to `RETRY_SPREAD`: 1, 1.4, 2, 2.8, 4, 5.7, 8, 11.3, 16,
  22.6, 32, 45.2, then 60 seconds. So attempts fall at about 1, 2.4, 4.4, 7.2, 11.2, 16.9,
  24.9, 36.2, 52.2, 74.8, 107, 152, 212 and 272 seconds after the first failure; the message
  appears at 20 seconds, counting down to the attempt at 24.9, and the links first show
  from 36.2 seconds, the wait after it being 16 seconds. A wait that would pass the 300
  seconds is shortened to end at them, so the last attempt is at 300 seconds and the line
  always counts down to an attempt that will be made; no attempt is made after 300.
- **One wake in a request's life** (rule 7): when some request of the page's is answered
  (`board.answered()`), each request waiting between attempts that no answer has woken yet
  is sent at once, and is marked woken for the rest of its life (`life.woken`, kept across
  its entries on the board, so Try again does not renew it). A request whose attempt is being
  made is not woken and keeps its wake; a request past its 300 seconds or stopped by Stop is
  never woken. The panel line goes at that answer only when nothing is left on the board but
  what it woke and attempts being made; it comes back at the next failure.
- **No sequence fast for long** (rule 8): before every attempt, a request that has made
  `RETRY_WINDOW_ATTEMPTS` (12) attempts in the last `RETRY_WINDOW_S` (60 s) waits until the
  oldest of them leaves that minute (`windowOpensAt`), whatever woke it: its waits, another's
  answer, Try now or Try again. The waits alone make at most 10 attempts in the first minute
  and the one wake an eleventh, so the window binds only on a user pressing Try now or Try
  again faster than the waits.
- **Three tries for a request that spends a call to Onshape** (rule 5): an attempt whose own
  headers make it `spendsOnshapeCall` (`POST /api/onshape/parts`, and `GET /api/me` carrying
  `X-PenguinSlicer-In: onshape`, since the panel's
  `/api/me` may have the front server renew the tokens) counts one try whenever the front
  server received it: every answered failure that the page retries, whatever its code
  (`front.unexpected` included, since the call may have been spent before it), and an
  attempt whose time ran out after it was sent, or whose body stalled. At the third
  (`ONSHAPE_TRIES`) the request resolves to `{ok: false, status, report, triesSpent: true}`
  with the last report it was answered (`wizard.bad_answer`, "no answer within N s", when
  none was), and leaves the board. Not counted: a connection that never reached the front
  server (refused, or an answer without `X-PenguinSlicer-Version`: the gap of a deploy), and
  `front.too_many_requests` (`SPENDS_NO_CALL`), refused before any call. Its caller writes the sentence (a pick: the Onshape
  integration's, [its details](../onshape/README-details.md#the-exchange-with-onshapes-page-and-the-picks);
  the opening's `/api/me`: the report shown as a notification, as any failure of the
  opening).
- **Try now and Stop** (rule 9): Try now (`board.tryNow()`) makes the next attempt of every
  waiting request at once and does not restart the 300 seconds. Stop (`board.stopWaiting()`)
  parks every waiting request as at 300 seconds, marked stopped by the user so the red line
  shows at once whatever its age; a request whose attempt is being made parks when that
  attempt fails. Try again then sends each at once, its count afresh.
- **A `Retry-After`** is whole seconds or an HTTP date, reckoned on the page's clock from the
  moment the answer arrived; one the page cannot read is ignored. When it holds the next
  attempt past the 300 seconds, no attempt is left to count down to: the request waits for
  Try again at once, and from `RETRY_QUIET_S` the line is the red one.
- **Onshape asking to wait** (`ASKED_TO_WAIT`, `onshape.asked_too_often` with a `Retry-After`) is
  apart from the 300 seconds: `board.waitForOnshape(entry, at)` holds the request, unsent, until
  then, whatever the length, and neither another request's answer, Try now nor Stop ends it; it is
  then counted afresh, but for its three tries. The board's state is `onshape_wait` from the first
  failure, with `seconds` in the last `RETRY_MAX_WAIT_S` and `null` before, and `at`; a server
  that is slow or lost is shown before it (`serverLost`), and a slicing card does not take it for
  a lost server. The third such answer is given to the caller with `triesSpent` and
  `retryAfterS`.
- **The attempt time covers the body by its silence, not its length:** `ATTEMPT_TIMEOUT_S`
  (`UPLOAD_ATTEMPT_TIMEOUT_S`) runs from sending until the headers arrive, and then starts
  afresh each time bytes of the body arrive (the transport seam's `text(onProgress)` and
  `bytes(onProgress)` tell `attemptOnce` of each part). A body that brings no bytes for that
  time is aborted, and one cut off partway (a restart) fails at once; both are quiet retries,
  never `wizard.bad_answer`, which is for a whole body the page cannot read. A body that keeps
  arriving is read to its end however long it takes, so a sliced file of up to 50 MB loads
  on any connection that delivers some of it every 15 seconds. A body that declares its
  length (`Content-Length`) is written into one buffer of that length as it arrives, so it is
  held once and not again in parts; a declared length the body overruns falls back to
  keeping the parts. Tests run both the fake transport and the browser's own
  (`fetchTransport`, with `fetch` replaced) on the fake clock, and one holds the headers
  10 s and the first bytes 12 s more and expects one attempt.
- **An upload's sending has no such allowance:** the browser's `fetch` tells nothing of a
  request body's progress, so the 60 s of `POST /api/parts` cover sending the whole part.
  A part of 7.5 MB (the most allowed) needs about 1 Mbit/s of upload speed
  (7.5 MB × 8 / 60 s); below that every attempt of the largest parts fails and is retried
  quietly ([Targets missed](../docs/orchestration/phase-2/records/wizard-2-skeleton-panel.md#targets-missed)).
- **Try now** never wakes a request that waits for Try again. **Try again** makes an
  attempt at once of every request past its 300 seconds or stopped, each starting its count
  afresh at its next failure; a request whose last attempt is still being made when Try
  again is pressed is sent again the moment that attempt fails.
- **The 300 seconds are counted for each request;** the panel line shows the countdown of
  the request that failed earliest.
- While an attempt of the request shown is being made, the line says "The server is being
  slow. Your browser is retrying now." in place of a countdown at 0, with no links.
- A request is never dropped by the page by itself, but for rule 5: past 300 seconds, or
  after Stop, it waits, pending, for Try again.
- The message is the wizard's own, since no component answered to write one; "the server"
  is the front server. It is on the panel line, not a notification, because it concerns the
  whole panel and must stay as the user moves between steps.
- **Nothing of the user's work is dropped:** the parts, the layout and the settings are in
  the browser's storage, a part whose upload stopped keeps its row, and everything that
  needs no server (laying out the plate, changing settings) goes on working.
- These times cover every request a user waits on (adding a part, submitting a plate,
  fetching a sliced file or its details, sending, cancelling a send, pairing, unpairing)
  and the reads the page makes by itself (`/api/me`, the configuration, the table of
  settings, a slice job's state, the printer's status).

**Every request is safe to repeat,** as the contract requires, and the page makes it so on
its side: a part is uploaded again with the same bytes and units; a submission is repeated
with the same `submission_id`; a pairing or a send repeated after a lost answer is
recovered as [Pairing a printer](#pairing-a-printer) and [After Send](#after-send) say.

As built: the waits, the quiet-retry codes, `spendsOnshapeCall`, `windowOpensAt` and the
retry board that gives the panel line its state are `wizard/src/retry.js`; the board is
`api.board` (`state()`, its `slow` state carrying `long` for the links, `subscribe`,
`tryNow()`, `stopWaiting()`, `tryAgain()`), and `panel/panel-line.js` draws it, its links
marked `data-retry` `now` and `stop`. A caller's `onSlow` is told once, `slowAfterS`
(`ROW_SLOW_S` unless the caller gives another; a pick gives 0) after its request first
failed, for the part's row. `api.pending()` counts the requests not yet answered, for reloading for a new
version, and `api.waiting()` those waiting between attempts.

Tests (fake clock; the fake front server dropping, holding or refusing answers), in
`tests/retry.test.js` and `tests/api.test.js`, and the line's look in
`tests_browser/test_panel.py`; the row's text at 4 s, the part kept after 300 s and Try again
adding it, and a repeated upload's one row in `tests/parts.test.js` and
`tests_browser/test_parts_step.py`; a repeated submission's one slice job in
`tests/slicing.test.js`; and the layout and settings unchanged after 300 s with the Layout step
working throughout, in `tests/layout.test.js`. A request its caller stops (`signal`) ends at once as
`{ok: false, stopped: true}` wherever it stands, between attempts, during one or waiting for Try
again, and leaves the panel line (`board.stop`); tested in `tests/retry.test.js`:

- A request that fails once and succeeds on the attempt at 1 s shows nothing.
- At 19.9 s of failures the panel line is empty; at 20 s the amber line shows, counting down
  to the attempt at 24.9 s, the figure falling by one each second the clock moves.
- The waits are 1, 1.4, 2 … 45, 60 seconds within the spread (each within 3 percent of the
  policy's own list), the last one shortened to end at 300 s; no attempt after 300 s.
- The links show only while the whole wait is longer than 15 s, and stay while its countdown
  passes under 15.
- From the attempt at 272 s the line counts down to the attempt at 300 s (20 s at 280 s, 1 s
  at 299 s), and Try now at 280 s or 299 s makes an attempt at once.
- At 300 s the red line and Try again; Try again attempts at once and restarts the count (a
  further 20 s of failures shows the amber line again). Try now attempts at once and does
  not restart the count, and never wakes a request past its 300 s. Try again pressed while a
  request is still within its 300 s leaves that request's count alone. Try again pressed while
  the attempt at 300 s is still being made sends the request again when that attempt fails.
- Stop shows the red line at once; nothing more is sent, by the waits or by another request's
  answer, until Try again, which sends each request at once. A request whose attempt is being
  made when Stop is pressed stops when that attempt fails.
- Another request's answer wakes a waiting request once in its life, and not again after Try
  again; a request past its 300 s is not woken, and its red line stays.
- With other requests answered every second and Try now and Try again pressed every second
  for 1,200 s, a failing request makes at most 12 attempts in any 60 s.
- The record of the loop of Sun 2026-12-06
  ([the retry audit](../docs/orchestration/phase-4/records/retry-audit.md)): a pick answered
  `onshape.unreachable` while the page's lines are answered every 2 s makes at most three
  attempts in 120 s and fails with that answer; with other requests answered every second,
  at most three in 1,200 s.
- Each of the four codes of Onshape or the sign-in not answering, three times to a pick,
  resolves to `triesSpent` after the third attempt, with no fourth; so do
  `front.unexpected`, `front.slice_unreachable`, no answer within the attempt's time and a
  body that stalls; a dropped connection, an answer without the version and
  `front.too_many_requests` do not count; `GET /api/me` naming a company, or from Onshape's
  panel without one, is tried three times, and outside the panel goes on.
- The page's polling of the printer answered `429 delivery.rate_limited` with
  `Retry-After: 1`, or with none, keeps to 12 asks in any 60 s: the window of attempts is
  kept across the pauses.
- `Retry-After: 7` holds the next attempt for 7 s; a `Retry-After` given as an HTTP date
  holds it until that moment; one that cannot be read is ignored; `Retry-After: 400` gives
  no line before 20 s and the red line with Try again from 20 s.
- A body that stalls after the headers counts as failed at 15 s (an upload's at 60 s), a
  JSON body and a sliced file's bytes alike; one that stops after some bytes counts as
  failed 15 s after its last bytes; a body that keeps arriving, a part every 14 s for
  168 s, is read to its end in one attempt; a body cut off partway is retried quietly.
- An answer without `X-PenguinSlicer-Version` is retried; each quiet-retry code is retried;
  `slice.busy`, a `delivery.*` refusal and an unknown code are shown at once.
- A part's row says "Taking longer than usual; still trying…" at 4 s and not at 3.9 s; after
  300 s the row keeps its part and Try again retries it.
- The line goes the moment any request is answered that wakes every waiting request.
- The stored parts, layout and settings are unchanged after 300 s of failures, and the
  Layout step works throughout.
- A repeated request (the answer lost, the request sent again) leaves the page in the state
  of one request: one part row, one slice job followed.

## Progress streams

A **progress stream** is `GET /api/slices/<slice>/events` (from phase 5 also
`GET /api/printer/deliveries/<delivery>/events`), server-sent events opened with `fetch`, so
that it carries the same headers as any request and a refusal arrives as an error report
([Progress streams](../contracts/wizard-front-server.md#progress-streams)).

- The first event is `version`, the front server's version, compared as for any answer.
  The second is the latest [progress report](../contracts/progress-report.md) at once. Each
  `progress` event's `id` is the report's `sequence`: a report whose `sequence` is not above
  the last one the page holds is ignored; a gap is harmless, since every report is whole.
- Comment lines (`:`) arrive at least every fifteen seconds while there is nothing to report.
- After a final report (`done`, `failed`, `cancelled`) the front server closes the stream.
  **A stream that closes before a final report is reopened silently,** at once and then with
  the waits of [Retrying](#retrying), since streams are closed routinely by the hosts' time
  limits and at every restart of the front server.
- **A stream counts as a failed request** once `STREAM_REOPEN_FAIL_S` (20 s) have passed since
  the first failure to reopen it, or once it has been open and carried nothing, not even a
  comment line, for `STREAM_SILENT_S` (45 s); a silent stream is then closed and reopened.
  From that moment the panel line shows as for any failed request, the page keeps reopening
  for up to 300 seconds, the slicing card says there is no news and the print card greys its
  figures.
- **Asking instead of following.** The same reports can be had by asking
  `GET /api/slices/<slice>` (from phase 5 `GET /api/printer/deliveries/<delivery>`) every
  `POLL_S`. Build both behind one interface (*proposed* `followJob`) that delivers reports to
  the screens the same way, and use the stream. Open: whether Cloudflare and Railway pass a
  stream on unheld, settled with one slice on the hosted service in phase 3
  ([Whether progress reaches the page unheld when hosted](README.md#whether-progress-reaches-the-page-unheld-when-hosted));
  if not, asking becomes the means.
- **A fifth progress stream** is refused with `429` `front.too_many_streams`, which is not a
  quiet retry. Open: what the page then shows
  ([Open items of the other guides](README.md#open-items-of-the-other-guides-that-would-change-the-panel));
  until it is settled, the page follows that job by asking every `POLL_S` and shows nothing
  of the refusal, which needs nothing new of the front server.

**As built.** `followJob` in `wizard/src/following.js` is the one interface, with its `mode`
`stream` (used) or `ask`, its `onReport` told each report once and in order, and its `onRefused`
told the error report when the job cannot be followed. A stream is opened by the module that
makes every request, `api.get(path, {expect: 'stream'})`, which hands it over once its headers
arrive, its attempt time covering only those; its body is read piece by piece through the
transport seam's `chunks(onChunk)` (`readChunks` in `wizard/src/seams/transport.js`) and parsed
by `createEventParser`. Reopening is that request's retrying, so failing to reopen shows the
panel line at `RETRY_QUIET_S`, which is `STREAM_REOPEN_FAIL_S`; a stream silent for
`STREAM_SILENT_S` is aborted and reopened with the request's `failingSince` set
`RETRY_QUIET_S` back, so that the panel line shows from that moment and the 300 seconds count
from 20 seconds before it. A stream that closes is reopened at once only when it brought a
progress report above the last one the page holds; one that closes having brought nothing new
(no event at all, or only the `version` and the report the page already holds, as a following
that has ended on the front server sends) is reopened after the waits of retrying, counted
from the last stream that brought a new report, so that a front server closing every stream
straight away is not asked again with no pause. The `version` event is told through
`api.heard`. A `progress` event whose data is not a progress report is left aside. An answer to
asking that holds no progress report is `wizard.bad_answer`. An opened stream is not counted
in `api.pending()`; a stream still being reopened is. Tests: `tests/following.test.js`,
`tests/api-stream.test.js`, and the slicing card's no news in `tests/slicing.test.js`. A delivery
job (phase 5) is followed by the same `followJob` on `/api/printer/deliveries/<delivery>` with
`firstIsCurrent` true: the first `progress` event of every opened stream, and every answer to
asking, is the job's current report whatever its `sequence`, and is told unless its `sequence` is
the one the page holds (the same report again, which counts as nothing new for the waits of
reopening); within a stream a report not above the last is still ignored. Tests:
`tests/printer-following.test.js`, through the Node fake's restart.

Tests (the fake front server closing, silencing and refusing streams at chosen moments): a
stream closed mid-slice is reopened and the page shows the latest report at once; a repeated
`sequence` is ignored; the close is never shown; a stream that keeps closing after repeating the
report the page holds is reopened after the waits of retrying, 1 s, 1.4 s, 2 s … 45 s, then every
`RETRY_MAX_WAIT_S` (60 s), each reopening coming at its wait and not before, and a new report
starts the waits afresh; failing to reopen for 19.9 s shows nothing
and 20 s shows the panel line; an open stream silent for 44.9 s shows nothing and 45 s counts
as failed; comment lines every 15 s keep it alive indefinitely; a `version` event newer than
the page's sets the reload going; `front.too_many_streams` falls back to asking.

## Signing in and signing out

What the user sees is the guide's [Signing in](README.md#signing-in); the requests are the
contract's [Signing in and signing out](../contracts/wizard-front-server.md#signing-in-and-signing-out).

**Phase 2.** The front server signs in a fixed made-up user and group, the development
identity. `GET /app` without a cookie answers `302` to `/signin`, which sets the development
identity's cookie and returns at once; `GET /api/me` names that user and group. The wizard
opens straight on its first step, with no sign-in screen and no Sign out link.

The trip of an open page is built (`src/signing-in.js`, joined to every request by the module
that makes them, `src/api.js`). A request answered `front.not_signed_in` notes the trip in the
tab's `sessionStorage` (`penguinslicer.sign_in_trip`, the moment: the record `signInTrip`) and
goes to `/signin?return=<the page's path and query>` at the next quiet moment (no pointer down,
the focus in no field one types in, and from phase 3 nothing open over the panel: `quietMoments`,
below), and the request is left unanswered, so nothing is shown, as is every other request
refused while the page waits to leave. The development identity's `/signin` sends the browser
straight back, and the page opens on its stored step with the plate as it was, uploading again
any part whose upload was refused. A load that began with the note standing is the page's own
trip coming back (`cameBack()`), and coming back says nothing on it, as after the page's own
reload for a new version (`quiet`, [When a user comes back](#when-a-user-comes-back)): a page
that was following its slice job shows the slicing card again and follows the same slice job,
with no "Back where you were". Any other answer of the front server clears the note. A
refusal while the note stands is a trip that failed: the page does not leave again, and the
refusal is shown where the request was made, as any error report is. The case it is for in
phase 2 is a front server restarted on one machine with no cookie key given, which makes every
cookie unreadable
([The cookie key on one machine](../front/README-details.md#running-phase-2-on-one-machine)).
From phase 3 the trip goes through Onshape, and the failed trip's own message, below, takes
the place of the refusal shown. Tests: `tests/signing-in.test.js`, the three `sign-in trip`
tests of `tests/api.test.js`, and
`test_a_request_answered_not_signed_in_makes_the_trip_and_comes_back_to_the_plate` and
`test_a_trip_made_while_following_a_slice_comes_back_to_the_slicing_card_saying_nothing` in
`tests_browser/test_coming_back.py`, against the fake front server's sign-in
(`new_cookie_key()`, the second of which signs out a page the first signed in; a request it
refuses takes no scripted answer); the joined suite's `together/tests/test_browser_sign_in.py`
against the real front server, while following a slice job.

**From phase 3, outside Onshape:**

| Case | What the page does | What the user sees |
|---|---|---|
| Opening the wizard with no sign-in | `GET /app` answers `302` to `/signin?return=…`; the trip goes to Onshape and back to the same address | Nothing of PenguinSlicer's; the first time, Onshape's request to allow PenguinSlicer to read who they are, the companies and classrooms they belong to, and their documents |
| A request answered `401` `front.not_signed_in` on an open page (the sign-in ran out, or every sign-in was ended by replacing the cookie's key) | Waits for a quiet moment, notes in the browser's storage that it is making a trip (the record `signInTrip`, `penguinslicer.sign_in_trip` in the tab's `sessionStorage`, with the time, built in phase 2), and goes to `/signin?return=<the page's address>`. The plate and its step are already in the browser's storage, so the page returns to the same step with the plate as it was, and coming back says nothing on that load | A moment's navigation and nothing else |
| The page comes back and its first request is again `front.not_signed_in` while `signInTrip` is set | Takes the trip as failed and does not leave again by itself, so a browser that withholds the cookie cannot repeat sign-ins without end. It replaces the step's content with a message holding that report's `message` and `remedy`, "Your parts, layout and settings are kept in this browser.", and **Sign in with Onshape**, a link to `/signin` with the same `return` | A message in place of the step; the header keeps its first line; from phase 5 the printer-status icon a grey dot and "…" |
| The trip itself fails: the user refuses Onshape's request, Onshape does not answer, or the returned value is wrong | Nothing: the front server serves the **failed sign-in page** at its callback, with `front.sign_in_refused`, `front.onshape_unreachable` or `front.sign_in_failed`, and Sign in with Onshape | The front server's sentences, of this kind: "PenguinSlicer could not sign you in with Onshape.", then what is specific, then "Your parts, layout and settings are kept in this browser." |
| A sign-in that succeeds | Clears `signInTrip`; reads `GET /api/me`; if `user.id` is not the user the stored work belongs to, clears every stored plate and the stored current group before showing anything ([What the browser keeps](#what-the-browser-keeps)) | The wizard on the step the user was on; a different user starts with an empty plate |
| A browser without what the wizard needs | `src/browser-check.js` puts one sentence in place of the panel ([Browsers](#browsers)) | That sentence |

A sign-in outside Onshape lasts thirty days from its last use, moved on by the front server's
`Set-Cookie`, which the page ignores.

**As built, phase 3** (against the fake front servers; the joined run with the real front server's
sign-in waits for the orchestrator, [the lane's record](../docs/orchestration/phase-3/records/wizard.md)).

- **The page's home** (`src/home.js`) holds the two things about signing in that
  differ between a tab and Onshape's panel, each one replaceable piece: `trip(returnPath)`, how the
  trip is made (`fullPageTrip`: the whole tab goes to `signInAddress(returnPath)`, which is
  `/signin?return=<encoded>`); and `signOut`, whether there is a Sign out link. `src/main.js` uses `tabHome`. Phase 4 adds a
  home for the panel: a `trip` that shows Connect and opens the small window, and no Sign out;
  nothing else changes for it.
- **A quiet moment** (`quietMoments` in `src/signing-in.js`) is now also one with nothing open over
  the panel: no element of `OPEN_OVER_THE_PANEL` (a confirmation, the Send button's menu, the
  printer details, the change details, the colour key, the layer preview's "?")
  shown. A waiting trip is tried again at each pointer lifted, focus leaving a field, click and key
  released. The menu of a `<select>` is the browser's own and cannot be seen from the page; the
  trip does not wait for it.
- **A trip that failed** (the page comes back and a request is again `front.not_signed_in` while
  `signInTrip` stands): `createSignInTrip`'s `onFailed(report, again)` is told once, and every
  refused request from then on waits for nothing. The page shows, in place of the step's content
  (`panel.showInPlace`, the class `in-place` on `#wizard`, which hides everything but the header's
  first line), a red message (`signInFailedMessage` in `src/panel/signing.js`): the report's
  `message`, its `remedy`, `WORK_KEPT` ("Your parts, layout and settings are kept in this
  browser.") and **Sign in with Onshape** (`SIGN_IN_WITH_ONSHAPE`), which makes the trip again by
  the home's `trip` with the note set afresh. The printer-status icon, once it had an answer, shows
  the grey dot and "…". The note is not cleared while the message shows.
- The rest of the table above (opening with no sign-in, the failed sign-in page) is the
  front server's, and the stored work of a different user is cleared by the storage module's
  `owner`, built in phase 2.

Tests: `tests/signing-in.test.js` (the quiet moment with something open, the failed trip told once
and made again only by the button, the home's trip), and in Chromium
`tests_browser/test_signing_in.py`'s
`test_a_trip_that_comes_back_still_not_signed_in_shows_its_message_in_place_of_the_step_and_does_not_leave_again`,
which shows what Node cannot: a real navigation keeping the tab's note, and the style sheet hiding
the step (the fake front server's `withhold_cookie`, every `/api/` request refused while the page
loads).

### The loop guard

A fail-safe below the retry policy, so that a fault higher up (as on Sun 2026-12-06, when the
page answered each `CANCELLED` of Onshape's with a new selection request, 60 a second) cannot
make the page send without bound. `loop-guard.js`'s `createLoopGuard({clock, onTrip})` is asked
`allow(primitive, kind)` by the page's three primitives that send: the api's `request`
(`request`, kind the method and the path without its query; options `unguarded`), the post seam
of `onshape-panel.js` that main.js hands in (`message`, kind the `messageName`) and the page's
lines' `add` (`line`, kind the line's kind). Past `LOOP_GUARD_CEILINGS` (`request` 300,
`message` 60, `line` 300; times the page's tag `penguinslicer-loop-guard-times` when a joined
run's front server writes it, `ceilingsOf`) in any `LOOP_GUARD_WINDOW_S` (60) for one kind, that kind trips: every
later call of it is refused at the primitive, unsent, for as long as the page lives (a request
resolves to `{ok: false, stopped: true, guarded: true}`), and `onTrip` is called once for it with
`{primitive, kind, count, window_s, stack}` (the first six frames). main.js sends that as a
failure report `loop_guard_tripped` through the api with `unguarded`, which the guard cannot
block, outside the reports' `REPORTS_PER_MIN` and sent again on the retry policy's waits until it
is taken, for as long as the page lives (`reports.js`, `sendTrip`), and shows in place of the step "PenguinSlicer stopped something that was repeating."
with Reload. The ceilings are about five times the honest peak of 60 a minute (the printer's
status every second after a pairing, a slice asked every 2 s, the lines every 2 s, a message
to Onshape's page at most once a click); the joined suite, polling every 50 ms, raises them
twenty times. A caller never asks again at once on a guarded answer (the printer's status,
a plate's submission). **What it cannot catch:** a loop that never
yields (a synchronous `while (true)` in the page's code) holds the page's only thread, so no code
inside the page, the guard's included, runs again; the browser's own "page unresponsive" is all
there is. Tests: `tests/loop-guard.test.js` (a runaway caller of each primitive stopped at its
ceiling with one trip; honest rates for ten minutes never trip; a tripped path refused unsent by
the api and the guard's own report passed).

### Sign-out

Outside Onshape, from phase 3, a quiet **Sign out** link sits at the foot of every step,
under Back and Next; inside Onshape's panel there is none. It sends `POST /api/signout` (with
the wizard's mark) and then goes to `/signed-out`, the front server's plain page with the
header's first line, "You are signed out of PenguinSlicer.", and **Sign in with Onshape**.
Nothing on that page leaves for Onshape by itself. The stored work is left where it is: it is
shown again only to the same user, dropped after `PLATE_UNUSED_H` without use like any stored
plate, and cleared when a different user signs in.

**As built, phase 3.** `#nav-foot` in `src/index.html`, a line of its own under Back and Next on
every step (`css/wizard.css`: `#wiz-nav` wraps, the line is the footer's full width, centred,
12 px, muted, ink on hover), holds `#sign-out`, shown when the home's `signOut` is true
(`createSignOutLink` in `src/panel/signing.js`). A click, once while under way, runs `createSignOut`
(`src/signing-out.js`): `POST /api/signout` through the module that makes every request (the mark,
no group), then `storage.written()`, then the location seam's `goTo('/signed-out')`
(`SIGNED_OUT_PAGE`). A refusal is a red notification with its sentences and the link works again.
Before the request it tells the sign-in trip that the page is leaving (`signIn.signingOut()`,
`src/signing-in.js`), so a request answered `front.not_signed_in` meanwhile (the printer's
status asked as the cookie is removed) makes no trip, and on a refusal it undoes that
(`stay()`): the joined suite found the trip cutting the leaving short and signing the user
straight back in (Sat 2026-12-05,
`together/tests/test_browser_onshape_sign_in.py`).
Tests: `tests/signing-out.test.js`, and in Chromium
`test_sign_out_sits_under_back_and_next_on_every_step_and_leaves_for_the_signed_out_page_keeping_the_work`
(the link's place under Back and Next and the navigation, which Node cannot show).

### Inside Onshape's panel (phase 4)

The requests and pages are the contracts'
([Inside Onshape's panel](../contracts/wizard-front-server.md#inside-onshapes-panel),
[the Onshape integration and the front server](../contracts/onshape-front-server.md)); the
browser half that talks to Onshape's page is the Onshape integration's
([its details](../onshape/README-details.md)).

- `GET /?in=onshape&…` with no sign-in answers the **Connect page**, the front server's
  plain page whose one script, `/open/connect.js`, is the Onshape integration's. **Connect**
  opens `/signin?window=1&page=<page id>&return=/` in a small window (`penguinslicer_signin`,
  520 by 720) in the click itself. The window's last page tells its opener
  `{"penguinslicer": "signed_in"}` or `{"penguinslicer": "sign_in_failed", "report": …}` and
  closes itself; the opener hears a message only from the front server's own address and the
  window it opened, and also watches the window: closed, it asks `GET /api/me` without
  `X-PenguinSlicer-Onshape-User`; after 180 s open it asks once and goes on watching. Signed
  in, the Connect page loads its own address again with `after=<page id>`. A browser that keeps
  the cookie from the panel is asked for it at a second press
  ([the contract](../contracts/onshape-front-server.md#a-browser-that-keeps-the-sign-in-from-the-panel)).
- An open page in the panel that meets `front.not_signed_in` shows Connect in place of the
  step's content (`panel.showInPlace`), since a panel cannot leave for Onshape unseen.
- Every request from the panel carries the headers of
  [a page in Onshape's panel](../contracts/onshape-front-server.md#the-headers-of-a-page-in-onshapes-panel);
  the document's company travels on none ([The configuration in use](#the-configuration-in-use)). A
  different person signed in to Onshape is answered `front.not_signed_in`; after Connect,
  `/api/me` names the new user and the page clears the previous user's stored work.
- The sign-in lasts as long as the user is signed in to Onshape; there is no Sign out link.

**As built, phase 4** (against the fake front servers and the fake Onshape's page; the joined
run with the real front server is unit JOIN's).

- **The home** is chosen in `src/main.js` from the page's query: with `in=onshape`,
  `panelHome` (`src/panel-home.js`): no `trip` of the tab's, `signOut` false. Without it the tab's home and
  `createSignInTrip` exactly as before.
- **The panel context** is `readPanelContext` of the Onshape integration, given
  `location.search`, `location.ancestorOrigins` and the tag `penguinslicer-onshape-extra-origin`;
  the page id is the tag `penguinslicer-page-id` (`pageIdOf`: one of the page's own,
  `randomId()`, when none is in its form), and is the reports' `page`.
- **The trip by Connect** (`createPanelSignIn` in `src/panel-home.js`) is the sign-in trip's
  interface for `src/api.js`: `refused(report)` shows Connect in place of the step (the
  report's sentences, kind `info` for `front.not_signed_in`, `error` otherwise; the blocked
  window's `WINDOW_BLOCKED`) and answers a promise; every request refused meanwhile waits on the
  same one; when the trip (`createConnectTrip`, the Onshape integration's) ends signed in the
  step comes back (`panel.clearInPlace`) and each waiting request is made again, counted
  afresh. `api.request` takes that promise from `refused` (a tab's trip answers `true`, as
  before). The question after a trip is `whoIsSignedInBy(api)`: `GET /api/me` with
  `withoutOnshapeUser` and `trip: false`, so its own refusal is an answer.
- **The loop guard** (`createUserGuard`, `src/panel-user-guard.js`): `afterConnect(user)` after
  every trip that ends signed in, firing when the user is not the panel context's (letter case
  set aside); the finding kept in the browser's storage (`browserKeep`, `localStorage`, key
  `penguinslicer.onshape_user_guard`, by the panel user's id) for `USER_GUARD_DAYS` (30);
  `headerUser()` sends no user while it is kept (the line `used`, once a load); `seen(user)`
  at each `/api/me` of the opening drops a finding whose user is another (`cleared`). On a
  load whose address has `after` (the Connect page's trip has just been made), the first
  refusal while the user is sent asks who is signed in first, and goes on without Connect when
  the guard fires.
- **The headers** are `panelHeaders` (`src/panel-headers.js`), given to `createApi` as
  `extraHeaders`. `/api/onshape/lines` names the configuration in use too, once there is one: the
  front server keeps the page's lines by it.
- **Quiet retries** gain `front.sign_in_renewing`, `onshape.unreachable` and
  `onshape.asked_too_often` (`src/retry.js`); a `Retry-After` holds the next attempt, that of
  `onshape.asked_too_often` whatever its length ([Retrying](#retrying)).
  `onshape.took_too_long` and every other `onshape.*` code are shown and not sent again. A
  request that spends a call to Onshape is tried at most three times, every attempt the front
  server received counting ([Retrying](#retrying), rule 5).
- **The page's lines**: `createLines` of the Onshape integration over the page's api (`once`,
  `keepalive`), every `PANEL_LINES_S` or the tag `penguinslicer-panel-lines-s`; `opened`
  (`home` `wizard`), `script_fault` (`browser_half`, every uncaught error and unhandled
  rejection, beside the report `page_failed`), `width` (`createWidthLine`),
  `user_guard`, `signin_window` and `signin_check` of a trip by Connect, and the exchange's
  own lines; sent at once when the page is hidden or left (`pagehide` also ends each pick in
  flight as `stopped`).

**After the first use** (Sun 2026-12-06,
[the design](../docs/specs/2026-12-06-phase-4-after-first-use-design.md); against the fake
front servers and the fake Onshape's page):

- **The sign-in checked at opening.** The opening's `GET /api/me`, sent with
  `X-PenguinSlicer-In: onshape` as every request from the panel, is the one the front server
  renews the user's tokens on when their hour has passed or is within 300 seconds of passing
  ([the contract's `GET /api/me`](../contracts/wizard-front-server.md#get-apime)). `main.js`
  calls `onshapePanel.enterParts()`, the first `requestSelection`, only once the opening has
  resolved `opened`, which needs that request answered 200; a `401` `front.not_signed_in`
  goes to `createPanelSignIn.refused`, which shows Connect in place of the step at once
  (straight after the Connect page's trip, the loop guard asks who is signed in first, as
  before). Only `applicationInit` reaches Onshape's page before then.
- **Connect in place of a step** is `panel.showInPlace(node, {centred: true})`: the section
  `#in-place.centred` a column centred both ways in `#wiz-body`, the message without its box,
  its sentences above the button (`css/wizard.css`). The Connect page's `open.css` centres its
  sentences and button under its header the same way.
- **A repeat click that costs nothing.** `createOnshapePanel`'s `repeat` is
  `parts.repeatClick`: a pick whose memory (`clickOf`, the Onshape integration's) is among a
  part's `clicks` raises that part's quantity by one and flashes its row, nothing is sent, and
  the browser half writes `pick_repeat`. A part's `clicks` (the newest `CLICKS_KEPT`, 20,
  *proposed*) are kept with it in the stored plate; a stored part without them opens with
  none. A part that arrives from a click keeps that click's memory, a merge adding it to the
  listed part's.
- **A row that is waiting** is told `{type: 'waiting'}` from the pick's first failure
  (`slowAfterS: 0`), and `parts.pickWaiting` sets its `slow`, so it shows `ROW_SLOW`. A pick
  whose tries are spent ends `refused` with the Onshape integration's `NOT_ANSWERED`
  sentences, and its row goes.
- The join of the picks to the Parts step is `joinPicks` (`src/panel-picks.js`), which
  `main.js` and `tests/panel-parts-step.test.js` share.

Tests: `tests/panel-headers.test.js`,
`tests/panel-user-guard.test.js`, `tests/panel-sign-in.test.js`, `tests/panel-parts-step.test.js`
and the phase 4 tests at the end of `tests/retry.test.js` and `tests/user-words.test.js`; in
Chromium, beside what follows, the sign-in checked at opening with Connect's place at 320 and
680 px, a repeat click with no request and a changed part exported, and a stop's two answers
bringing no pick; in Chromium
`tests_browser/test_onshape_panel.py`, the page in the fake Onshape's page
(`onshape/fake/`) on another port, which shows what Node cannot: a real frame of another
origin, messages both ways, a real small window telling a real opener, the Connect page's own
script on the contract's markup, and the lines reaching the fake front server.

Tests: on the fake clock with the fake front server, a `front.not_signed_in` while a pointer
is down starts no navigation until the pointer is up and no menu, joined box, confirmation or
typed field is open; the navigation goes to `/signin` with the page's address as `return` and
sets `signInTrip`; a page loaded with `signInTrip` set whose first request is again refused
shows the message with that report's sentences and does not navigate; a successful return
clears `signInTrip` and opens the stored step with the plate unchanged; a `/api/me` naming a
different `user.id` clears every stored plate before anything is drawn; Sign out sends the
mark and goes to `/signed-out`; inside the panel a refused request shows Connect, and a
message from another origin is ignored.

<a id="the-current-group"></a><a id="a-user-in-several-groups-outside-onshape"></a>

## The configuration in use

`GET /api/me` gives the user's `configurations`, `{id, name}`, at least one, in the order the page
shows them, **Only me** among them, and `last_printer`. The store's `group` is the id of the
**configuration in use**: that of the plate's target. It is sent as `X-PenguinSlicer-Group` on
every request that acts for a configuration
([The current group](../contracts/wizard-front-server.md#the-current-group)), unless the request
names another with the call option `group` (`api.forConfiguration(id)`).

- **The module** `src/configurations.js`: `configurationsOf(me)` (a front server of before names
  only `groups`, which are then the configurations), `configurationName`, `severalConfigurations`,
  `configurationOf(item, asked)` (an item's own `configuration`, else the one asked for, as a front
  server of before answers), `printersOf`, `byConfiguration` (the headings' order) and
  `configurationComing(state)`.
- **The user chooses a printer, never a configuration,** in a tab and in Onshape's panel alike:
  choosing a row of the Printer menu writes the plate's target and the store's `group` in one
  change. The open document and its company choose nothing.
- **Another configuration in use.** The page holds one configuration, one set of catalog entries and
  one table worked out at a time. When `group` changes, those of the new one are read as at the
  opening, `configurationOf` naming the one still held; an answer for a configuration no longer in
  use is dropped by the id it was asked for. The filament and the profile are then found by **name**,
  since ids mean something within one configuration only. A filament not there gives way to the
  filament and profile a new plate starts on; a profile not there to that filament's first profile
  that the printer type and nozzle can use, and the changes go with it. What was replaced is
  `plate.replaced`, the Settings step's line until the next choice (`NO_SUCH_FILAMENT_SET_UP`,
  `NO_SUCH_PROFILE_SET_UP`, `ARE_CHOSEN`, `IS_CHOSEN`).
- **While it is coming** (`configurationComing`), Filament and Profile show the names chosen and open
  no menu, and leaving the Settings step is held (`CONFIGURATION_COMING_HELD`). Beside sliced parts,
  on the Preview and Send steps, it waits as a newer configuration does
  ([A plate that is open when the configuration changes](#a-plate-that-is-open-when-the-configuration-changes)),
  with no line of its own; `configurationWaiting.missing` says what it lacks.
- **The configuration is always usable.** Stored
  differences that break a rule are answered with `unusable` and the built-in default alone in
  their place; the steps show nothing of `unusable`, and the configuration area says it at the
  top of each section's first screen ([The configuration area](#the-configuration-area)). The
  wizard has no step for a configuration it cannot use.
- **The configuration is read again** at every move between steps, when the page becomes
  visible again, when the Filament or Profile menu opens (at most once every
  `MENU_READ_GAP_MS`), and when the configuration area closes or saves, through the panel's
  `reloadConfiguration()` ([The configuration and the table of
  settings](#the-configuration-and-the-table-of-settings)). If the chosen filament or profile is
  gone from it (found by the configuration's id first, then by name, exactly), the start of a new
  plate or the filament's first profile takes its place and a notification says which.

### The order of the opening

`wizard/src/opening.js` opens the page, after which the document is marked `data-opened`:

1. `GET /api/settings-table?format=2` and `GET /api/me` at once; neither acts for a configuration.
2. The plate from the browser's storage for `user.id`, of whichever configuration
   ([What the browser keeps](#what-the-browser-keeps)).
3. `GET /api/printers?configurations=all` and `GET /api/configurations` (the printer types for
   download of each, the store's `downloadPrinters`) at once. Until they have answered `group` is the
   plate's while the user has it, else the first of `configurations`, and nothing of that
   configuration is read.
4. The plate's target, its own or the rule's
   ([Which printer a plate is for](#which-printer-a-plate-is-for)), and with it `group`.
5. `GET /api/configuration?shape=new` for that `group`, then `POST /api/catalog/entries`
   ([The configuration and the table of settings](#the-configuration-and-the-table-of-settings)).

A list refused, or still failing `ROW_SLOW_S` after its first failure (the call option `onSlow`),
is not waited for: the page goes on with step 5 for the `group` of step 3. A list that comes later
with the target in another configuration is taken as another printer chosen. The store (`wizard/src/state.js`) holds `user`, `groups`,
`configurations`, `configurationOf`, `lastPrinters`, `downloadPrinters`,
`group`, `plateId`, `configuration` (the merged configuration worked out for the plate's printer
type and nozzle, `resolveConfiguration`), `configurationFor` (the printer type and nozzle it is
worked out for), `catalogEntries`, `configName`, `settingsTable` (`tableView`) and `printer` (the
table's catalog entry of that printer type and nozzle, from `catalogPrinter` in
`wizard/src/configuration.js`); `configSource` stays in the store's shape and is no longer set.
Every read of the configuration (`panel.reloadConfiguration()`, a step move, the page visible
again, a menu opening) is coalesced with one in flight, and the table of settings is read again
only when it lacks the printer type and nozzle.
The chosen filament and profile are found by the configuration's ids first, then by name
(`settleChoice`); one gone is replaced by `firstChoice` or by the filament's first profile, and a
notification in amber says which, in the wizard's own words: "PETG-CF is no longer in the
configuration." or "Draft is no longer offered for PETG.", then "The parts now use PETG ·
Structural." (`CONFIG_FILAMENT_GONE`, `CONFIG_PROFILE_GONE`, `CONFIG_NOW_USES` in
`wizard/src/sentences.js`). The same holds when a page opens on a stored plate whose choice has
gone from the configuration since. A shown failure of any of the four reads (a report that is not a quiet
retry, or an answer of a shape the page cannot use, which is `wizard.bad_answer` with the fault in
its `detail`) is a notification in red with the report's sentences; when it is `/api/me`'s, the page
asks nothing for a configuration and stores nothing. Tests: `tests/opening.test.js`,
`tests/opening-configuration-in-use.test.js` (another printer's configuration by name, what is missing,
Go back on the Send step, answers that cross), `tests/configurations.test.js`,
`tests/config-read.test.js` and `tests/configuration.test.js` on Node,
`tests_browser/test_storage.py` in Chromium.

### A configuration the user no longer has

`src/groups.js`. The module that makes every request tells `groups.refused(group)` a
`front.group_not_allowed` to a request made for the configuration in use. The page then reads
`/api/me` and the printers list again, once for refusals that come together. When `/api/me` no
longer lists that configuration, its printers are gone from the list, the plate keeps its parts, its target
goes by the rule for a printer that is gone, with that rule's line, and `group` follows the new
target. The refused request is made again under the new `group`, where it named none of its own. When
`/api/me` still lists the configuration, or cannot be read, nothing moves and the refusal is shown
as it is, once. A stored plate whose `group` the user no longer has is treated in the same way at the
opening. No page is loaded again and nothing is cleared. Tests: `tests/groups.test.js`.

## The configuration and the table of settings

The **configuration** is read with `GET /api/configuration?shape=new`: the built-in default
merged with the group's differences, in format 2
([format 2, an Onshape group's differences](../contracts/configuration.md#format-2-an-onshape-groups-differences);
[the read](../contracts/wizard-front-server.md#the-configuration-format-2-its-history-and-the-catalog)).
Its profiles name no printer profile, filament profile or Orca print settings: each filament
names a catalog filament and each profile its Layers (Thin, Medium or Thick). So the page asks
`POST /api/catalog/entries` for the printer type and nozzle it slices for and every catalog
filament the configuration names (`entriesRequest`, each alias once, in the order first named;
[the wider catalog](../contracts/slice-http-interface.md#the-wider-catalog-and-profiles)), and works
each profile out from the answer (`resolveConfiguration` in `wizard/src/configuration.js`). The
store holds that worked-out configuration, so `layout.js`, `panel/settings-step.js` and
`slicing.js` read each profile's `printer`, `filament`, `process` and `overrides` as they did
with format 1.

**The configuration per plate** (built in stage 2). The printer type and nozzle is the plate's
own: the store's `plate.sliceFor`, which `plate-target.js` keeps from the plate's target and
nozzle chosen ([Which printer a plate is for](#which-printer-a-plate-is-for)), and
`DEFAULT_TARGET`, the H2S with its 0.6 mm High Flow nozzle, until the plate has one
(`opening.js`). A change of `plate.sliceFor` runs `retarget()` after any read in flight: the
entries are asked again only when they lack the new printer type's row of layers, the
configuration is worked out for it (`take`), the store's `printer` (the plate's size) follows,
and the table is read again when it lacks the printer type. So `layout.js`, `settings.js`,
`slicing.js` and `plate-configuration.js` read the profile's `printer`, `nozzle_flow`, `filament`
and `process` as before, and `nozzle_flow` and `process` reach the plate configuration through
the worked-out profile. The opening waits for this before it resolves, so a stored plate's
instances are taken up on the plate's own size. A plate whose filament fits no longer after the
change moves to the first that fits, on every step but Send, with the notification "<alias>
cannot be printed on a <model>." and "The parts now use … · …." (`CANNOT_BE_PRINTED_ON`,
`CONFIG_NOW_USES`). The entries' answer is kept in the store as `catalogEntries`; its fits
cover every printer type, so the Settings step greys a filament or a printer row with no
further read.

Each working-out writes `configurationFor`, the printer type and nozzle it was made for, into the
store, and the opening's answer gives `workedOut()`, which resolves once every change of the
printer type and nozzle asked so far is worked out or could not be. The Preview step's readiness
waits for it (`main.js`), and `slicing.js` never sends a plate whose `configurationFor` is not its
`plate.sliceFor`: it refuses it as `wizard.plate_not_ready`, so a submit inside the entries' read
after a change never goes with the configuration of the printer type before
(`tests/slicing.test.js`, `tests/plate-target-reads.test.js`).

What the page takes from the merged configuration, worked out for the printer type and nozzle:

- **`filaments`**, sorted by name after Unicode case folding (`sortedByName`: upper case then
  lower case, as near as the browser comes to it; two names that fold alike by their own
  characters), in the Filament menu as everywhere. Each keeps its `id`, `name`,
  `catalog_filament` and, when the merge marked it, `no_longer_offered`; format 2 has no colour,
  so the Filament menu draws no square ([The Settings step](#the-settings-step)). Each
  filament's `profiles`, in their order, each with its `id`, `name` for the Profile menu,
  `purpose` as its option's tooltip and `layers`. Picking a filament picks its first profile.
- **Each profile, worked out:** `printer` and `nozzle_flow`, the target's; `filament`, the
  filament profile of its catalog filament that fits the printer type and nozzle, one with a
  form of its own for the nozzle's flow first and one without (standard values on a High Flow
  nozzle) only when no other fits, or null when none does; `process`, the Orca print settings
  the entries' row of the table of layers names for the profile's Layers, or null; `overrides`,
  the profile's own; and `filament_overrides`, its filament changes written for the nozzle's
  flow, a value given for each flow giving the flow's and a flow left out leaving the name out;
  beside them `filament_overrides_flows`, a copy of the profile's `filament_overrides` as merged,
  both flows kept, which the Settings step reads for its line about a change for one flow only
  (stage 3, unit 3J).
  These go into the plate configuration ([Submitting a plate](#submitting-a-plate)). A profile
  with a null `filament` or `process` (its catalog filament lost, or no row for the printer
  type) makes no plate configuration: the Preview step shows the wizard's
  `wizard.plate_not_ready` and sends nothing. The Settings step writes the wider catalog's page
  lines `catalog_lost_shown` and `printer_type_none` for a lost name and a printer type that
  cannot be used ([The Settings step](#the-settings-step)).
- **The plate's size:** `printable_area` and `printable_height` from the table of settings'
  `catalog.printers` entry of the printer type and nozzle (`catalogPrinter`, which reads format
  2's `usable_area` and `usable_height` under those names, matching the entry's `nozzle_flow`
  where the table gives one).
- **`upload_units`**: where the Parts step's switch starts (`"mm"` in the built-in default;
  `parts.units()` falls back to `'mm'` before a configuration is read).

**Where a new plate starts** (`firstChoice`): on PETG · Structural, by the built-in default's
ids `BUILT_IN_START` (`dpetg`, `dpetgstruct`), when the configuration offers PETG and Structural
fits the printer type and nozzle; if Structural is gone or does not fit, PETG's first profile
that fits; if PETG is gone or none of its profiles fits, the first filament by name whose first
profile fits, with that profile; the first filament of all when none fits. Ids, not a place in
a list, since order means nothing in format 2 and an id survives a rename; the page of before
started there too (the built-in default's first filament and first profile), and listing by
name must not move it. A plate's last choice is kept in its stored plate, not here
([What the browser keeps](#what-the-browser-keeps)), and Remove all parts carries it to the
next plate.

**When it is read.** When a page opens (and so after every sign-in), at every move between
steps, when the page becomes visible again (`visibilitychange`), when the Filament or Profile
menu opens (`pointerdown` or `focusin` on `#p-filament` or `#p-profile`, listened for on the
document; at most once every `MENU_READ_GAP_MS`, 1 s, from the last read's start) and from the
panel's `reloadConfiguration()`, which the configuration area calls when it closes and after
every save, so the page takes a saved configuration at once. Every read is coalesced with one in flight. A read whose group,
`revision` and `default_version` equal the held ones changes nothing: no entries are asked and
the store is not touched but for a new `name`. Any other read asks the entries again and puts
the newly worked-out configuration in the store, settling the plate's choice (`settleChoice`:
by id, then by name; [The configuration in use](#the-configuration-in-use)). The menus' reads come from the
document's listeners in `opening.js`, since the menus are drawn by `panel/settings-step.js` and
wired in `main.js`; a hook from the Settings step's menus may replace them.

**Older answers during a deploy's overlap**, by `X-PenguinSlicer-Version` on each answer
([the contract's rule](../contracts/wizard-front-server.md#get-apiconfigurationshapenew)). An
answer in format 1 (`isFormat1Answer`), from a front server older than the page or older than
one the page has heard, is retried quietly with the one retry policy's waits (`retryWaitS`) on
the page's clock. An answer in format 2 from a front server older than one the page has heard
is ignored, so a filament a newer release adds never comes and goes; while the page holds no
configuration, it is retried quietly too. "Heard" counts every answer's version heard through
`api.onVersion` from the opening on, and the configuration answer's own. A format 1 answer that
is neither is the wizard's `wizard.bad_answer`, shown. The page's own version and clock are
parameters of `openWizard` with defaults (the `<meta>` as `main.js` reads it, `realClock`).
Two refusals from a front server older than the page are retried quietly by the request module
itself (`api.js`, `retry.isOlderServersRefusal`, the answer's version against the page's own by
`reloading.isNewer`), like any quiet failure, until the page's own front server answers:
`front.no_such_request` to `POST /api/catalog/entries`, and `slice.bad_plate_configuration` to
`POST /api/slices` (a front server of before passes the submit's configuration ids to the slice
service of now, which refuses them). So the entries' read and a submit during the overlap show
nothing to the user. From a front server as new as the page, each is its caller's, as before
(`tests/api.test.js`, `tests/config-read.test.js`).

The **table of settings** comes from `GET /api/settings-table?format=2`, as the slice service
that is running supplies it ([format 2](../contracts/settings-table.md#format-2)): the settings,
the filament settings and the catalog's printer types and nozzles, with no process values. The
page asks for it when it opens, beside the configuration, since the Layout step's figures line
takes the plate's size and height from it and advanced settings draw from it; it asks again
only when the table it holds lacks the printer type and nozzle
([`GET /api/settings-table`](../contracts/wizard-front-server.md#get-apisettings-table)). The
store's `settingsTable` is the table with the entries' `process_values` over any of its own
(`tableView`), so a profile's value of a setting is read from one place. It keeps both in the
page's memory only. `503 front.slice_unreachable` to any of these reads is a quiet retry.
`POST /api/catalog/entries` acts for no group: `api.js`'s `NO_GROUP` lists it and
`GET /api/catalog/offered`, so neither carries `X-PenguinSlicer-Group`.

Tests: `tests/configuration.test.js` (the filaments by name after case folding, the profile
worked out with and without a form of its own for the flow, the filament changes for the flow,
the start on PETG · Structural with each fallback, by id then by name), `tests/config-read.test.js`
(no change on an equal read, a new `default_version`, step moves coalesced, visibility, the
menus' one-second gap, a format 1 answer from an older front server retried quietly, an answer
older than one heard ignored with the plate never moving, an ignored answer retried while
nothing is held), `tests/opening.test.js` and `tests/api.test.js` (`NO_GROUP`). The fake front
servers answer as a group with no differences does: `shape=new` gives the built-in
default merged (`builtInDefaultAnswer` / `built_in_default_answer`), `format=2` today's settings
with the format 2 example's filament settings and catalog, and the entries are worked out from
the request over today's catalog (`catalogEntriesFor` / `catalog_entries_for`); the examples
whole are read only by the tests that need them. The Python fake's `configuration_new` sets the
answer of every `shape=new` read, and `new_answer(...)` gives a configuration in the new form.

### The profile's value of a setting

The **profile's value** of a setting, shown in advanced settings' "Profile 0.012 mm · Reset" and
in the change details, is the configuration profile's own override of that setting when it
has one, and otherwise the catalog entries' `process_values` for the profile's `process`, the
Orca print settings its Layers name ([the wider catalog](../contracts/slice-http-interface.md#the-wider-catalog-and-profiles)),
read through the store's `settingsTable` (`tableView`). Against a front server of before, which
answers the table in format 1, the table's own `process_values` serve
([Process values](../contracts/settings-table.md#process-values)). A **change** is the user's
value of a setting that differs from the profile's value; a change put back to the profile's
value is no change.

Tests: picking a filament picks its first profile; a profile's purpose is its option's tooltip;
the plate's size and height come from the catalog entry of the printer type and nozzle; the
profile's value is the override when there is one and the process value otherwise. Built:
`profileValues` and `profileValue` in `wizard/src/settings.js`, tested in
`tests/settings.test.js`.

### A plate that is open when the configuration changes

**As built, stage 3** (units [3A](../docs/orchestration/before-other-teams/build/3A.md),
[3W5](../docs/orchestration/before-other-teams/build/3W5.md) and
[3J](../docs/orchestration/before-other-teams/build/3J.md), Sun 2026-12-20), from
[the editing design's details, "A plate that is open"](../docs/specs/2026-12-15-editing-a-groups-configuration-design-details.md#a-plate-that-is-open).

- **The seam** (`opening.js`, which takes every read): a newer read is held as
  `state.configurationWaiting` (`{revision, default_version}`) while `waitsForSlice(state)` says
  so, and taken when `takesWaiting(state, before)` says so or `takeWaiting()` is called. A read asked
  with `reloadConfiguration({ownSave: true})` is taken at once, also when it follows a read in
  flight, which a second read started after the save serves (counted by `ownSaves` and
  `ownServed`, so a read begun before the save never takes it at once; 3A, choice 6). The area's
  save, Save as profile and the History ask it so. A read with an equal `revision` and
  `default_version` changes nothing.
- **The two rules** (`configuration.js`). `waitsForSlice(state)`: true while the plate has a
  sliced file (`sliced`) or a slice of it runs (`sliceRunning`), never once its sliced file has
  expired. `takesWaiting(state, before)`: a move to the Parts, Settings or Layout step, or the
  slice waited for going away (`waitsForSlice` true before and false after: a failure, an expiry,
  a plate changed so its sliced file no longer stands), since the next slice must use the newer
  configuration (3W5, choice 2).
- **`sliceRunning`** is the store's, kept by `createResult` (`result.js`) from the slicing card:
  true while the card follows a slice, not while it only waits for parts still arriving, set in a
  microtask after the slicing change is told and only when it changes; `state.js` names it and
  starts it `false` (3W5, choice 1; 3J).
- **The line**: `result.changed()` gives `{text, action, run}` while the plate is sliced and
  `configurationWaiting` is set, `run()` being `takeWaiting()`; the text `CONFIG_CHANGED_AFTER_SLICE`
  (`src/sentences/open-plate-sentences.js`), the button the slicing card's `SLICE_AGAIN`. The Send
  step draws it with `configChangedLine(line)` (`panel/send-step.js`: a `p.grey-line`, class
  `config-changed`, button `config-slice-again`) as the last line of its line table's grey row
  (3W5, choice 4), reading it from `result.changed()`, so the result and the Send step share one
  model; `main.js` passes the Send step no `takeWaiting` (3W5, choice 5; 3J). The Preview step
  (`panel/preview-step.js`) draws the same line after the figures and draws again when
  `configurationWaiting` changes (3J). `open-plate.css` keeps Slice again on one line.
- **Slice again takes the waiting configuration and nothing more** (3W5, choice 3): a plate it
  changes is no longer the sliced plate, and `slicing.js`'s invalidation slices it again on the
  Preview step; when it changes nothing the parts are sliced with, the sliced file stays, the line
  goes and the page stays on its step.
- **A removed filament or profile** is replaced by `settleChoice` and `firstChoice` (stages 1 and
  2) with `CONFIG_FILAMENT_GONE`, `CONFIG_PROFILE_GONE` and `CONFIG_NOW_USES`: at once before a
  slice, and only when the waiting configuration is taken after one (3W5, choice 6).

Tests: `open-plate.test.js` (both rules as tables, `sliceRunning`, the line and Slice again, the
opening with the rules as built), `opening-waiting.test.js`, `preview-config-changed.test.js`;
`tests_browser/test_invalidation.py` (the configuration read on the Send step waits, the sliced
file stays on offer with the line, Slice again slices with the new values) and the stage 3 walk;
the look rows `send-config-changed` and `preview-config-changed` of `look_configuration_3W5.py`.

## The configuration area

**As built, stage 2** of the plan before other Onshape groups (Thu 2026-12-17, against the fake
front servers and the fake host; its browser suite run on the merged branch), from
[the configuration button and the area](../docs/specs/2026-12-15-editing-a-groups-configuration-design-details.md#the-configuration-button-and-the-area)
and [Reading and saving](../docs/specs/2026-12-15-editing-a-groups-configuration-design-details.md#reading-and-saving).
Its sections are the Printers section (stage 2), then stage 3's (Sun 2026-12-20): one section
for each filament, Add a filament, Import from Bambu Studio or Orca Slicer (Fri 2027-01-01) and the History.

### The gear, the band and the sections

- **The gear** `#config-open` (`src/index.html`) stands on the header's top line, between the help
  icon and the printer-status icon. It opens the area and, pressed again, closes it. Its
  tooltip and its accessible name are "Configuration" (`GEAR_TIP`), and it has the class `on`
  while the area is open.
- **The configuration shown** (of
  [choosing a printer](../docs/plans/2027-01-01-printer-choice-plan.md)) is known to the area alone.
  `area.open(section, screen, {configuration})` names it; left out, an area already open stays on
  its own, and one that opens takes the configuration in use (the store's `group`), or Only me (the
  configuration whose id is the user's own) for a user with no printer in any. Each opening has its
  own view (`src/config/view.js`, `createConfigurationView`): `store`, in which `group`,
  `configName`, `printers` and `catalogEntries` are the configuration shown's, and `api`, whose
  requests name it. Sections read both from `host.context`, so an answer that comes after another
  one is shown still belongs to the one it was asked for. While the configuration shown is not the
  one in use, its catalog entries are asked with `POST /api/catalog/entries`, and until they
  come no filament reads as lost.
- **The menu of configurations** (`#cfg-conf-btn` in `.cfg-cap`, `#cfg-conf-menu`) is there when
  the store's `configurations` has several. Choosing one goes through the guard, then opens the
  same section in it, or Printers where it has none. Escape and a click elsewhere close it.
- **The area** (`src/config/area.js`, the markup `#config`, the style `src/css/config.css` taken
  from the later mockup's `config.css`) is a view over the panel, as advanced settings is: what it
  covers (`#wiz-header`, `#wiz-body`, `#wiz-nav`) is inert. Opening puts the focus on the band's
  first visible control (the menu button below 480 px, Close from 480 px); closing gives it back to
  the gear. `createConfigArea(...).open(section?, screen?, params?)` opens on a named screen, else
  on the first section, Printers. A section the user chooses before the configuration is read stays
  when the answer comes, and so does the menu of sections if it is open. A read that fails is said
  in place of every section's screen, with Try again where the report is `retryable`.
- **The six rules of the navigation.** (1) One band with Close at its right end: the menu of
  configurations, or for a user with one "Configuration · <name>" (`AREA_CAPTION`), cut with "…" and
  whole as its tooltip. (2) The registry's sections
  (`src/config/sections.js`) as one list from 480 px and as the band's menu below it (container
  queries), each scrolling within its place; the menu closes on a choice, a click elsewhere or
  Escape, and Escape closes nothing else; it keeps the current section in view. (3) On an item or
  a task, the back button "‹ <label>" (accessible name "Back to <label>"), in the band's second
  row below 480 px and at the head of the right column from 480 px; the focus stays on it, or on
  the menu button, when the band is drawn again. On a section's own screen below 480 px the
  band's second row is the menu of sections. (4) The title's line (`.cfg-kind`) at the top of the
  column, the names `host.title(text, line, {names})` is given (what the item belongs to: the
  filament of a profile, the Onshape group, the printer connector) set apart in a `b` in the
  darker colour, as the mockup's `kindLine` (`kindParts`; the stage 3 review's N7). (5) One form with one foot. (6) A confirmation in place of the foot.
- **One guard on every way off a form:** the back button, a section, Close, another
  configuration and a screen's own `host.open`. It asks at the top of the form.
- **A screen left while its save is being answered** is kept with what was typed in it, and the
  user stays where they went. Once saved, its green message waits in the section the save belongs
  to, and the screen shown, unless the user has clicked or typed in it, is drawn from the new
  configuration. Refused, the refusal's sentence shows at the top of the screen the user is on, and
  going back to the section shows the form as it was left with the refusal above its foot. Closing
  the area first shows such a refused form again and asks. Saves are sent one after another, each based on
  the configuration the one before it left.
- **The area closed while a save is being answered** closes at once, as the user asked, however
  slow the answer. The screens still waiting are kept beyond the closing in the page's memory, with
  the read they were made on, for the Onshape group they were made for (`left`). Saved: the screen
  is dropped, nothing is said, and the page takes the new configuration. Refused: the panel's
  notification says what was refused ("PETG: …", the refusal's own sentences; for a conflict
  `CONFLICT_NOT_SAVED` in place of the sentence that names the form's buttons), with "Back to PETG",
  which opens the area on the screen as it was left. Opening the area by the gear shows that screen
  too, with no new read, so that another user's save since then is met as a conflict. When the
  save was made for another configuration than the one in use, the notification names it, and its
  button shows that configuration again. `configDirty` stays true while a form is kept so.
- **A screen's own requests** (every one of the Printers section's: a printer's name and nozzles, its
  access code and IP address, its removal, a printer connector's name and removal, a pairing, an
  addition; and the History's saves) follow the same rules through `host.refused({what, todo, gone})`,
  `host.during(work)` and `configuration.hold`. An addition's save lasts until the addition has its
  result, so a user who leaves meanwhile is asked nothing; a connection change taken by the relay
  keeps its screen until its first result (`changeEnded()`), since the printer may still reject it.
  An item removed by another user is said too, with nothing to go back to. No typed access code or
  serial number is in a refusal's sentences or leaves the form's memory (`printers-refusals.test.js`).
- **A saved configuration that cannot be used** (a read answered with `unusable`): "The saved
  configuration of <name> cannot be used." and "PenguinSlicer uses its default until a change is
  saved here." at the top of each section's first screen, its `why` under Details.
- **The area's own read.** The area reads the configuration shown itself
  (`GET /api/configuration?shape=new` with the request option `group`) when it opens, when another
  one is shown, after each save and after a `409`, and every save names it. When the
  configuration in use becomes another one, the area stays on what it shows. The store holds only
  the worked-out configuration in use, with no `differences` or `revision`, so the area keeps its
  own read. Its state lives in the page's memory only; in the store it sets `configOpen` and
  `configDirty`, each only when it changes. Closing the area, and every save of the configuration
  in use, runs `panel.reloadConfiguration()`, so the page takes the new configuration at once.
- **The section host** that 2A's interface names (`HOST_METHODS`: `body`, `title`, `back`,
  `form`, `changed`, `confirm`, `open`, `tell`, `refused`, `during`, `groups`, `context`). `context.configuration` gives
  `current()` and `save({apply, line, item, itemName, onItem, then})`, which saves, reads again,
  shows the green message and draws the screen again, or goes to `then`. A section may add
  `heading`, `apart` and `add`; a form may add `name`, `task`, `button`, `leave` and `remove`
  (with `remove.confirm`). Stage 3's sections register through the same interface, with what
  [Stage 3's sections and the host](#stage-3s-sections-and-the-host) adds.

### A form and its save

- **The foot** (`src/config/form.js`, `footOf` and `questionOf`, pure). Save is grey until
  something changed, with "Changes not saved" beside it and "Saving…" while it sends; Remove sits
  at the right, off with a tooltip where it cannot be used. A task has one button. After a
  conflict the foot holds Save again and Revert.
- **The questions on leaving:** "<name> has changes that are not saved." with Save, Leave without
  saving and Keep editing; "Leave <task>? What you typed is not kept." with Leave and Keep going;
  and Add a filament's own, "Leave Add a filament? What you ticked is not kept." (`LEAVE_ADD_FILAMENT`,
  for stage 3).
- **One press, one save** (`src/config/saving.js`). `save(...)` makes one save id of 20
  characters of `[a-z0-9]` (`SAVE_ID_RE`) from `crypto.getRandomValues`, applies the screen's
  `apply` to a copy of the read's `differences` (`{format: 2}` when the read has none) and sends
  `PUT /api/configuration` with `differences`, `based_on` (the read's `revision`) and `save`. The
  module that makes every request sends the same id with every try. The page never works out
  differences from a built-in default.
- **What a save shows.** A message in green, amber or red sits just above the foot, as the mockup's
  conflict screens draw it, and survives only the save's own move (the screen drawn again, or
  `then`). The green message is the history's line in words (`LINE_SENTENCE`): "Added Bambu Lab X1
  Carbon, 0.4 mm standard nozzle under For download.", "Removed <model> from For download.", and
  for stage 3 "Removed the filament <name>.", "Added the profile <name> of <filament>.", "Removed
  the profile <name> of <filament>."; a line the page cannot read reads "Changed the
  configuration.".
- **When another user saved first** (`409 front.configuration_changed`): the area reads again and
  `conflictOf` composes one of three amber messages from the newer read's `saved` and from
  comparing the item, by its picker, in the two merged configurations: "<who> saved a change at
  <when>, after you opened this screen." with "Save again to add your change to it, or Revert to
  see it."; "<who> changed <item> at <when>, …" with "Save again to replace that change with
  yours, …"; "<who> removed <item> at <when>, …" with "Your change is not saved. The button at the
  top goes back." on an item or a task, or "… Choose another section." on a section's own form, and
  no buttons. A document with no `saved` gives "Another change was saved after you opened
  this screen.". `savedWhen` writes "4:32 pm" on the same day and "Tue Dec 15, 4:32 pm"
  on another, in the browser's time zone. Save again is a new press on the newer read; Revert
  draws the screen again from it. On a screen with a form, Save again and Revert replace the
  foot's buttons; on one with none (For download's row) they stand inside the message.
  A conflict whose newer read leaves the form refused (stage 3: Add a filament past 20
  filaments after another user's save) has the outcome `held` (`area.js`): no Save again, and
  the form keeps its own foot (`form.js`), its button off with the form's `buttonOff()` as the
  button's title, beside the conflict's sentence with no remedy, since "Save again to add your
  change to it" would be untrue (unit 3J, choice 3). At every conflict the list of sections is
  drawn again from the newer read at once, and a save's `line` may be a function of the read it
  applies to, so the green line after Save again names the item as the newer read has it (a
  filament's rename and a profile's save do; the stage 3 review's N10).
- **A refusal.** A `422 front.configuration_invalid` shows the service's words (`SERVICE_WORDS`),
  with the front server's `detail` under Details: every refusal a screen can cause is prevented on
  the screen. Any other refusal shows in its own words.
- **An unreachable slice service during a save** (open). `front.slice_unreachable` and
  `front.too_many_requests` are quiet retries of the module that makes every request, for every
  request, so the form reads "Saving…" while they last, and after `RETRY_TOTAL_S` (300 s) the panel
  line shows the failure with Try again. No refusal is drawn on the form, though the later
  mockup's `save-unreachable` screen draws the service's words there: that needs the save to stop
  its quiet retries, against the one retry policy's rule for `front.slice_unreachable`. Left for
  the owner to decide.
- **The reload's wait** (`src/reloading.js`): neither moment of [Reloading for a new
  version](#reloading-for-a-new-version) reloads while `configDirty` is true, and once it turns
  false the idle moment is counted from then. It is true for a form with changes not saved and for a
  save with no answer yet, the area open or closed. An open area with nothing changed holds no reload.

### For download and Add a printer type for download

`src/config/for-download.js` (`withForDownload(section)`, applied to `printers` through the
area's option `extend`). For download is drawn after the Printers section's first screen, in its
own part of the body, through a delegate host, so the section's own redraws never touch it.

- **The rows** read "<model>, <d> mm <flow> nozzle" (`PRINTER_TYPE_AND_NOZZLE`). With none:
  "None. Add a printer type to slice for a printer PenguinSlicer does not send to.". A printer type
  no longer offered has the line "No longer offered. It still slices."; one that is lost, "PenguinSlicer
  can no longer slice for this printer type. Remove it and add another.".
- **Remove** asks in its row: "Remove <model> from For download?" with Remove and Cancel.
- **The task** (screen `add_download`, "Add a printer type for download"): Model, Nozzle and Flow,
  Flow only where the size has both (`nozzlesOf`); its first choice is the first offered printer
  type not yet under For download, with its 0.4 mm nozzle where it has one, standard before High
  Flow. It refuses "<model> is already under For download." and has one button, Add. It is off
  with "For download already holds every printer type PenguinSlicer offers." once every offered
  printer type is there. `withAdded` keeps one entry for each printer type, so a Save again after
  another user added the same type still keeps one.

Tests: `config-save.test.js`, `config-conflict.test.js`, `config-form.test.js`,
`config-download.test.js`, `config-download-screens.test.js`, `config-sentences.test.js`,
`reloading-config.test.js`; in Chromium `tests_browser/test_config_area_navigation.py`: each rule
at 320, 479, 480 and 640 px, the keyboard in and out, the menu below 480 px, a form and its foot,
the confirmation and the three ways of leaving, a task's question, a change of Onshape group, the
list and the menu at 3, 9 and 20 sections, For download's cases, a conflict with Save again, a
`422`, a long name at 320 px, and `test_every_stage_2_screen_holds_the_six_rules` over every
stage 2 screen at the four widths, from the page's own printers list. `make -C wizard
look-configuration` (`tests_browser/look_configuration.py`, with each unit's list in
`look_configuration_<unit>.py`) writes each configuration screen beside the mockup's committed
`screens/` picture where one exists, into
`docs/orchestration/before-other-teams/look/configuration/`.

### The Printers section

`src/config/printers/` (`section.js`, `printers-model.js`, `printer-form.js`, `connector-form.js`,
`pair-task.js`, `add-printer-task.js`, `ids.js`, `dom.js`), from
[the Printers section](../docs/specs/2026-12-15-several-printers-design-details.md#the-printers-section).
What a Prusa changes is under [A printer that cannot be connected to](#a-printer-that-cannot-be-connected-to), "As built, a Prusa".
Five screens drawn in the area's host: `list`, `printer`, `connector`, `pair` and `add`. It reads
the printers list from the store ([The printers list](#the-printers-list)) and writes through the
printer routes, never through the configuration's save; after each write it asks the list again
(`printersList.refresh()`). Every sentence is in `src/sentences/printers-sentences.js`; a sentence
the specs do not quote is marked "(the build's)" there. No sentence puts a printer connector's
name in quotation marks.

- **The rows** (`connectorRows`), in two lists, each under an `h3` as For download is. "Printers": the
  printers by name, those of one printer connector together, the printer connectors by name, with
  "<model> · <state> · <n> nozzles", the state the icon's word ("Printing 61%, Sam Rivera", "…, you",
  "Nozzle not known"), and "Printer connector: <connector>" only when there are several; then "Add a printer to
  <connector>" for each. "Printer connectors": each by name with its status, "Online", "Offline since
  11:12 am", "Offline since at least …", "Offline", "Not heard from since it was paired" or "Pairing";
  then "Add a printer connector". A printer that is not supported has the amber line of its standing; a model not yet
  printed on has the first-prints line; two printers of one model whose serial numbers end alike
  on two printer connectors have both lines of the warning. With no printer connector: "No
  printer connector is paired yet." under "Printers" and its explanation under "Printer connectors". Before the list's first answer: "Reading
  the printers…". Against a front server of before (the list's `before`): "PenguinSlicer is being
  updated. Open this screen again in a minute.".
- **A printer's screen** (`printer-form.js`), one form: Name (1 to 40 characters, `NAME_MAX`,
  unique in the Onshape group); the serial number, IP address and access code; and the nozzles.
  The three values are fetched once as the screen opens with `GET /api/printer/printers/<id>/values`,
  one attempt (`single`, `VALUES_ATTEMPT_S`, 30 s, past the relay's own 15 s so its `504` arrives
  rather than the page's time-out), never retried but by Try again, in five cases: asking ("Asking
  Shop…"), shown, not connected (`delivery.connector_offline`: "These cannot be shown while Shop
  is not connected."), needs a restart (`delivery.connector_needs_restart`, at once from a
  printer connector of before the update: "Shop needs a restart to take PenguinSlicer's update.
  Restart it on its computer, then try again.", with Try again), no answer (any other failure:
  "Shop did not answer."). A `404` printer
  unknown or removed closes the screen. The values live in the form's memory only and go when the
  screen closes (`drop()`; a screen left while a save or a connection change of it has no result
  closes once it has one) or the Onshape group changes. The access code and the IP address each
  have Change and Do not change. The nozzles (at most `NOZZLES_MAX`, 8; sizes from the catalog)
  have Add a nozzle with Size and Flow, a repeated nozzle refused, and Remove, off on the last; the
  fitted nozzle's line and mark stand above them. One Save is one `PATCH
  /api/printer/printers/<id>` with only what changed and the press's save id, then, when a value
  was typed, one `POST /api/printer/connection-change` naming the printer under the same press.
  After a `202` the field is clean and waits; on `rejected`, `address_silent`,
  `address_other_serial`, `not_this_printer`, `not_collected`, `forgotten`, `too_old`, or another
  user's change replacing it, the field takes back what was typed. A refusal of the change's
  request keeps the field open with the refusal under it. The typed value goes after the first
  result or `CONNECTION_CHANGE_KEEP_S`; two lists in a row without the change send it again once
  with its id. An applied IP address becomes the one shown. A name's refusal shows under the name;
  a removed printer closes the form; any other refusal is the form's message. While not dirty the
  form follows the list (another user's rename or nozzle shows); while dirty it keeps the draft.
  The history's lines after a save are worked out from what the press sent (rename, removals,
  then additions), named with the name the server answered. Remove this printer is one `DELETE`.
- **A printer connector's screen** (`connector-form.js`): rename (`PATCH`, last write wins, the
  green line), its refusals, the guide link "Moving this printer connector to another computer",
  and Remove with `?pairing=<paired.at>`. For a user with several configurations the select
  "Configuration" stands after Name. Once another is chosen, a line says who can send to its
  printers there and whose filaments and profiles they use (`MOVE_TO_GROUP`, `MOVE_TO_ONLY_ME`);
  with no printer there is none. Save sends one `PATCH` with what changed of `name` and
  `configuration`, and after a move the Printers list of the configuration shown says what was
  done. A refusal shows on the form, with what was chosen kept.
- **The removal questions.** A printer: "Remove <name>? Nobody in <Onshape group> can send to it
  until it is added again.", in Only me "Remove <name>? You cannot send to it until it is added again."; a printer with a print going: "Remove <name>?" and "<sender>'s print on
  it keeps printing, but PenguinSlicer stops following it." (or "The print on it keeps printing, …"
  when no sender is known). A printer connector: "Remove the
  printer connector <name> and its <n> printers? If it will not run again, delete it from that
  computer. Its files hold their access codes."; with no printer, "Remove the printer
  connector <name>? If it will not run again, delete it from that computer.". The specs' "delete
  its folder" says "folder", which `tests/user-words.test.js` refuses in any sentence the page
  writes. The question is worked out when Remove is pressed, as a print may have started.
- **Add a printer connector** (`pair-task.js`): Code, Name, Pair; `POST /api/printer/connectors`
  `{code, name}`; its refusals. A lost answer whose resend meets the wrong code counts as paired
  when `GET /api/printers` lists a printer connector of that name paired by this user. Its success
  names the printer connector by the name sent ("The printer connector Shop is paired. Add its
  printers next."), since the answer holds no name.
- **Add a printer** (`add-printer-task.js`): the four fields (name, serial number of 8 to 32
  letters and digits, IP address, access code) in the tab's memory only; the addition id (`c` and
  16 hexadecimal digits, from a cryptographic generator, `ids.js`) made at the press and sent with
  every repeat; every result's sentence; the fields kept on any result but `applied`, with a new
  id at the next press. When two lists in a row lack the addition it is sent again, at the one
  retry policy's waits (`retryWaitS`), until `ADDITION_RESEND_FOR_S` (600 s) after the press; a
  printer id seen in the list while its addition is no longer listed counts as `applied`. The
  success lines: "<name> is added. Everyone in <Onshape group> can now send to it." (or the
  not-supported line in its place), the first-prints line, the reported nozzle, the
  two-printer-connectors warning.
- **Names in the outage's and connection change's sentences.** `namesOf(printer)`
  (`src/outage-sentences.js`) names the printer and its printer connector for a printer of `GET
  /api/printers`, which carries `printer_connector`, so those sentences name the printer and the
  printer connector by their names in place of "the printer" and "the printer connector"; a printer of `GET /api/printer` (a front
  server of before) keeps "the printer". The list carries no address, so the outage's sentences
  take their forms without one; the second part's address and typed value are the form's own held
  values, never one from the server.

Tests: `printers-section-model.test.js`, `printers-names.test.js`, `printer-screen-values.test.js`,
`printers-tasks.test.js`, `printers-section.test.js` (the screens in the fake host, a front server
of before included), `printers-api.test.js`; in Chromium `tests_browser/test_config_printers.py`
(the section inside the real area) and the navigation test above; the look list
`look_configuration_2W2.py`.

### Stage 3's sections and the host

**As built, stage 3** (Sun 2026-12-20; units [3A](../docs/orchestration/before-other-teams/build/3A.md)
and [3J](../docs/orchestration/before-other-teams/build/3J.md)).

- **Registration.** `src/config/stage-3.js`, `registerStage3Sections({registry, deps, make})`,
  called by `main.js` after Printers, registers in the list's order the filaments' provider (given
  3W3's `profileScreens`), Add a filament and the History; a factory that gives `null` registers
  nothing. `deps` holds `api`, `store`, `clock`, `storage`, `panel`, `pageLine`, `saveFile` (the
  sliced file's download seam), `doc`, `printersList` and `reloadConfiguration(options)`.
- **Sections made from the configuration.** `registry.registerEach({id, sections(read)})`: the
  area expands a provider's sections at its place from the configuration as last read, so the
  list shows one section per filament, under the heading the provider gives. A section id may hold
  figures (`filament_<id>`, `filamentSectionId(id)`, `filamentIdOf(sectionId)`). A section no
  longer listed (a filament removed) opens the first section in its place. The names of stage 3's
  sections and screens are `STAGE_3_SECTIONS`, `FILAMENT_SCREENS` (`filament`, `profile`,
  `add_profile`, `profile_advanced`), `ADD_FILAMENT_SCREENS` (`search`) and `HISTORY_SCREENS`
  (`entries`) in `sections.js`. One section per filament, not one section with the filament as
  a parameter, so each filament is its own row marked current by its id (3A, choice 4).
- **The host gains** `groups({label, items, current, choose} | null)`: while a screen shows
  them, its groups stand in the list's place and in the band's menu, the band's second row holding
  the way back and a menu button named "Advanced settings: <group>"; leaving the screen puts the
  sections back (`.grp`, `.cfg-it-name`, `.cfg-n` in `config.css`). The list's accessible name is
  "Advanced settings", not the mockup's "Groups of settings", which says "group" alone (3A,
  choice 3). `host.back(label, open, {keep: true})` calls `open({kept: true})` without the guard,
  so a profile's advanced settings go back to the profile's screen with the draft and "Changes not
  saved"; a plain `back` asks as before (3J). `context.configuration.reload()` reads the Onshape
  group's configuration again and draws nothing, so the next save of any section is based on it;
  the History uses it after a Put back, a file's save and a `409` (3J, choice 2). A form may give
  `buttonOff()`, written as the off button's title (3J, choice 4). A screen's
  `apply(differences, read)` gets the read it applies to, since an edit by id needs the merged
  configuration, the newer read at Save again.
- **Shared rules.** `src/config/differences.js` edits the differences by id (`isBuiltInId`,
  `newItemId`, `filamentOf`, `profileOf`, `newFilament`, `addFilaments`, `renameFilament`,
  `removeFilament`, `addProfile`, `changeProfile`, `removeProfile`, `ItemGone`): an added item is
  edited in place, a built-in default's item through `changed`, holding only what differs, a
  setting taken away as `null` and a flow taken away as `null` in its flows, so every untouched
  field keeps following the built-in default. `src/config/profile-changes.js` reads a profile's
  changes (`layersWord`, `entryOf`, `isPerVariant`, `followsNozzle`, `valuesOf`, `splitValues`,
  `valueForFlow`, `withFlowValue`, `valueWords`, `settingMarks`, `lostSettings`), its words in
  `src/sentences/profile-words-sentences.js`.
- **Each unit's own files.** A sentence file each (`filaments-`, `advanced-`, `profiles-`,
  `history-` and `open-plate-sentences.js`, every key prefixed), a key list each
  (`tests/sentence-keys/3W1.js` to `3W5.js`), and a style sheet each linked from `index.html`
  (`filaments.css`, `advanced.css`, `profiles.css`, `history.css`, `open-plate.css`).
  `config.css` holds one rule for every text and search box of the area, white with its focus,
  the stage 2 screens' included (3J).
- **The fake front servers** answer every stage 3 route from the contract's examples, with
  `filamentValuesFail` / `filament_values_fail`, `profileProblems` / `profile_problems`,
  `refuseConfiguration` / `refuse_configuration`, and the configuration kept
  (`keepsConfiguration` / `keeps_configuration`, `keepConfiguration` / `keep_configuration`,
  `tests/fakes/configuration-kept.js`, `tests_browser/fake_configuration.py`): a stale `based_on`
  answered `409`, a repeated save id as its first answer, `saveFirst` / `save_first` and `addEntry`
  / `add_entry`. The merge is ported for the fakes only and held to the contract (the differences
  example merged gives `configuration-new.json`). A save's entry carries one fixed line; the
  `put_back` line carries the Onshape group's name in `name` and the entry's time in `value`, as
  the front server writes it. One scenario, `tests/fakes/stage3-scenario.json`, is played on both
  fakes.

Tests: `config-area-stage3.test.js`, `config-differences.test.js`, `config-profile-changes.test.js`,
`config-stage3-wiring.test.js`, `opening-waiting.test.js`, `fake-front-server-stage3.test.js`,
`sentences-rules.test.js` (a name two sentence files export), `stage-boundary-3.test.js` (a stored
plate and state of the stage 2 page, `tests/fakes/before/stage-2-storage.json`, read whole, and
every key the stage 3 page writes kept in its stage 2 form); `tests/python/test_config_screens_stage3.py`
and `test_fake_front_server_stage3.py`. The list of stage 3's screens is
`tests_browser/config_screens_stage3.py` (31 rows: unit, name, section, screen, the mockup's
picture). `test_config_area_navigation.py::test_every_stage_3_screen_holds_the_six_rules` holds the
28 rows that stand in the area to the six rules at 320, 479, 480 and 640 px, every control of an
item's or a task's form above its one foot, and every text box white: each screen is reached once
at 640 px by its unit's own reach and the viewport set to each width, since the area lays itself
out by container queries (3J, choice 5). `tests_browser/test_stage3_walk.py`: Generic PETG added,
a profile Strong added with its Layers, Wall loops and a High Flow nozzle temperature changed in
its advanced settings and kept by the back, one Save, the Settings step offering it, the plate
configuration carrying the ids, `filament_overrides`, the change and Thin's Orca print settings,
another user's change shown with Slice again on the result, a Put back taken at once, and an
entry downloaded. `make -C wizard look-configuration` draws every screen of the three stages
(108 pictures, unit 3J).

### A filament's section and Add a filament

**As built, stage 3** (unit [3W1](../docs/orchestration/before-other-teams/build/3W1.md)), from
[a filament's section](../docs/specs/2026-12-15-editing-a-groups-configuration-design.md#a-filaments-section)
and [the catalog's search](../docs/specs/2026-12-15-wider-profile-catalog-design.md#in-the-configuration-area).
`src/config/filaments/` (`filament-sections.js`, `add-filament.js`, `filament-model.js`,
`catalog-search.js`), sentences in `src/sentences/filaments-sentences.js`, style in
`src/css/filaments.css`.

- **The provider** `createFilamentSections(deps)` gives one section per filament, alphabetical
  after case folding, the first under "Filaments" (`FILAMENTS_HEADING`), each labelled with the
  filament's name and the merged configuration's `display_suffix`. Its `filament` screen lists the
  profiles' rows ("<purpose> · <Layers>", `FILAMENTS_PROFILE_LINE`) opening `profile` with
  `{filament, profile}`, Add a profile opening `add_profile` with `{filament}`, then This filament:
  Name and the read-only From PenguinSlicer's catalog with the catalog filament's line, following
  `store.catalogEntries` while shown: lost (`FILAMENTS_LOST`, amber), no longer offered (the merged
  configuration's `no_longer_offered` or the entries' `offered: false`), or
  `FILAMENTS_HIGH_FLOW_STANDARD` (a High Flow fit with `no_high_flow_form` on a printer type and
  nozzle of `groupScope`'s `highFlow`: this Onshape group's printers' High Flow nozzles and its High
  Flow printer types for download, else the built-in default's; the entries' answer carries fits on
  all 58 printer types and nozzles whatever was asked, the stage 3 review's F2). A profile's row whose profile
  holds a lost setting or a refused value carries 3W2's `ADVANCED_SETTING_LOST` or
  `ADVANCED_VALUE_REFUSED` in amber (3W3).
- **One form**: Save renames by one save (`renameFilament`, line `filament`/`renamed`, `onItem:
  false`); the name's two refusals (`FILAMENTS_NAME_LENGTH`, 40 characters; `FILAMENTS_NAME_TAKEN`)
  under the field with Save off; the taken name compared after case folding, though the front
  server's rule compares exactly, so two names that read alike stay apart in the Filament menu
  (choice 2). Every typed name and purpose of stage 3 (a filament's Name, a profile's Name and What
  it is for, Add a profile, the Save as profile dialog) goes through `src/panel/typed-names.js`:
  control and invisible characters (`\p{Cc}\p{Cf}\p{Cs}\p{Zl}\p{Zp}`, a zero-width space among them)
  dropped as typed, names compared by `nameKey` (trimmed, NFKC, case folded, so a full-width
  "ＰＥＴＧ" is PETG), lengths counted in characters as the front server counts them (`nameLength`; the
  dialog cuts at 40 characters with its box's `maxLength` at twice that). A look-alike letter of
  another script (a Cyrillic "Р") is another name; the front server, which compares exactly, takes
  any name a hand-written request sends (the stage 3 review's N2 and N3). Remove this filament asks in place of the foot (`FILAMENTS_REMOVE_ASK`, naming every
  profile), removes by one save and opens the next filament by name (choice 8); off for the only
  filament with `FILAMENTS_ONLY`.
- **Add a filament** (`add_filament`, `add: true`, screen `search`, `leave: LEAVE_ADD_FILAMENT`):
  `GET /api/catalog/offered` read when it opens ("Reading PenguinSlicer's catalog…",
  `ADD_FILAMENT_READING`, the build's), dropped when it closes, a late answer drawing nothing. The
  count line in the singular for one (choice 4), the search box and the Brand, Material and Printer
  menus filter as typed; a ticked box stays ticked while hidden. Your printers (`groupScope`) is the
  printer types of the Onshape group's supported printers, then its printer types for download the
  catalog holds, else the built-in default's (choice 5). A row's High Flow line shows when one of
  its filament profiles lacks the High Flow form for an Orca printer profile on which the Onshape
  group has a High Flow nozzle (choice 6). Add is one save of every ticked row in the rows' order,
  each with two ids made once for the press, so Save again adds the same filaments; each new
  filament has one profile, "Standard", purpose "<alias> as Orca ships it" cut to 120 characters,
  Layers `medium`. A second filament on one catalog filament takes the next number free ("Generic
  PETG 2"), an alias past 40 characters cut to 40, names compared after case folding (choice 1).
  Add then opens the first new filament's section with `params.added`, which tells every added
  filament's line once, joined (choice 7). Add is off past 20 filaments counting those ticked
  (`addLimit`), its reason `ADD_FILAMENT_AT_MOST` the button's title through `buttonOff()` (3J).

Tests: `filaments-model.test.js`, `filaments-search.test.js`, `filaments-section.test.js`,
`filaments-add.test.js` on Node; `tests_browser/test_config_filaments.py` (inside the real area
against a front server that keeps the configuration: the list's order, a rename, the removal
question, Add's one save with its green lines, the question on leaving, no sideways scroll at 320
and 640 px); the look list `look_configuration_3W1.py`.

### A profile's screen and its advanced settings

**As built, stage 3** (unit [3W3](../docs/orchestration/before-other-teams/build/3W3.md)), from
[a profile's screen and its advanced settings](../docs/specs/2026-12-15-group-profiles-design.md#a-profiles-screen-and-its-advanced-settings).
`src/config/profiles/` (`profile-screens.js`, `profile-advanced.js`, `profile-model.js`),
sentences in `src/sentences/profiles-sentences.js` (3W2's taken name, lost setting, refused value,
"Also set by" and tab words imported), style in `src/css/profiles.css`. The rows and controls of
advanced settings are one module, `src/panel/setting-rows.js` (`createSettingRows({doc, prefix,
source, tip, refusal, was, notes, flowLabel, flowName})`), used by the Settings step (prefix `adv`,
every id and sentence as before) and by a profile's advanced settings (prefix `padv`), with
`source.flows(setting)` drawing a field per flow (`<prefix>-<name>-<flow>`, a flow's changed field
marked `differs`) and `source.readOnly(setting)` a value with no control.

- **A profile's screen** (`profile`): title the profile's name, line `PROFILES_OF`, back button the
  filament's name. Name (`PROFILES_NAME_LENGTH`) and What it is for (`PROFILES_PURPOSE_LENGTH`, the
  build's; control characters taken out as typed), a name another profile of the filament holds
  refused after case folding (choice 6); Layers; What it changes in the table's words, each setting
  named so that no other setting of the table reads the same (`changeName`: its full label, else its
  label with `SAME_LABEL_WORDS`'s words or its group in brackets, "Fan speed (min fan speed
  threshold) 50 %"; a fast test holds every name of the real table apart), Orca's unit "money/kg"
  read "per kg" (`SETTING_UNIT_WORDS`; the advanced settings' rows keep Orca's unit beside the field,
  as Orca shows it; the stage 3 review's N8), per-flow
  values flow by flow, or `PROFILES_NOTHING_YET`; a lost setting or refused value in an amber box
  with Drop this setting, then `PROFILES_DROPPED` with Keep it; Edit advanced settings; the
  example (`PROFILES_EXAMPLE`: the first supported printer by name with its fitted nozzle, else the
  first of its list the catalog holds, else `PROFILES_ON_DEFAULT`; its row of the table of layers
  from the catalog entries held, else `POST /api/catalog/entries` asked once for the page's life,
  one attempt, the line left out with no answer, choice 5); the catalog filament's line in 3W1's
  words (choice 10). Save writes the profile by id (`changeProfile`) with one line, the first that
  applies of `profile`/`renamed`, `profile_purpose`, `profile_layers`, `profile_settings` (choice
  4). Remove this profile is off for the only profile (`PROFILES_ONLY`), asks
  `PROFILES_REMOVE_QUESTION` in place of the foot, then opens the filament's section.
- **Marks.** A built-in default profile's settings beyond the table, print and filament alike, are
  listed under "Also set by" and never marked lost; a profile the Onshape group added is marked for
  each, but a filament setting the table lacks held at a value a profile of the built-in default
  holds (`heldByBuiltIn`, over the page's copy `src/config/built-in-held.js`, held equal to the
  built-in default's example by `tests/built-in-held.test.js`, the slice service's own rule): a
  profile added from G-Flex PETG's Standard, or saved from it, lists those 14 under "Also set by"
  and slices (the stage 3 review's F1); a value refused by its entry is marked on every profile
  (choice 2). A lost setting is
  named by Orca's name, with " (filament)" when held in `filament_overrides` (choice 3).
- **Its advanced settings** (`profile_advanced`): title "Advanced settings", line
  `PROFILES_ADVANCED_LINE`, back "‹ <profile>" through `host.back(…, {keep: true})`; the tabs with
  their counts; the tabs' sections as `host.groups` under the headings "Print settings" and
  "Filament", ids `<tab>:<section>`, which tab and section kept for the page's life per profile
  (choice 8); `PROFILES_BASED_ON_PRINT` and `PROFILES_BASED_ON_FILAMENT`. Orca's values are those
  for `plate.sliceFor`, else the built-in default's: the Orca print settings the draft's Layers take
  there from `store.catalogEntries.layers`, their values from the store's table, the filament
  values from 3W2's `createFilamentValues` (one attempt, kept by key; a failure in the service's
  words with no row). A per-flow setting shows Standard and High Flow, an emptied field taking the
  flow away; layer height and the line widths read-only; a figure past the bound refused in the row
  (`ADVANCED_AT_MOST`), one not a figure `PROFILES_IS_A_NUMBER`; the temperature note; Reset; "Also
  set by" after the Filament tab's last section. A typed value is kept even where it equals Orca's
  (choice 1). Below 480 px the title's line is drawn in the content (`.cfg-adv-line`), the area's
  `.cfg-kind` hidden for this screen (choice 9). The move to the advanced settings passes the guard,
  the draft kept by the screens while the user moves between the two and dropped when the user
  leaves both (choice 7).
- **Add a profile** (`add_profile`, a task): `PROFILES_ADD_LINE`, Name, What it is for, Start from
  (the filament's profiles, its first chosen) with `PROFILES_STARTS_WITH`; Add profile writes the
  entry with the starting profile's Layers and changes by one save, one id for the press, and opens
  it.

Tests: `profiles-model.test.js`, `profiles-screens.test.js` on Node;
`tests_browser/test_config_profiles.py` (a per-flow change refused past the ceiling, marked,
counted and saved into `filament_overrides`, at 320 and 640 px with no sideways scroll; the back
keeping the form; Add a profile; Remove this profile); the look list `look_configuration_3W3.py`.
The advanced settings' drawing is tested in Chromium alone, since its rows need a real document;
the rows of the Settings step have no Node coverage, as before the lift.

### Import from Bambu Studio or Orca Slicer

**As built** (Fri 2027-01-01), from [its design](../docs/specs/2027-01-01-slicer-import-design.md), which
holds every rule and the test of each guarantee. The section `slicer_import` (`add: true`, screen
`presets`, `leave: IMPORT_LEAVE`) is registered by `stage-3.js` after Add a filament. Its modules are in
`src/config/slicer-import/`, each with its interface in its head:

| Module | What it holds |
|---|---|
| `preset-files.js` | The files: kinds, the zip directory, unpacking by `DecompressionStream`, the limits `MAX_ENTRIES` (1,000 an archive), `MAX_UNPACKED_BYTES` (32 MB in all) and `MAX_PRESET_BYTES` (1 MB), the faults |
| `preset-text.js` | One preset read into a `Map` |
| `preset-names.js` | The names and values of other versions, as today's |
| `outside-names.js` | The names outside the table of settings: records, labels, defaults, and why each is not taken (`outsideReason`) |
| `preset-values.js` | The changes of a profile and of a filament, and what is not taken |
| `import-reading.js` | What each preset is based on, through `POST /api/catalog/entries` with `process_names` and `GET /api/filament-values`; Bambu Studio's own names of parents (`BAMBU_MODELS`); the table read again when a complete preset needs the defaults and the page's table has none |
| `import-plan.js` | The choices and the one save |
| `slicer-import.js` | The screen, `css/slicer-import.css`, and the page line's fields |

Files are read, and the requests made, once for each choice of files; an answer that comes after
another choice, or after the screen closed, is dropped. An error nobody foresaw ends the reading with
`IMPORT_NOT_READ` and goes to `reportError`, which the page's reports write as `page_failed`. A row names
at most `LABELS_SHOWN` (30) settings of one reason, then how many more. The save's spec has the hook `refused(report)`
(`saving.js`), which turns the front server's `422` into a sentence naming the preset and its setting.
An Orca upgrade may rename settings: `tests/slicer-import-outside.test.js` fails when the slice service
classifies a name as not offered or programmatic that `outside-names.js` lacks, and
`slice/tests/test_slicer_import_examples.py` when the contract's examples are no longer the real answers.

Tests: `tests/slicer-import*.test.js`, over the made-up presets of
`contracts/examples/slicer-import/`; `tests_browser/test_config_slicer_import.py`, one real zip file;
`tests_browser/slicer_presets.py` makes the files for it, the look list and the documentation's picture.

### The History

**As built, stage 3** (unit [3W4](../docs/orchestration/before-other-teams/build/3W4.md)), from
[the history](../docs/specs/2026-12-15-editing-a-groups-configuration-design.md#the-history).
`src/config/history/` (`history-section.js`, `history-model.js`, `history-file.js`,
`history-time.js`), sentences in `src/sentences/history-sentences.js` and `LINE_SENTENCE` of
`src/sentences/config-sentences.js`, style in `src/css/history.css`.

- **The section** (`history`, `apart: true`, screen `entries`): Put back from a file at the top (a
  hidden input `#cfg-file-input` opened by `#cfg-file-open`, its question or refusal in
  `.cfg-file-box`); the entries newest first (`li.cfg-entry[data-entry]`), each "who · when" with
  Put back and Download as links (`[data-act=put-back]`, `[data-act=download]`) and its lines as
  sentences; `HISTORY_NONE` with none; the history read's refusal in its own words.
- **Lines.** `LINE_SENTENCE` gains `put_back`, `put_back_file`, `replaced_from_file`, `printer`,
  `printer_connector`, `nozzle` and `more`, and a second argument `offsetMin` for a Put back's time
  (choice 11 lists the printers' sentences; a flow not known is left out; a Put back's line without
  its time reads "…as they were after an earlier save.").
- **Times** (choice 4). An entry's head as the area's conflicts say a time (`savedWhen`),
  PenguinSlicer's entries by their date alone; a Put back's line and a file's question always with
  the day; all at the browser's offset, only Download's file name in Pacific time, as the front
  server names it (`pacificDate`, through `Intl` in `America/Los_Angeles`). An entry whose `at` the
  page cannot read (`momentOf` null; the front server serves such a head, sorted oldest) keeps its
  place: its head is the name alone, Put back's question has no time, its line goes with no `value`
  ("…after an earlier save."), and its file's name takes the epoch's day in Pacific time, as the
  front server's `file_date` does (the stage 3 review's N1).
- **Download**: `deps.saveFile(api.link(<entry>/file), name)`, a plain link naming the Onshape group
  as `?group=`, the name worked out on the page as the front server names it (choice 5; the browser
  test holds the two equal), then `HISTORY_SAVED_FILE` under the entry, and the page line
  `config_history_downloaded` with the entry's id through `deps.pageLine`, once a press (the
  front server writes no line for the file it serves).
- **Put back** is offered on every save's entry but the newest whose document is kept
  (`has_document`, choice 3). At the press the entry's differences (`GET …/history/<entry>`) and its
  file's `default_version` (`GET …/history/<entry>/file`) are read at once (choice 2), then the
  question in place under the entry, with `PUT_BACK_DEFAULT_MOVED` when the version differs from the
  read's. The History saves with its own request, `PUT /api/configuration` through `deps.api` with
  the differences, `based_on`, its own save id per press and `put_back`, since the area's save sends
  only `{differences, based_on, save}` (choice 1). A `409` reads again and asks again under
  `HISTORY_SAVED_AFTER_OPENED` (`HISTORY_SAVED_AFTER_OPENED_UNKNOWN` with no `saved`, choice 10). A
  rule's refusal is a failure of the service with the detail under Details; every other refusal in
  its own words where it was asked (choice 13). After a save: the green message, the page told at
  once (`reloadConfiguration({ownSave: true})`), the area's `configuration.reload()` and the
  history read again.
- **Put back from a file** (`history-file.js`): `readChosenFile` reads at most 300 kB and only a
  file not larger (`too_large`), with `not_json`, `not_configuration`, `unreadable` or
  `configuration`; `fileProblem` holds the file's heading (`group`, `group_name`, `entry`, `at`,
  `by.name`, `differences`) to the form `from_file` takes, refusing another form as not a
  configuration before anything is sent (choice 6); `fileNameOf` holds the chosen file's name to the
  rule for names (control, format and direction characters dropped, trimmed, at most 120, an empty
  one "The file", choice 7); `fromFileOf` sends the file's `at` as the file holds it, a date alone
  included (3J, choice 1). The differences go to `POST /api/configuration/file-preview`, then the
  question (`HISTORY_FILE_HOLDS` with `FILE_PUT_BACK_QUESTION`, or `FILE_REPLACE_QUESTION` for
  another Onshape group's file) with Put back or Replace, then `PUT` with `from_file`. A file the
  front server refuses is shown in the page's own sentence with the file's name
  (`HISTORY_FILE_NOT_CONFIGURATION`, `FILE_VALUE_REFUSED`, choice 14), the preview's
  `400 front.bad_request` included (a file nested past what the front server parses, about 10,000
  deep, the stage 3 review's N4); one the browser cannot read,
  `HISTORY_FILE_UNREADABLE` with its remedy (choice 9). The question's Put back reads "Saving…"
  while it sends, Cancel off.
- **`config_file_chosen`** through `deps.pageLine`, once a press, when it ends: `file` with its size
  and what the reading found, `cancelled` (the input's `cancel`, or a `change` with no file), or
  `no_answer` (the button pressed again, or the History left); a file arriving after its press
  ended is still read and asked about, with no second line (choice 12).

Tests: `history.test.js` (every new line's sentence, who and when, Put back's offer, the file's name
in Pacific time, the entries, "No changes yet.", Download, Put back with its body and new read, the
question with the default moved, the `409`, one save id across a press's retries,
`configuration_save_unknown`, answers after the History was left), `history-file.test.js` (the
hostile files: not JSON, another `kind` or `format`, an array, differences not an object, an entry id
with a path, a group id with a separator, a direction character in `group_name`, an empty `by.name`,
an `at` of another form, an unreadable file, one over 300 kB never read; `from_file` with a cleaned
name and a date alone; both questions and refusals; `config_file_chosen` once a press, never a name);
`tests_browser/test_config_history.py` (a real download named as the History says, a file through
the real chooser put back, a save in a filament's section after Put back based on the Put back, each
of the eight screens at 320 px); the look list `look_configuration_3W4.py`; the joined
`together/tests/test_browser_history.py`.

### The Claude screen

Built. `src/config/claude/claude-section.js` draws it, `claude-model.js` holds what it shows,
`src/sentences/claude-sentences.js` its words, `src/css/claude.css` its style. The provider of
`createClaudeSections` is registered last in `config/wiring.js` by `registerEach` and gives its one section
`claude`, `apart`, only while the store's `claude` is true (`GET /api/me`'s). Its requests name no
configuration (`group: null`).

- **Add to Claude** is a link to `addAddress(address)` of `claude-model.js`, Claude's page for a connector it
  does not list, in a new tab.
- `GET /api/claude` at opening, and every `FOLLOW_MS` (2 s) while a connection code is good. The code goes
  at a connection whose id and `made_at` were not in the list when the code was asked for (a sign-in connected
  again after End keeps its id), or at its `good_until`. `close()`
  ends the asking.
- `POST /api/claude/code` with the browser's time zone. Its `429` is shown at once and not retried
  (`retry.js`, `isQuietRetry`), since the wait is up to an hour.
- `DELETE /api/claude/connections/<id>`, asked first in the row.
- Each Copy selects a field, the address or the sentence for Claude (`CLAUDE_SAY`, out of sight), and uses `document.execCommand('copy')`, which needs no permission inside
  Onshape's page. `tests_browser/test_claude_screen.py` reads what it copied.

`src/with-claude.js` puts "with Claude" beside a name whose object has `via` `claude`; each place that names a
user calls it. Proved by `tests/claude-screen.test.js` and `tests/with-claude.test.js`; pictures by
`tests_browser/look_configuration_claude.py`.

### The plate engine

Built. `wizard/engine/main.js` is a Node program the front server starts. It speaks
[the plate engine's messages](../contracts/plate-engine.md) over its standard input and output and makes the
page's own objects for each call (`opening.js`) on seams of its own (`seams/`): a transport that hands each
request to the front server, a clock, a storage that holds the call's plate. `seams/no-network.js` takes the
network away. Geometry, drawing and the reading of files run on `geometry-pool.js`'s threads, four, of which one
user's calls hold two at most (`THREADS_OF_ONE`). Each tool is
described where it is written, in `tools/*.js`, listed by `tools/index.js`. Its tests are `tests/engine/`, run by
`make -C wizard test`.

## The printers list and which printer a plate is for

### The printers list

`createPrintersList` in `src/printer.js`. `GET /api/printers?configurations=all`, the printers of
every configuration of the user's, is asked as the page
opens and every `PRINTER_POLL_S` after each answer, with `&slice=` while the Send step shows a
sliced plate and at once when that slice changes; `refresh()`, `quickly(until)`, `dropped(id)` and
`stop()`. A change of the configuration in use leaves the list as it is. Every item kept names its
`configuration`. An answer whose items name none, from a front server that knows no
`configurations`, speaks for the configuration the request named alone: the others' items stay as they were
shown, and another configuration in use is asked for at once. The store's `printers` is
`{printers, connectors, additions, removed, answeredAt, slice, before}` (`EMPTY_PRINTERS`).
`keepPrinters` (pure): a printer an answer lacks is kept until two answers in a row lack it; one
listed under `removed`, or dropped after `delivery.printer_was_removed`, goes at once and is not
shown again in the page.

**A front server of before.** A list once heard is kept through one `404 front.no_such_request`;
the second in a row, or a first answer of `404`, reads the front server as one of before
(`before: true`). The list is then `GET /api/printer`'s one printer, or none, read from the
printer's status, with every IP address left out (`withoutAddresses`: `address`,
`followed.from` and `to`, `outage.computer.address_now` and `address_then`), so no IP address
shows outside a printer's own screen.

**The printer's status follows the list** (`createPrinterStatus`). When a printers list was made
for the same store (`printersListOf(store)`), `start()` waits for the list's first answer. Against
a front server of before it asks `GET /api/printer` as phase 5 built it. Against one of now it asks
nothing: `printerStatus` is the plate's target printer of the list (`chosenOf`: the target printer
when listed and supported, else the first supported printer by name, else `no_printer`), so the
print card, the last ending, the outage's cases and the Send step's lines read the chosen printer.
`refresh()` and `quickly()` go to the list. Tests: `tests/printers-list.test.js`.

### Which printer a plate is for

From [Which printer a plate starts on (the wizard)](../docs/specs/2026-12-15-several-printers-design-details.md#which-printer-a-plate-starts-on-the-wizard).
A plate's **target** is a printer (`{printer: <id>, name, model}`) or a printer type
(`{printer_type: {printer, nozzle_flow}}`); its **nozzle chosen** is `{diameter_mm, flow}`.

- **The rule** (`targetFor` in `src/printer-choice.js`), every printer that is not supported
  skipped (`supported`: `model_standing` `seen` or `believed`, and a model the catalog offers a
  nozzle for): the last printer (the store's `lastPrinters`, below) while listed;
  the first connected printer, in the order of `configurations` and then by name; the first printer
  in the same order; the first printer type for
  download the catalog offers, in the order of `configurations` and then the configuration's own; the
  built-in default's H2S with its
  0.6 mm High Flow nozzle (`BUILT_IN_TARGET`) in Only me, the first of `configurations`. It answers the
  target and its configuration.
- **The last printer** is `last_printer` of `GET /api/me`, which the front server writes at each
  accepted send, and the printer of this page's own accepted send. While the front server names
  none, the browser's records `lastPrinter/<group>` of a page of before stand in, in the order of
  `configurations`.
- **The nozzle chosen by default** (`defaultNozzle`): a printer's fitted nozzle when the catalog
  holds it (a missing flow read as standard), else the first of its nozzles the catalog holds, else
  the catalog's first for its printer type; a printer type's own; 0.6 mm High Flow for the built-in
  default.
- **A preselected nozzle follows the printer** (`plate.nozzlePreselected`, the stored plate's
  `nozzle_preselected`). The spec sets the nozzle chosen by default whenever the target is set
  and keeps the user's choice on the Nozzle menu until the target changes; it is silent on a
  report that arrives after the plate is set up, so the rule is: a nozzle chosen by default and
  not picked by the user since is a preselection, and at every settle `settleTarget` makes it
  the target's `defaultNozzle` as the printers list stands then. So a plate set up before its
  printer reported a nozzle (the catalog's first, 0.2 mm, for an H2S with no list) takes the
  nozzle the printer then reports, and a preselected plate follows a swap. `chooseNozzle` and
  Slice for … instead (`sliceInstead`) write `nozzlePreselected: false`, the user's pick, which
  no report changes; `chooseTarget` for a printer writes `true`; a change of printer on the Send
  step keeps the nozzle chosen and writes `false` (Go back, and the Layout step's Go back after
  Lay out for, put the flag back as it was, kept in `previous` and `laidOutFor.from`). A stored
  plate without `nozzle_preselected` (written before it was kept) reads `false`, so its nozzle is
  kept as it was. A preselection that moves after a slice changes `sliceFor`, so the
  configuration is worked out again for the new printer type and nozzle and the sliced plate no
  longer stands ([A sliced plate is the plate as it stands](#a-sliced-plate-is-the-plate-as-it-stands)),
  as for any change of the nozzle chosen. Tests: `tests/plate-target.test.js` (the failing order, the user's
  pick first, a swap, another printer's report, a fitted nozzle the printer type lacks, reload
  with and without the mark), `tests/settings-choice.test.js`, `tests/sending-several.test.js`,
  `tests/storage-printers.test.js`, `tests/stage-boundary-3.test.js`.
- **Kept in step** (`createPlateTarget` in `src/plate-target.js`): the store's `plate.target`,
  `plate.nozzle`, `plate.sliceFor` (the printer type and nozzle sliced for, `sliceForOf`) and
  `plate.targetGone` follow the stored plate's `target` and `nozzle` and the rule. A plate with no
  target takes the rule's only once the printers list is known; before
  that it shows the rule's target over no printers, written nowhere, and set aside once the list
  is known, so a printer type shown early never stays a plate's own. A target that no longer
  holds falls back at each store change of the printers list, the configuration or the table.
- **When a target holds** (`targetHolds`): a printer while listed and supported; a printer type
  while the catalog offers it and either it is a printer type for download of the configuration in
  use or the user has no supported printer. So a type chosen under Printer type moves to the first printer once one is
  paired, saying nothing. A stored nozzle chosen the new target lacks is replaced by its nozzle
  chosen by default (`settleTarget`).
- **A target that went** (`targetGone`, `{name, by}`): for a printer that went and a printer type
  no longer offered. The remover comes from `removed[].by`, "You" when `by.you` is true. Before a
  slice, under the Layout view in grey: "<remover> removed <name>. The parts are now laid out for
  <next>." or "<name> is no longer among your printers. The parts are now laid out
  for <next>." A removed printer type for download with no remover known reads the second; no
  sentence of the spec fits a printer type there.
- A step that changes the target writes `{target, nozzle, targetGone: null}` into the store's
  plate and, in the same change, the target's configuration as the store's `group`; `createPlateTarget`
  stores them.

Tests: `tests/plate-target.test.js`, `tests/plate-target-reads.test.js`.

## The Parts step

The wizard opens here: the list of parts to print, each with a quantity. Its look is
`#parts-onshape`, `#parts-upload`, `#parts-messages`, `#parts-list` and `#parts-total` in the
mockup, under "Parts" in `css/panel.css`.

| Screen or state | What the user sees and does | Mockup |
|---|---|---|
| Outside Onshape (phase 2) | An upload area for STL files, dropped or chosen, binary STL only ("Drop STL files here, or click to choose"). Beside it the switch "Read STL files in: inches / millimetres", which says how the next files are read; it starts at the configuration's `upload_units` (millimetres in the built-in default), and the user's choice is kept in the browser's storage (record `uploadUnits`, written only when the user turns the switch, so a stored choice outlives a change of the default; a stored part keeps its own `units`). A row has no switch of its own: a part read in the wrong units is removed and added again | [decision 51](../docs/mockups/print-wizard/DECISIONS.md#units-version-6), departed from |
| Inside Onshape (phase 4) | A prompt above the list, "Click a part in Onshape." (`CLICK_A_PART`, the Onshape integration's), in `#parts-onshape` `#select-status`, that never changes; `#parts-upload` hidden. A click on a part adds it with quantity 1; a click on one already listed raises its quantity by one and flashes its row (`.part-item.flash`). In an Assembly a click on an instance, in Onshape's list or graphics area, adds its part. No button adds every part. The moment a pick is heard, a row "Arriving from Onshape…" (`ARRIVING`) with no name, no picture and no remove button (`parts.pickHeard`), in memory only, counted as arriving, tracked so that `parts.idle()` and the Preview step wait for it; on the part, `parts.pickEnded(n, partSet)` drops it and adds the part set as any; on a refusal, `parts.pickEnded(n)` and the report's sentences as a notification (key `pick:<n>`). Opened without a usable document: `NO_DOCUMENT`'s two sentences in place of the prompt, and no selection asked for | [decision 14](../docs/mockups/print-wizard/DECISIONS.md#parts-step-step-1), [decision 21](../docs/mockups/print-wizard/DECISIONS.md#parts-step-step-1) |
| **Remove all parts** | A button on this step, under the line that counts the plate, shown while the plate holds parts, that empties the plate: the parts, the layout and the slice go, with a new `plate_id`; the filament, the profile and the changes stay. It asks first, in a confirmation in the same words: "Remove all parts?", with Cancel (first and focused) and Remove all (`REMOVE_ALL_PARTS`, `REMOVE_ALL_QUESTION`, `REMOVE_ALL`, `CANCEL`). No "plate" in the button or the confirmation (phase 2 review, item 1). A plate that is printing goes on printing and is then shown as a print, in the printer-status icon and the printer details, and no longer as this tab's plate. No count of plates is kept or shown | None: designed in the guide |
| A row | The part's picture, name, size in its own units, quantity and a remove button; no refresh button (a part changed in Onshape is removed and added again). The quantity cannot be typed or clicked past 150 | [decision 18](../docs/mockups/print-wizard/DECISIONS.md#parts-step-step-1) |
| A part arriving | Its row with a thin progress bar and "Arriving from Onshape…" or "Uploading…", its picture faded and its quantity not yet changeable. The bar promises no duration: it moves to and fro | [decision 15](../docs/mockups/print-wizard/DECISIONS.md#parts-step-step-1) |
| A part still arriving when the user moves on | Never holds Next, even when it is the plate's only part. It joins the plate on the Layout step, at once if the user is there and otherwise the next time that step is shown; the Preview step waits for it before it reads the plate, its slicing card saying "Waiting for your parts to arrive", and it joins the plate there at once (phase 2 review, item 22). A notification on the Settings or Send step says "Gusset Plate arrived after you left the Parts step. It joins the plate when you go back to the Layout step." | [decision 5](../docs/mockups/print-wizard/DECISIONS.md#whole-panel), [decision 23](../docs/mockups/print-wizard/DECISIONS.md#parts-step-step-1), departed from |
| A part whose upload gets no answer | Its row stays, since the part is already in the browser's storage; "Taking longer than usual; still trying…", in amber, after 4 seconds; after 300 seconds the row keeps the part and shares the panel line's Try again | [decision 17](../docs/mockups/print-wizard/DECISIONS.md#parts-step-step-1), departed from |
| Under the list | One line counting what the plate holds, and how many parts are still arriving: "No parts yet.", "2 parts, 5 instances on one plate.", "1 part, 1 instance on one plate; 1 more arriving." | |
| What holds the user | At the top of the step, under its title, in `.step-holds`: the red messages of [The limits on a plate](#the-limits-on-a-plate) for too many instances and for a twenty-sixth part, in one style (`message` of kind `error`), the instance message first | None: the mockup put the instance message under the list; departed from on the owner's order ([departures on the owner's order](#departures-on-the-owners-order)) |
| One column | The step (`section.step[data-step=parts]`) at most 480 px wide, held at the left, at every width; the list of parts one column (`css/wizard.css`) | [decision 6](../docs/mockups/print-wizard/DECISIONS.md#whole-panel), departed from on the owner's order |

### Adding a part

Every way a part arrives is a [part set](../contracts/part-set.md): from an upload, the
page makes one, `source` `"file"`, one part for each file, `name` the file's name less a final
`.stl` in any case (cut to 200 characters, `part` when nothing is left), `quantity` 1, `units`
the switch's setting at that moment, `stl_bytes` the file's bytes unchanged; from phase 4 the
Onshape integration hands one over. For each part of a part set, in order:

1. **The size,** checked first, before the bytes are hashed or anything is sent: a part over
   `MAX_PART_BYTES` is not added (notification below). For a file this is the file's own size
   (`File.size`), before its bytes are read; each file is then read in its turn, on its own, so
   that a file the browser cannot read (moved, deleted or locked after it was chosen: its
   `arrayBuffer()` rejects, in Chromium with `NotReadableError`) is refused alone with the
   notification `wizard.file_unreadable` of `wizard/src/sentences.js`, "gone.stl could not be
   read, so it was not added." and "Check that the file is still there, then add it again."
   ("Your other parts are fine." before it while the list holds parts), the browser's reason in
   its `detail`, no report sent, and the other files of the drop go on.
2. **One part, one row.** The page hashes the bytes (SHA-256, by the browser's own digest,
   off the main thread). A part whose hash and units are those of a part already on the
   plate, arrived or still arriving, raises that part's quantity by the part set's `quantity`
   (to at most 150) and adds no row; the same bytes under the other units are another part.
3. **The number of parts:** a part that would be the plate's twenty-sixth is not added.
4. **Kept first:** the part is written to the stored plate (bytes, name, units, hash, its
   `quantity`, its `record` null until the upload answers) and its row appears, arriving.
5. **Read for drawing** in the worker ([The geometry, in a worker](#the-geometry-in-a-worker)),
   at the same time as the upload; its picture is on its row as soon as the worker has read it.
6. **Uploaded,** as below. When both the upload and the reading are done, the row is complete
   and the part's record is kept in the stored plate; on a refusal by either, the part, its
   bytes and its row are removed and the notification shows. When both refuse, the slice
   service's notification is the one shown.
7. **Laid down:** its instances are laid their best way by auto-orient and join the plate on
   the Layout step ([Parts arrive lying their best way](#parts-arrive-lying-their-best-way)).

The parts of a part set are taken in order, one after another, so that a file dropped twice
in one drop is one row. A part removed, or a plate emptied by Remove all parts, while its upload is
retried has its upload stopped (`api.request`'s `signal`), so no upload goes on for a part the
plate no longer holds. A page opening again takes up its stored plate's parts: a part with its
record has arrived and is read for drawing; one without is uploaded again, its bytes being
kept; one whose bytes are gone is dropped from the plate.

### Uploading a part

`POST /api/parts?units=<mm|in>`, the body the part set's `stl_bytes` exactly, with
`Content-Type: application/octet-stream`, the wizard's mark and the current group. The page
never changes a byte: for an inch part it multiplies coordinates by 25.4 in memory only, for
its own drawing and measuring.

| Answer | The page |
|---|---|
| `201` with the part's record: `sha256`, `units`, `measurements` (`triangles`, `size_mm`, `volume_mm3`), `warnings` | Compares `sha256` and `units` with its own and uploads once more if they differ (a second difference is a `page_failed` report, and the part is not added, with the notification of `wizard.bad_answer`). Keeps the record beside the part; the row's size is the record's `size_mm` in the part's own units (`formatSize`). Shows each warning's `message` on the row in amber, as a message whose first line is the sentence's first sentence and whose second is the rest, the words unchanged, without holding Next; a sentence ends at a full stop, question or exclamation mark followed by a space and a capital letter, so that "e.g. on" or "i.e. 0.2 in" does not end one (`firstSentence` in `wizard/src/panel/parts-step.js`). A record the page cannot use (not an object; `sha256` not 64 lowercase hexadecimal characters; `units` neither `in` nor `mm`; `size_mm` not three numbers; `warnings` not a list of objects each with a `message`) is `wizard.bad_answer`, and the part is not added |
| `413` `slice.part_too_detailed` | The notification of [A part that cannot be used](#a-part-that-cannot-be-used), with the slice service's sentences |
| `422` `slice.part_unreadable`, `slice.part_not_binary`, `slice.part_too_small`, `slice.part_no_volume`, `slice.part_too_large` | The notification of [A part that cannot be used](#a-part-that-cannot-be-used); the part is not added |
| `400` `slice.bad_units` or `front.bad_request` | A fault of the page: shown as a notification, reported as `page_failed` with the part's hash; the part is not added |
| Any other error report that is not a quiet retry (`front.group_not_allowed`, …) | Shown as a notification as it is; the part is not added |
| `429` `front.too_many_requests`, `503` `front.slice_unreachable`, no answer | A quiet retry; the row stays |

A repeat with the same bytes and units answers the same record, so a retry after a lost
answer needs nothing more.

### A part that cannot be used

A part that cannot be used is a notification that names it, and it is not added: the list
never holds a broken row. The notification's sentences are those of the component that
refused the part. Since an upload carries no name, those sentences cannot name the part, so
the wizard puts the part's name before the first ("Shooter Hood Rib: This part …"); its
second line starts with "Your other parts are fine." only while the list holds other parts,
then the refusal's `remedy`. A second failure of the same part (its hash and units) replaces
its notification. Next stays as it was, and there is no Try again
([decision 16](../docs/mockups/print-wizard/DECISIONS.md#parts-step-step-1),
[decision 19](../docs/mockups/print-wizard/DECISIONS.md#parts-step-step-1)).

| What happened | Code | The notification says |
|---|---|---|
| Onshape cannot export the part (phase 4) | The Onshape integration's, named in phase 4 | The Onshape integration's sentences, of this kind: "Onshape could not export Shooter Hood Rib, so it was not added.", and what to check in Onshape: that it is one closed solid, not a surface and not several bodies, and that the Part Studio rebuilds with no red features |
| The file cannot be read as a part: empty, cut off or padded, or not an STL at all | `slice.part_unreadable` | The slice service's: that the file could not be read as a part, naming it, and to export it again |
| A text STL | `slice.part_not_binary` | The slice service's: that a binary STL is needed; to export it again as a binary STL |
| Too small or flat, nothing to print, too large for the printer | `slice.part_too_small`, `slice.part_no_volume`, `slice.part_too_large` | The slice service's. For an uploaded file read in inches and refused as too large, followed by the wizard's own reminder of how the file was read ("STL files are being read in inches.", `READ_IN_REMINDER`), since a file in millimetres read as inches is the likeliest cause; none for a file read in millimetres, since a file in inches read so is too small, never too large |
| Over the size limit | The page's own check; `slice.part_too_detailed` should the slice service refuse all the same | See [The limits on a plate](#the-limits-on-a-plate) |
| The browser cannot read the chosen file at all | `wizard.file_unreadable`, the page's own: nothing was sent | The wizard's: that the file, named as the user chose it, could not be read, so it was not added; to check that the file is still there and add it again ([Adding a part](#adding-a-part), step 1) |

The part's record carries no `where`, so a warning's sentence from an upload does not name
the part; the row it stands on does. The warnings expected are `slice.part_not_watertight`,
`slice.part_inside_out` and `slice.part_maybe_inches` (every side under 5 mm).

**A part the slice service accepts and the page cannot draw** is a defect in the wizard. The
part is not added; the wizard's own notification, `wizard.part_not_drawable` of
`wizard/src/geometry/errors.js`, says "PenguinSlicer could not read this part's shape and did
not add it." and "Export the part again as a binary STL and add it again."; the page sends a
`POST /api/reports/failure` with `what` `part_not_drawable`, the part's hash and the worker's
reason in `detail`. A worker that has failed as a whole answers `wizard.layout_failed`, shown
the same way with its own sentences and reported once as `layout_failed` by the worker's
client, not as `part_not_drawable`. A malformed file must end in a notification, never in
a frozen panel: the worker's reader is bounded by `MAX_PART_BYTES` and checks the triangle
count against the file's length before reading.

### The limits on a plate

All three are the slice service's limits. The page checks each itself before sending, so
these sentences are the wizard's, each an error report of its own made in
`wizard/src/sentences.js`; should the slice service refuse all the same, its own sentence is
shown.

| Limit | What the user sees | The wizard's code | The slice service's code |
|---|---|---|---|
| A part is at most 7.5 MB (`MAX_PART_BYTES`, 7,864,320 bytes) and 157,284 triangles (`MAX_PART_TRIANGLES`, checked by the worker's reader) | A notification, nothing sent: "bracket.stl is 9.1 MB. PenguinSlicer takes parts up to 7.5 MB, so it was not added. Export it again from your CAD program at a coarser resolution.", the file named as the user chose it, its size and the limit both by the rule for sizes ([Sizes](#sizes), `fileSize` in `wizard/src/units.js`), so that 7,864,321 bytes reads 7.6 MB and never the limit itself, and no triangle count; "Your other parts are fine." before the remedy while the list holds parts. For a part picked in Onshape, the notification names the part and says it is too detailed to slice here | `wizard.part_over_size` | `slice.part_too_detailed` |
| At most 25 different parts on a plate (`MAX_PARTS`, in `wizard/src/geometry/constants.js`) | The twenty-sixth is not added: a red message at the top of the step, "Up to 25 different parts can be printed together, so Gusset Plate was not added. Remove a part to make room, or print it later.", with a × (`message`'s `onClose`, labelled "Close this message"). One message for each refused part, keyed by its hash and units, a second refusal of the same part replacing its first; all go when closed, when a part is removed (there is room again), at Remove all parts and when the user leaves the step (`parts.refusals`, `parts.dismissRefusal`). Raising a listed part's quantity still works | `wizard.too_many_parts` | `slice.too_many_parts` |
| At most 150 instances on a plate (`MAX_INSTANCES`) | One part's quantity cannot be typed or clicked past 150: the figure is held at 150 as it is typed, and a figure under 1 or not a number becomes 1. When the parts together pass it, the parts still arriving counted, a red message at the top of the step, "163 instances are too many to print together. Up to 150 can be printed together. Lower some quantities and print the rest later.", with no ×, and Next off; a held tab click says "Parts first: up to 150 instances can be printed together." (`INSTANCES_HELD`) | `wizard.too_many_instances` | `slice.too_many_instances` |

The two sentences say what can be printed together, not "a plate" or "a new plate" (phase 2
review, item 2).

Open: whether the Onshape integration exports an over-size part again more coarsely by
itself is for phase 4's design ([The limits on a plate](README.md#the-limits-on-a-plate)).

Tests: the largest binary STL, 157,284 triangles (7,864,284 bytes), is uploaded, a file of
exactly 7,864,320 bytes passes the size check, and one of 7,864,321 is refused unread with the
sentence and no request; the worker's reader refuses a header of 157,285 triangles; the twenty-sixth part is refused and the quantity of a listed one
rises; a quantity stops at 150; parts totalling 151 show the red message and Next off; the
same file added twice is one row with quantity 2, and the same file under the other units is
two rows; each failure row of the table, from the fake front server's error report, shows
its sentences and adds no row; "Your other parts are fine." shows only with other parts
listed; a second failure of one part replaces its notification; an upload refused as too
large is followed by the reminder of the units the file was read in, even when the switch was
turned during its upload; a file over the size limit is refused by its size before it is read;
a file the browser cannot read is refused alone with its notification and the other files of
the drop are added; a part still arriving that takes the plate past 150 instances shows the
red message while it arrives; a record with the right hash and the other units is uploaded
once more and, a second time, is a `page_failed` report and `wizard.bad_answer`; a part still
being written to the browser's storage when Remove all parts is confirmed is never uploaded; a stored
part whose record the page cannot use is uploaded again when the page opens; a warning stays on its row
and Next stays on; a part the worker cannot read, accepted by the fake front server, is not
added and sends one `part_not_drawable` report; a part arriving after the user left joins
the Layout step and shows the notification; Remove all parts with parts asks first in the same
words, Cancel changing nothing, and, confirmed, keeps the filament, profile and changes and
makes a new `plate_id`; the refusal of a twenty-sixth part goes when closed, when a part is
removed, at Remove all parts and when the user leaves the step; both red messages sit at the
top of the step in one look; the list is one column at most 480 px wide at every width; the
upload's body is byte for byte the file.

**As built.** The step's behaviour is `createParts` in `wizard/src/parts.js` (`addFiles`,
`addPartSet`, `setQuantity`, `remove`, `newPlate`, `units` and `setUnits`, `instanceProblem`,
`refusals` and `dismissRefusal`, `resume`, `rows` and `subscribe`), which tells the store the plate's figures: `plate.parts` and
`plate.instances` count the parts that have arrived, `plate.arriving` and
`plate.arrivingInstances` those still arriving, so that the plate summary counts what is on the
plate and Next is held by "add a part." only when the list is empty. The step's drawing is
`createPartsStep` in `wizard/src/panel/parts-step.js`, into a `.step-holds` box under the step's
title (the red messages, drawn again only when what they say changes, so a × keeps its focus),
the mockup's `#parts-upload` (with `#dropzone`, `#f-upload`, `#upload-units`), `#parts-messages`,
`#parts-list` and `#parts-total`, and a `.remove-all` button after them; the switch is two radio buttons in the mockup's line
under the upload area, and a row is updated in place, so that a quantity being typed keeps its
focus. The page's entry point takes up the stored parts (`parts.resume`) once the opening has
read who the user is, before it marks the page opened. The running wizard exports both
(`wizard.parts`, `wizard.partsStep`). The stored plate's part entries carry `quantity` beside
the fields of [What the browser keeps](#what-the-browser-keeps).

Every test above is built, a late part joining the Layout step in `tests/layout.test.js`
([The Layout step](#the-layout-step)): `tests/parts.test.js` without a browser window, on the fake clock,
the fake front server (which answers an upload with the record of the bytes sent, `sha256` and
`units` included), the fakes of the storage and the real worker's code in the test's thread,
each refusal and each way a record can be unusable on purpose, its files handed over as the
browser hands them (a name, a size and a read that can fail); `tests/parts-step.test.js` for
how a warning is split into its two lines; `tests/units.test.js` for the
sizes; and `tests_browser/test_parts_step.py` in Chromium for the upload area by a chosen
file, a drop and the keyboard, the mockup's `drag` look while a file is over it (on
`dragenter` and `dragover`, gone on `dragleave` and `drop`), a file Chromium cannot read (its read made to fail as
Chromium's does) beside one it can, an over-size file never read, the switch kept through a refresh, a row with its picture, the
quantity held at 150 as it is typed, the red messages at the top in one look and Next, a red message left in its element while a
refusal comes and goes (watched by a `MutationObserver`), each kind
of notification, a warning on its row, the amber line of a part the browser could not save (its
write refused on purpose), a row slow at 4 s and not at 3.9 s, a part the page cannot draw with
its one report, Remove all parts' confirmation and its Cancel, a hostile file name, and no
sideways scroll at the seven widths with the list one column at most 480 px wide. `make -C wizard look-parts-step` writes pictures of the mockup's
Parts step beside the built one at 320, 480, 520 and 680 px in each state the mockup shows,
and of the screens it never drew, into `docs/orchestration/phase-2/look/wizard-4/`.

## The Settings step

Filament, Printer, Nozzle and Profile, four quick changes and one button; the common case stays
short. Its look is `#p-filament`, `#p-profile`, `#p-profile-clears`, `#p-overrides`, `#adv-entry`
and `#adv-effect` in the mockup, under "Settings" in `css/panel.css`; the Printer and Nozzle
fields, the menus of rows and the lines under them are the later mockup's
([Filament, Printer and Nozzle](#filament-printer-and-nozzle)).

| Screen or state | What the user sees | Mockup |
|---|---|---|
| Filament and Profile | The Filament menu offers the configuration's filaments by name, sorted after case folding, with no colour (format 2 has none). The Profile menu offers the chosen filament's own profiles under the group's names; a profile's purpose is its option's tooltip. Picking another filament picks its first profile. From stage 2, Printer and Nozzle stand between them ([Filament, Printer and Nozzle](#filament-printer-and-nozzle)) | [decision 9](../docs/mockups/print-wizard/DECISIONS.md#settings-step-step-2), [decision 10](../docs/mockups/print-wizard/DECISIONS.md#settings-step-step-2) |
| One column | Filament, Profile and the four quick changes one below the other at every width; the step (`section.step[data-step=settings]`) at most 480 px wide, held at the left (`css/wizard.css`). Every menu draws its own chevron (below) | [decision 12](../docs/mockups/print-wizard/DECISIONS.md#settings-step-step-2), departed from on the owner's order ([departures on the owner's order](#departures-on-the-owners-order)) |
| The quick changes | Four menus, Infill, Walls, Supports, Bed adhesion, one to a row at every width. They and advanced settings edit one shared set of changes. Each is a setting of the table: Infill `sparse_infill_density`, Walls `wall_loops`, Supports `enable_support` (with `support_type` `tree(auto)` when on), Bed adhesion `brim_type` or a raft ([Bed adhesion](#bed-adhesion)) ([Settings in phase 2](../contracts/plate-configuration.md#settings-in-phase-2)) | [decision 12](../docs/mockups/print-wizard/DECISIONS.md#settings-step-step-2) |
| The caution | From the first change until the changes are cleared, under the Profile menu: "⚠ Changing the filament or the profile clears your 2 changes." Nothing after they are cleared | [decision 11](../docs/mockups/print-wizard/DECISIONS.md#settings-step-step-2) |
| Changing the filament or the profile | Clears every change, since a change is a departure from one profile | [decision 11](../docs/mockups/print-wizard/DECISIONS.md#settings-step-step-2) |
| No change | The Advanced settings button stands alone under the quick changes | [decision 12](../docs/mockups/print-wizard/DECISIONS.md#settings-step-step-2) |
| Once a setting is changed | The **changes box** takes its place: a yellow box headed "2 settings changed from Structural", one line for each change, and the Advanced settings button. Each line is a link that opens advanced settings at that setting, its section and setting group open, the setting scrolled into sight and flashed. No Reset all in the box | [decision 12](../docs/mockups/print-wizard/DECISIONS.md#settings-step-step-2) |

The quick changes' menus offer these values (`QUICK` in `wizard/src/settings.js`): Infill's and
Walls' are the owner's of Wed 2026-12-02 (phase 2 review, item 6), departing from the mockup's
`QUICK` (Infill 15, 25, 40, 60, 100; Walls 2, 3, 4, 6); Supports' are the mockup's; Bed adhesion
stands where the mockup has Brim, by the owner's request of Wed 2026-12-23.
Each is written into the changes as Orca writes it:

| Menu | Entries, in order | What each writes |
|---|---|---|
| Infill | "10 %", "15 %", "20 %", "30 %", "40 %", "50 %", "90 %", "100 %" | `sparse_infill_density` `"10%"`, `"15%"`, `"20%"`, `"30%"`, `"40%"`, `"50%"`, `"90%"`, `"100%"` |
| Walls | "2", "3", "4", "5", "6" | `wall_loops` `"2"`, `"3"`, `"4"`, `"5"`, `"6"` |
| Supports | "Off", "On (tree, auto)" | Off: `enable_support` `"0"`, and nothing for `support_type`. On: `enable_support` `"1"` and `support_type` `"tree(auto)"`, whatever the profile's `support_type` |
| Bed adhesion | "Auto", "Brim", "Raft", "Off" | `brim_type` `"auto_brim"`, `"outer_only"`, or `"no_brim"`; Raft: `raft_layers` `"3"` with what a raft needs ([Bed adhesion](#bed-adhesion)) |

<a id="bed-adhesion"></a>**Bed adhesion** (`wizard/src/bed-adhesion.js`, `setAdhesion` in
`settings.js`). The menu shows Raft when `raft_layers` is above 0, else `brim_type`: with a raft
Orca draws no brim whatever `brim_type` is, so what the menu shows is what is printed. Both the
profile's value and the plate's are read so (`adhesionOf`), and a `brim_type` the menu does not
list is its top entry, as on every quick change. Its tooltip names Raft layers while it shows
Raft, else Brim type; in advanced settings both say "Also on the Settings step as Bed adhesion."

Choosing **Raft** writes:

| Setting | Value | Why |
|---|---|---|
| `raft_layers` | `"3"` | One layer on the plate and two under the part. When the profile carries a raft, the profile's own count, with no change |
| `raft_contact_distance` | The value of `support_top_z_distance` | The gap this profile leaves under a part anywhere else. Not written when the user or the profile has set the gap |
| `tree_support_tip_diameter` | The value of `support_line_width`, only when the tip is narrower | Orca refuses a raft otherwise (the 0.8 mm nozzles). Not written when the user or the profile has set the tip |

It also takes a change of `brim_type` back. **What Raft set follows** (`followRaft`): the stored
plate's `settings.raft_sets` names those of the gap and the tip whose value Raft gives, whether or
not the value now differs from the profile's. At every change of a setting, and whenever the
configuration or the table is read or worked out for another nozzle, a stored plate opened
included, their values are worked out again from the settings as they then stand, and written among
the changes before the step's listeners are told, so the changes box, the Layout step's check and
the plate configuration read the same values. A value the profile sets itself is the profile's. A
value the user sets to another, or resets, leaves `raft_sets` and is the user's from then on.

Choosing any other entry takes back the changes `raft_sets` names, and no other; it removes the
change of `raft_layers`, or writes `"0"` when the profile carries a raft; and it writes
`brim_type`. Resetting `raft_layers` in advanced settings takes back what Raft set too. A raft set
in advanced settings alone, or carried by the profile (one made by Save as profile included), has
the values it was given: nothing is worked out for it.

One line of the changes box says Bed adhesion in the menu's words: that of `raft_layers`
("Support › Bed adhesion: Raft (profile Auto)"), or that of `brim_type` when no raft is on. A
raft of another number of layers, a `brim_type` changed under a raft, and a profile's raft taken
away beside a change of `brim_type` are each said in advanced settings' words, since the menu's
would hide them.

`raftLift` works out the raft lift, how far a raft lifts an instance
([A raft](../contracts/plate-configuration.md#a-raft)); the Layout step takes it off the printable
height, for the plate's printer and for a printer the Send step tries (`raftLiftFor` in
`layout.js`). Tests: `tests/settings.test.js`, `tests/layout.test.js`, and the raft plates of the
shared set in `tests/geometry/placement.test.js`.

A menu shows the value the plate will be sliced with: the user's change when there is one,
else the profile's value, with no "Default (…)" entry (the mockup's menus start with one; the
guide's menu is the list itself). Supports shows On when `enable_support` is `"1"`, whatever
`support_type` is. Every profile of the built-in default overrides `enable_support` to `"1"`
([The built-in default](../contracts/configuration.md#the-built-in-default)), so with it
Supports starts at On, Off is a change, and the Layout step's spacing starts at
`SPACING_SUPPORTS_MM` (12 mm). Choosing the profile's own value removes the change, since a change put
back to the profile's value is no change; Supports Off writes `enable_support` and leaves any
change of `support_type` as it stands. Values are compared as numbers where the setting is a
number (`"40.0%"` is the list's `"40%"`; a percentage is never a plain number). A value off a
menu's list, the profile's or one set in advanced settings, is the open item
[A quick change whose value is not on its menu](README.md#a-quick-change-whose-value-is-not-on-its-menu),
built as its recommendation until the owner answers: the value as one more entry at the top of
the menu, written as advanced settings writes it (`formatValue`: "35 %", "Mouse ear"), and chosen;
the profile's entry stays while it is the profile's value; when both the profile's value and
the user's change are off the list, the profile's entry comes first. Counted at the pinned Orca
2.4.2: none of the catalog's 16 process profiles has a value off any of the four lists.

**The changes box and the change details** take one line for each change, in the order the
changes were made, from the store's `plate.changes` (`{name, section, label, value, profile}`),
which `wizard/src/settings.js` keeps: a setting with a quick change named in the quick change's
words and its listed values in the menu's words ("Others › Bed adhesion: Off (profile Auto)"), any other
in Orca's label and advanced settings' words ("Quality › Layer height: 0.2 mm (profile 0.24 mm)").
The box's heading is "1 setting changed from Structural" or "2 settings changed from
Structural"; the caution says "your change." for one and "your 2 changes." for more, as the
mockup does. A quick change's menu has the tooltip "Sparse infill density in advanced settings"; a
line of the box, "Open advanced settings at Sparse infill density"; a profile's option, "For
strong brackets and plates" (the mockup's "For " before the purpose). The button that opens
advanced settings, alone or in the changes box, reads "Advanced settings" (`ADVANCED_SETTINGS`).

**Every menu's chevron** (phase 2 review, item 5). Every `select` of the panel has
`appearance: none` and draws its own chevron as a background image, a 12 by 8 px stroke in the
muted grey, `right 12px center`, with `padding-right` 34 px so that its text never reaches it; the
smaller menus of advanced settings (`.adv-row .ctl select`) draw it 10 by 7 px at `right 8px
center` with `padding-right` 24 px (`css/wizard.css`). The browser's own chevron, which the mockup
keeps, sits closer to the edge. Under `@media (forced-colors: active)` (a high-contrast mode)
every menu goes back to `appearance: auto` with no background image, so the browser draws its
own chevron in the system's colours, where the grey stroke could vanish
(`test_in_forced_colours_every_menu_shows_the_browsers_own_chevron`).

**No filament colour.** The configuration's format 2 holds no colour, so the Filament menu
draws no square: `.filament-swatch` inside `.filament-pick` (`css/wizard.css`) is drawn only from
a filament's colour of the form `#rgb` or `#rrggbb`, and the worked-out configuration carries
none, so it stays hidden (`test_the_filament_menu_lists_the_filaments_by_name_with_no_colour_and_the_profiles_their_purposes`).

**As built.** The step's behaviour is `createSettings` in `wizard/src/settings.js` (`filaments`,
`profiles`, `chooseFilament`, `chooseProfile`, `quick`, `setQuick`, `set`, `reset`, `resetAll`,
`changes`, `changedIn`, `sections`, `caution`, `boxTitle`, `openAdvanced`, `closeAdvanced`,
`subscribe`, `resume`), with the pure `QUICK`, `formatValue`, `readInput`, `sameValue`,
`quickMenu`, `profileValues` and `sectionsOf`. `setQuick` takes only a value its menu offers
(`quickMenu`'s entries) and ignores any other. It holds the changes in memory in the order made
and writes them at once into the stored plate's `settings.changes`, with the filament and the
profile when they change, each by name and by the configuration's id (`plate.filamentId` and
`plate.profileId` in the store, `config_filament_id` and `config_profile_id` in the stored
plate); a change of filament or profile from any cause (a menu, or the configuration read again
without the plate's own) clears them. A move is judged by the ids where both sides have them,
and by name otherwise, so a rename by the group keeps the changes and ids arriving for a
plate stored before them are no move. It hears the store and publishes
the change details' lines after the store's listeners are told, and only when they differ, so no
listener is handed an older state after a newer one. The step's drawing is `createSettingsStep` in
`wizard/src/panel/settings-step.js`, into the mockup's markup of the step, which `index.html`
holds before the Parts step's as the mockup does. The page's entry point takes up the stored
changes (`settings.resume`) once the opening has read who the user is, before the parts; the
running wizard exports both (`wizard.settings`, `wizard.settingsStep`).

**The settings of one part.** A part of the stored plate may have `changes` and `raft_sets` of its own, in the
plate's form, which take the place of the plate's values for that part. Only a setting the table marks
`for_one_part` can be one. `partChanges(part)` lists them, `setPartQuick` and `setPartChange` change them,
`resetPart(part, names)` takes them back (all with `null`), and `withPartChanges()` gives, for each part with
any, the plate's changes with the part's on top, which the check of a printer's limits is asked about. A part's value equal to the plate's is kept, so that the plate's may change under it. They go whenever
the plate's own changes go, follow a raft's gap and tip as the plate's do, and leave in the plate
configuration as the part's `overrides`
([The settings of one part](../contracts/plate-configuration.md#the-settings-of-one-part)). No screen sets them:
only Claude does, and the screens are
[future work](../docs/plans/penguin-slicer-plan.md#part-settings-in-the-wizard). Tests: `tests/part-settings.test.js`.

### The Printer menu

`src/printer-rows.js`, the rows of the Printer menu on the Settings and Send steps.

- **The entries** (`choiceEntries`): the supported printers of every configuration by name, then the
  printer types for download the catalog offers, each with its `configuration`. `entryKey` is
  `p:<printer id>` or `d:<configuration>|<printer>|<nozzle_flow>`, so that one printer type under two
  headings is two rows; the row chosen is found by the plate's target and `group` together (`entryOf`).
- **The rows** (`printerMenuRows`, `rowOf`): a printer's name over its state and the nozzle it reports,
  "Free · 0.6 mm High Flow nozzle" (`PRINTER_ROW_STATE_AND_NOZZLE`), "Nozzle not known" while it has reported
  none. No printer is greyed for the filament chosen.
- **The headings.** With several configurations, each one's name over its printers and then its printer
  types for download, each with the line "For download". With one, no heading but "For download" over
  the printer types.

Tests: `tests/settings-choice.test.js`, `tests/sending-several.test.js`; in Chromium
`tests_browser/test_settings_printer.py` and `tests_browser/test_send_choice.py`.

### Filament, Printer and Nozzle

**As built, stage 2** of the plan before other Onshape groups (Thu 2026-12-17), from
[Which printer a plate starts on (the wizard)](../docs/specs/2026-12-15-several-printers-design-details.md#which-printer-a-plate-starts-on-the-wizard)
and the wider profile catalog's and the profiles design's details.

- **The order and the menus.** Printer, Nozzle, Build plate, Filament, Profile. All but Profile
  are the wizard's own menu of rows (`src/panel/pick-menu.js`, the mockup's `pick*` class names;
  rows from `src/settings-choice.js`); Printer type is a menu of rows too, though the mockup drew a
  `<select>`, so all three printer fields behave alike. Profile stays the browser's `<select>`, as
  the mockup draws it. The rules of the menu of rows and the grey lines are in
  `src/css/config.css`, taken from the later mockup's `css/config.css` with its 16 × 10 chevron; no
  element style is left in `pick-menu.js` or `settings-step.js` but the texts'
  `pointer-events: none`. A menu drawn again while it is open keeps its focus only when nothing in
  it changed.
- **Printer** (`printerField`): the rows of [the Printer menu](#the-printer-menu). With one printer and
  no type for download, Printer is a plain line. With no supported printer the field is "Printer
  type", listing every printer type PenguinSlicer slices for, with the line "For a download. You have
  no printer yet." (`FOR_DOWNLOAD_NO_PRINTER`) or "For a download. PenguinSlicer cannot send to your
  printers yet." (`FOR_DOWNLOAD_NONE_SUPPORTED`). Choosing a row writes `{target, nozzle, targetGone:
  null}` and its configuration as `group` (`chooseTarget`): the new target's nozzle chosen by default, or, on Printer type, the
  nozzle chosen kept when the printer type offers it, else its first.
- **What was replaced** (`replacedLine`), when another printer's configuration lacks the filament or the
  profile chosen: "<printer> has no <filament> set up. <filament> and <profile> are chosen." or "<printer>
  has no <profile> profile for <filament>. <profile> is chosen.", until the next choice.
- **Nozzle** (`nozzleField`): for a printer, its nozzles in list order and the fitted one at the end
  when not among them, each the catalog holds for its printer type; the fitted one marked "on Shop
  H2S now" (green) or "last reported by Shop H2S" (grey, not connected); "Shop H2S has not reported
  its nozzle yet." under it when none is reported. For a printer type, or a printer with no nozzles
  listed, the catalog's sizes and flows.
- **Build plate** (`src/build-plate.js`, built Fri 2027-01-01, [the design](../docs/specs/2027-01-01-build-plate-design.md);
  `#p-build-plate`): `buildPlateField`'s rows are the words of the table's printer type and nozzle
  (`build_plates`) whose two temperatures, the entries' filament profile's `build_plates` under the
  profile's and the user's changes, are not 0 (`offeredBuildPlates`); names from `BUILD_PLATE_NAMES`. No
  field for a row without `build_plates` (a Prusa's, or a slice service's of before). `createBuildPlate`
  keeps the store's `plate.buildPlate` with the storage: a new plate and a printer chosen on the Settings
  step take the printer's remembered pick (`build_plates`), else `textured_plate`; on the Preview and Send
  steps the plate keeps its own. One no longer offered gives way to `textured_plate`, else the first offered, with
  "PETG cannot be printed on the Cool build plate." (`BUILD_PLATE_NOT_FOR_FILAMENT`) or "Home P1P does
  not take the Cool build plate." (`BUILD_PLATE_NOT_ON_PRINTER`) and "Textured PEI is chosen." in
  `#p-replaced`, and as a notification away from the step. Tests: `tests/build-plate.test.js`.
- **Filament** (`filamentField`): a lost catalog filament greyed, "Can no longer be sliced"; one that
  does not fit the printer type and nozzle sliced for greyed, "Not for this printer", its tooltip
  naming the catalog filament ("PETG-CF cannot be printed on a Bambu Lab A1."). With none that
  fits: "None of the filaments in this configuration fits <printer>. Add one with Add a filament in the
  configuration." (`NO_FILAMENT_FITS`), which holds Next. With several configurations the open menu is
  headed by the name of the configuration in use (`menuHeading`), as the Profile menu is, by an
  `optgroup`.
- **The quiet line** under Profile (`quietLine`): "Print settings: Orca's <Orca print settings>, with
  <profile>'s changes.", from the table of layers' row for the printer type and nozzle, and, where
  the row gives that word as Medium's, "Orca has nothing thinner for a 0.2 mm nozzle. Thin prints
  as Medium here." (or "thicker", "Thick").
- **The check** (`src/settings-watch.js`): while the Settings step is shown, once for each distinct
  body (`checkBody`: the printer type and nozzle, the configuration's ids of the filament and
  profile, and the changes, those the table lists under `filament_settings` going as
  `plate_filament_overrides`), `POST /api/profiles/check`. Only a problem that names a printer is
  shown (`checkLine`), as one amber line: "Structural sets Outer wall acceleration to 20000 mm/s². A
  Bambu Lab A1 takes at most 12000 mm/s². Choose another nozzle or profile."; a value past a bound
  of the table is the slice's own check's to refuse. An answer overtaken by a newer choice is never
  shown. A check that fails leaves Next on.
- **The hold on Next.** The store's `settingsHeld` is the amber line or the none-fits sentence.
  `whyNotLeave` returns it on the Settings step, so a tab click is held with "Settings first:
  <sentence>".
- **The page lines** (`reports.pageLine`, [What the wizard reports about
  itself](#what-the-wizard-reports-about-itself)): `catalog_lost_shown` (`lost`, `{printers,
  filaments}`) once a page load and Onshape group when the entries list anything lost;
  `printer_type_none` (`printer`, `model`, `diameter_mm`, `flow`, `reason`) once for each printer,
  diameter, flow and reason, for each supported printer whose fitted nozzle gives no printer type
  and nozzle. The plate's own target never gives one, since its nozzle chosen is always one the
  catalog holds.
- **A filament that does not fit after a change of printer type or nozzle** moves to the first
  that fits, on every step but Send ([The configuration per plate](#the-configuration-and-the-table-of-settings)).

The step takes `api` and `report` (`main.js` gives the request module and `reports.pageLine`);
without them the check asks nothing and no line is written. Browser checks of the select chevron
(`test_settings_step.py`) run over `SELECTS`, every menu but Filament, whose chevron is an element
of the menu of rows; the one-column geometry test still covers Filament. Tests:
`tests/settings-choice.test.js`, `tests/quiet-line.test.js`,
`tests/settings-step-profile-check.test.js`, `tests/panel.test.js` (the third line and the hold);
in Chromium `tests_browser/test_settings_printer.py` and `tests_browser/test_page_wiring.py` (the
check posted and its refusal holding Next, `printer_type_none` written). `make -C wizard
look-printer-choice` (`tests_browser/look_printer_choice.py`) draws the Settings step, the Send
step's printer choice and lines, and the icon and its details for several printers, at 320 and 640
px beside the mockup's nearest, into `docs/orchestration/before-other-teams/look/printer-choice/`.
The look targets `look-settings-step` and `look-panel-feedback` still choose a filament with
`select_option('#p-filament', …)` and stop there until changed to the menu of rows; no suite runs
them.

<a id="advanced-mode"></a>

### Advanced settings

Advanced settings fills the panel (`#advanced` in the mockup and in the mockup's
`css/panel.css`) and offers every entry of the table of settings, which is every setting of
Orca's that is a parameter with a value and that PenguinSlicer offers (334 at the pinned Orca
2.4.2), and no other: the programmatic settings and those not offered are not in the table, and
the slice service refuses them. Among those not offered are the four text settings `notes`,
`extra_solid_infills`, `sparse_infill_rotate_template` and `solid_infill_rotate_template`
(phase 2 review, item 27; [the table of settings](../contracts/settings-table.md)): the wizard
shows nothing for them because the table does not hold them, and a stored change of one is
dropped as any change the table no longer holds is. The kind `text` stays in the format for a
later Orca, and the wizard still draws a text field for it. It shows
Orca's own `label`, `section`, `group` and `explanation` for each, in the table's order, and
draws each setting's control from its `kind`: a menu of `choices` (an on-and-off setting has
"Off" and "On"), a number field of its `number_form` within `min` and `max` with Orca's
`unit` after it, or a text field of at most `max_length`. A setting with `per_variant` takes
one value. Nothing is designed by hand for a single setting.

| Part | What it is | Mockup |
|---|---|---|
| Its header | "PenguinSlicer" with the printer-status icon; "Advanced settings", the profile and the changed count ("Structural, 2 changed"); **Reset all**, which asks in a confirmation before putting every setting back | [decision 13](../docs/mockups/print-wizard/DECISIONS.md#settings-step-step-2) |
| The way out | **Back to Settings** at the bottom is the only way out; Escape does not close advanced settings | [decision 13](../docs/mockups/print-wizard/DECISIONS.md#settings-step-step-2) |
| Sections | The table's sections, as Orca has them and in its order (at Orca 2.4.2 six: Quality, Strength, Speed, Support, Multimaterial, Others, with 39 setting groups), each with its collapsible setting groups (such as Precision). No search box, no common/all switch, no "changed only" filter | [decision 13](../docs/mockups/print-wizard/DECISIONS.md#settings-step-step-2), M26 |
| Below 480 px | An accordion of bordered cards: a section's heading with a chevron and its changed count ("Strength · 1 changed"); its setting groups are rows inside. Each card opens and closes by itself | [decision 13](../docs/mockups/print-wizard/DECISIONS.md#settings-step-step-2) |
| From 480 px | A rail of section names down the left, each with a changed count, the chosen section's setting groups beside it | [decision 13](../docs/mockups/print-wizard/DECISIONS.md#settings-step-step-2) |
| Setting groups | Always one column, at most 480 px wide. A heading has a chevron and no count of its settings, only a changed count ("Precision · 1 changed"). One icon button, a double chevron, expands or collapses every setting group of a section | [decision 13](../docs/mockups/print-wizard/DECISIONS.md#settings-step-step-2) |
| Three levels | A section's heading (`.adv-sec-head`) is a band of `--panel-2` (`#eef1f4`) across its card, bold, its chevron in the ink colour; while its card is open it is `position: sticky` in the list, flush with the list's top (`top: -10px`, the accordion's padding above it, so no row shows through a strip above the band), so it stays in sight while its rows scroll. From 480 px the column's top (`.adv-col-top`, the chosen section's name and its double chevron) is pinned the same way on the panel's background (`top: -4px`, the list's padding there). The list keeps `scroll-padding-top: 44px`, more than either pinned heading's height, so a setting reached by Tab or Shift+Tab is scrolled clear of the heading and never drawn under it. A setting group's heading (`.adv-sub`) is 13 px `font-variant-caps: all-small-caps`, letter-spaced 0.05em, semi-bold (600), in the muted grey, its changed count in amber beside it; no rule under it; 14 px above it and 2 px below. Its chevron keeps the mockup's size (16 px) and colour, and the rows keep the mockup's indent | [decision 13](../docs/mockups/print-wizard/DECISIONS.md#settings-step-step-2), departed from on the owner's order ([departures on the owner's order](#departures-on-the-owners-order)) |
| One right edge | Every value box and menu of a row ends at the same right edge at every width: the unit after it (`.unit`) is 38 px wide whatever it says, and a unit "X or %" is drawn on two lines, "X" and then "or %" (`.unit .or`), so that "mm/s² or %" fits. Its text is Orca's whole unit | [decision 13](../docs/mockups/print-wizard/DECISIONS.md#settings-step-step-2), departed from on the owner's order ([departures on the owner's order](#departures-on-the-owners-order)) |
| Open and closed | Everything starts open the first time; what the user closes is remembered in the page's memory, not the browser's storage, for as long as the page is loaded: across steps, closing and reopening advanced settings, and the panel crossing 480 px. A reload forgets it | [decision 13](../docs/mockups/print-wizard/DECISIONS.md#settings-step-step-2) |
| A changed setting | A tinted background, a bar on its left and a dot after its name; under it "Profile 0.012 mm · Reset", the link putting the profile's value back. A value outside the setting's allowed range is refused where it is typed | [decision 13](../docs/mockups/print-wizard/DECISIONS.md#settings-step-step-2) |
| By keyboard | Opening puts focus on the first section's heading, or on the setting when a line of the changes box opened it; what advanced settings covers cannot be reached; closing returns focus to the line or button that opened it | [decision 13](../docs/mockups/print-wizard/DECISIONS.md#settings-step-step-2) |
| Keeping the changes | Changes are part of the user's work: kept in the browser's storage, back after a refresh | [decision 13](../docs/mockups/print-wizard/DECISIONS.md#settings-step-step-2), departed from |

A change is kept as Orca's `name` and its value written as Orca writes it, a string, so that
it goes into the plate configuration's `overrides` as it is.

**Each control.** A `choice` is a menu of its `choices` by `label` (an on-and-off setting is a
menu "Off"/"On", not the mockup's box to tick); a `number` of form `integer`, `decimal` or
`percent` is a number field (`step` 1 for a whole number, `any` otherwise; `min` and `max` from
the entry; a percentage shown without its sign, Orca's `%` after it), and one of form
`decimal_or_percent` a text field in the number field's look (`input.num-text`), since a number
field cannot hold "110%", with Orca's whole unit ("mm or %") after it; a `text` is a text field of
at most `max_length`. Orca's `explanation` is the label's tooltip, followed for a setting with a
quick change by "Also on the Settings step as Infill." Ids are the mockup's: `adv-row-<name>`,
`adv-<name>`, `adv-reset-<name>`, `adv-sec-<section>`, `adv-grp-<section>-<group>`,
`adv-tab-<section>`, `adv-expand-<section>`, each section's and group's words with every run of
other characters than letters and digits made one `-`; words that fold to an id already drawn
("A/B" after "A B") get `-2`, `-3` after it in the table's order, so each id is unique and the
same at each drawing. Which sections and setting groups are closed is kept by their words, never
by their ids.

**A value refused where it is typed** (`readInput`), as the slice service would refuse it
(`slice/src/penguin_slice/settings_table.py`): a number must match its form in ASCII digits
(`-?[0-9]+`, a decimal `-?[0-9]+(\.[0-9]+)?`, a percentage that decimal with `%`, which is added
when typed without it, or either), be at most 40 characters, a whole number within a C++ int,
and within `min` and `max` (a value at either bound accepted); a text at most `max_length`
characters counted by code points, as the slice service's Python counts them (a character outside
the basic plane, an emoji, is one; the field's own `maxlength`, which counts UTF-16 units, is
twice `max_length` so that it never refuses first), with no control character and no lone
surrogate; a choice one of its values. The refusal is the wizard's own error report
`wizard.setting_refused` (`settingRefused` in `wizard/src/sentences.js`), shown in red under the
setting (`.bad`) with the field marked `invalid`, and nothing changes: "Wall loops must be between
0 and 1000. Kept 4.", "Layer height must be at least 0 mm.", "Wall loops must be a whole number.",
"Name can be at most 4 characters long." The refusal remembers the value its sentence names as
kept, and `refreshRow` drops it (the class `invalid` and the `.bad` line) and shows the setting's
value once that value changes, as Reset all does to a changed setting; a refusal whose value
stays is kept with the text refused. An accepted number is written the
shortest way by its own digits, with only the zeros that change nothing dropped ("0.20" is "0.2",
"05" is "5", "-0" is "0"), so a figure of more digits than a double holds keeps every digit. A
change stored in an earlier load that the table no longer holds, whose value no longer fits, or
that is the profile's value, is dropped from the stored plate once both the table and the
configuration have arrived; until then the stored changes are kept as they are. One that fits but
is not written as `readInput` writes it (" 35 ", or "35" for a percentage, which the slice service
refuses without its sign) is replaced by `readInput`'s value.

**Advanced settings as built.** It fills the panel as `#advanced` in `index.html`, after `#wiz-nav`
as in the mockup, with "PenguinSlicer" in its name line and the printer-status icon at its
right. It is open while the store's `advanced` is true, which `settings.js` writes
into the stored plate's `advanced`; a page opening on the Settings step with `advanced` stored
reopens it, and on any other step does not. Its width class `wide` follows the panel's own width
at `ADVANCED_WIDE_PX` (480) by a `ResizeObserver`, so a panel dragged across 480 px redraws it.
While it is open `#wiz-header`, `#wiz-body` and `#wiz-nav` are `inert`. Which sections and
setting groups are closed, and the rail's chosen section, live in `createSettingsStep`'s closure
and nowhere else. A changed value never redraws advanced settings as a whole: each drawn row is
brought up to date in place (its value, its look as changed, the line under it) and the changed
counts are written again, and the line under a changed row is kept in place, so that a press on
Reset that blurs the field still lands.
Reset all is disabled with no change and asks with the confirmation of
[How the panel tells the user something](#how-the-panel-tells-the-user-something), inside
`#advanced`: "Put all 2 changed settings back to Structural’s values?" (for one, "Put the changed
setting back to Structural’s values?") with Keep my changes, first and focused, and Reset all.
Kept, the focus returns to Reset all; reset, Reset all is disabled and the focus goes where
opening puts it, the first section's heading.
The page's reports name the step `advanced` while it is open.

**As built, stage 3** (unit [3W2](../docs/orchestration/before-other-teams/build/3W2.md), Sun
2026-12-20), from [the profiles design's wizard section](../docs/specs/2026-12-15-group-profiles-design-details.md#what-a-user-sees-the-wizard):

- **One map of changes for both kinds** (`src/settings.js`). The table's `filament_settings` are
  settings too: `kindOf(name)` says `print` or `filament`, `sections(kind)` gives either tab's
  sections, `changedIn(test)` calls `test(entry, kind)`. A filament setting's profile value is the
  profile's `filament_overrides` for the nozzle's flow, else `GET /api/filament-values`' answer for
  the plate's key (`filamentKey()`: the table's Orca version, the catalog filament, Orca's printer
  profile and the flow; `setFilamentValues(key, body)` takes an answer only while the key is the
  plate's). `readSetting` takes `"nil"` where `nil_allowed`; `readInput` refuses a value at or
  below `min_exclusive` ("Diameter must be more than 0 mm."). `splitChanges` and `split()` take the
  plate's changes apart; a filament change's line carries `filament: true` and `full_label`.
  `useProfile({filamentId, profileId, name})` moves the plate to a saved profile by id with every
  change gone. `formatValue` writes Orca's ℃ as °C and `"nil"` as its label.
- **Drawing** (`src/panel/settings-step.js`, with the rows of `src/panel/setting-rows.js`): the tabs
  `#adv-kind-print` and `#adv-kind-filament` with `ADVANCED_TAB_COUNT` and `ADVANCED_BASED_ON`,
  each keeping its own closed sections, groups and rail section. The Filament tab: "Reading the
  filament settings…", on failure the service's two sentences and no rows; someone else's value as
  the first choice of a choice setting, or a `nil-pick` menu before a number (choice 9); under a
  changed per-flow row the flow line (`ADVANCED_FLOW_ONLY`); under a nozzle temperature the range
  note (`temperatureNote`: the profile's own `nozzle_temperature_range_low` / `_high` where it holds
  them, else the answer's, none when a bound is 0 or missing, choice 10); a figure past the greatest
  value refused as typed with the setting's `full_label` on the Filament tab only, the Print settings
  rows keeping stage 2's sentence (choice 8); `ADVANCED_ALSO_SET_BY` after the last section. The
  changes box ends a filament setting's line with " (filament)", keeping stage 2's form before it,
  and the line opens the Filament tab. The Settings step's grey lines for a profile that sets a
  filament setting for the other flow only (`#p-flow-lines`, `ADVANCED_PROFILE_FLOW_ONLY`) read
  `filament_overrides_flows`. The settings keep scrolling in their own list as in stage 2; the
  message, dialog and tabs stand above in `.adv-top`, which scrolls by itself past 60 % of the
  height (choice 11). Opening focuses the first control of the settings, as stage 2 did.
- **The filament values** (`src/panel/advanced-settings.js`, `createFilamentValues`): one attempt
  (`single: true`), kept by key for the page's life, a failure asked again at the next opening,
  so a `503` is never retried quietly under the panel line while the tab alone should say it
  failed (choice 4). Pure rules in `src/panel/advanced-rules.js` (`answerValue`,
  `filamentValuesPath`, `temperatureNote`, `typedRefusal`, `alsoSetBy`, `flowOnlyLines`,
  `settingsFlowLines`, `tabCounts`, `settingName`).
- **Save as profile** (`#adv-save-as`, `createSaveDialog`, `src/panel/save-as-profile.js`:
  `saveApply`, `nameTaken`, `dialogLines`, `NameTaken`, `createProfileSaver`): off with no changes;
  the dialog above the tabs, New profile for or Replace, Name (`NAME_CHARS`, 40) and What it is for
  (`PURPOSE_CHARS`, 120) with control characters taken out as typed; `ADVANCED_TAKES_LAYERS`, and
  `dialogLines` giving `ADVANCED_SAVED_FOR_FLOW` when a changed setting is per-variant and
  `ADVANCED_NOT_SAVED_FOLLOWS_NOZZLE` when one follows the nozzle; a taken name refused as typed;
  Save off while a field is empty or the name taken, "Saving…" while saving. The configuration is
  read when the dialog opens and the save based on that read (choice 5), through
  `createConfigSaving`; a conflict puts Save again and Leave without saving in place of Save and
  Cancel, with the mockup's `ADVANCED_CONFLICT_OTHER_TODO` / `_SAME_TODO` (choice 7). Save again
  after Replace of a profile removed meanwhile saves a new profile of the old name and purpose; a
  filament removed meanwhile gives `ADVANCED_FILAMENT_GONE` and `ADVANCED_CHANGES_KEPT` with no
  Save again (choice 6). After the save, `reloadConfiguration({ownSave: true})` and
  `settings.useProfile`; the green message until the next change.
- **The plate configuration** (`src/plate-configuration.js`, `src/slicing.js`): given the table,
  the plate's filament changes go into `filament_overrides` over the profile's, the rest into
  `overrides`; `filament_overrides` is left out while empty. `profileRefusal(profile, table)`
  refuses, before submitting, a profile the Onshape group added that holds a setting the table
  lacks or a value its entry refuses, as `wizard.plate_not_ready` with Back to Settings
  (`ADVANCED_SETTING_LOST` or `ADVANCED_VALUE_REFUSED`, then `ADVANCED_SETTING_LOST_TODO`; choice 1,
  the contract's code, so no new code; choice 2, a lost setting named by Orca's name). A built-in
  default profile is never refused there (choice 3): the slice service's suite holds every built-in
  default profile to its checks, and G-Flex PETG sets filament settings the page does not offer.
  Nor is a setting the table lacks refused when held at a value a profile of the built-in default
  holds (`heldByBuiltIn`): a profile added from G-Flex PETG's Standard slices, as the slice service's
  check takes it. While the Preview step shows such a refusal, a change of the configuration, the
  table or the plate's filament or profile draws the step again as on entering it (sliced once the
  plate is ready, refused again otherwise), so a refusal never stands under "The parts now use …"
  (the stage 3 review's N11). `slicing.js` passes the store's table to `plateConfiguration`, its kept answer keyed on the table
  too.

Tests of stage 3: `advanced-rules.test.js`, `settings-filament.test.js`,
`settings-at-bounds-filament.test.js` (every `filament_tries` row of `settings-at-bounds.json`),
`plate-configuration-filament.test.js`, `save-as-profile.test.js`, `advanced-filament-values.test.js`;
`tests_browser/test_advanced_filament.py`; the look list `look_configuration_3W2.py` (`adv`,
`adv-filament`, `adv-save`, `save-refused`). The fake front servers' table holds five filament
settings, so the browser tests show the example's labels ("Other layers" for the nozzle
temperature).

Tests: changing the filament clears the changes and picks the first profile; the caution
shows from the first change and goes when cleared; a line of the changes box opens advanced
settings at its setting with its section and setting group open; Escape does nothing in advanced
settings; closed sections survive leaving and reopening and a resize across 480 px, and are all
open after a reload; changes survive a reload; a value out of range is refused where typed; a
control is drawn for each `kind` and `number_form` of the contract's example table; focus goes
where the table says; Reset all asks and puts every setting back. Built:
`tests/settings.test.js` without a browser window (the menus, the quick changes and their values,
a value off a list, Supports, the profile's value, every refusal of `readInput` on purpose, the
change details' lines, the changes and `advanced` kept through a reload, a stored change dropped,
one written again as Orca writes it and one kept while the table has not arrived, a long figure
written with every digit, Remove all parts keeping the changes, every quick change's tooltip
naming advanced settings and no sentence saying "Advanced mode", and settings changed in advanced
settings reaching the plate configuration in Orca's form), `tests/settings-at-bounds.test.js`
(every setting of the real table at its bounds and just past them, `readInput` taking exactly
the value the shared `contracts/examples/settings-at-bounds.json` gives, the values the slice
service's suite holds its check of the overrides to) and
`tests_browser/test_settings_step.py` in Chromium (every test above, the real table less the four
text settings, 334 settings in six sections, drawn with no row for the four, the step's menus one
column at most 480 px wide held at the left at six widths, every menu's own chevron, every control
of advanced settings on one right edge at 320 and 680 px with each unit inside its box, the three
levels' looks and the section's heading pinned while its rows scroll at 320 px and the column's
heading at 680 px, the button, header, box line and tooltips saying "Advanced settings", a Reset press, Reset all dropping a refusal whose value it changed and
keeping one whose value stays, a text field taking four characters outside the basic plane at a
`max_length` of 4 and refusing five plain ones, the rail's counts and Expand all, no sideways scroll at the
seven widths with changes and in advanced settings, hostile words of the table and the configuration
shown as text and a colour of another form drawing no square). `make -C wizard
look-settings-step` writes pictures of the mockup's Settings step and advanced settings beside the
built ones at 320, 480, 520 and 680 px, in each state the mockup shows, into
`docs/orchestration/phase-2/look/wizard-5a/`, the built page given a configuration and table made
from the mockup's own sample of settings and profiles. `make -C wizard look-panel-feedback` writes
pictures of the screens the owner's phase 2 review changed on the Parts step, the Settings step and
in advanced settings, at 320 and 680 px, into `docs/orchestration/phase-2-feedback/look/panel-1/`.

## The Layout step

A 3D view of the plate the user works in directly: no modes and no tools to pick up
([decision 27](../docs/mockups/print-wizard/DECISIONS.md#layout-step)). The view fills the
panel's width and grows with it, square at narrow widths and 4:3 from 520 px, with no height
cap ([decision 25](../docs/mockups/print-wizard/DECISIONS.md#layout-step)). Its drawing buffer
follows the view's box (a `ResizeObserver` on `#layout-view`) and the screen's pixel ratio of the
moment, up to 2 (`drawingRatio` and `watchPixelRatio` in `environment.js`: a media query for the
ratio of the moment, asked afresh at each change, hears a move of the window to a screen of
another density, which changes no size in CSS pixels), so a zoom or another screen never leaves
the view drawn at the density the page opened at; the layer preview does the same (tests:
`test_the_views_drawing_buffer_follows_the_browsers_zoom` in `tests_browser/test_layout_step.py`,
`test_the_drawing_buffer_follows_the_browsers_zoom_where_3d_is_drawn_by_a_graphics_card` in
`tests_browser/test_layer_preview.py`, and `tests/environment.test.js` for the watching itself;
found Sat 2026-12-05, older than phase 5). The step does not
change the list of parts: no duplicate, delete, undo or redo, and Delete, Ctrl+D, Ctrl+Z and
Ctrl+Y do nothing; no scale, cut, mirror or per-part settings
([decision 24](../docs/mockups/print-wizard/DECISIONS.md#layout-step), M16). Its look is
`#layout-toolbar` down to `#layout-info` in the mockup, under "Layout" in `css/panel.css`,
and its gestures are those of `js/layout3d.js`.

### What is on the step

| Part, top to bottom | What it shows | Mockup |
|---|---|---|
| Toolbar | **Arrange**, **Auto-orient**, and at the right a "?" icon opening the list of gestures in a small panel | [decision 59](../docs/mockups/print-wizard/DECISIONS.md#words-on-the-panel-version-6), [decision 62](../docs/mockups/print-wizard/DECISIONS.md#the-rotation-handle-version-7) |
| The status line | `#layout-alert`, under the toolbar, above the view; 26 px tall whatever it says. Green when every instance fits ("✓ All 16 instances fit the plate."). While anything holds Next (`.ok` off) it is red in the red message's style (`#wizard .layout-alert:not(.ok)` in `css/wizard.css`: the 4 px red left edge of `.msg.error`, the mockup's pale red ground, its first words at weight 600), naming the first thing that holds Next with "+1 more ↓" when there are others; a click on it scrolls `#layout-errors` into sight (`block: 'nearest'`). Its words never wrap: a sentence longer than the line is cut with an ellipsis (`.layout-alert .first` in `css/panel.css`), at 320 px most problems' sentences, and the whole sentence is its `title` and the red message under the view. This is the step's message at the top of the step (feedback item 2). Drawn at every change, during a drag or a turn as well, so its words agree with the instances drawn red (feedback item 13; tests: `test_instances_turn_red_during_a_drag_with_the_message_at_the_top_and_back_at_once`, `test_instances_turn_red_during_a_turn_by_the_handle_with_the_message_and_back_at_once`, `test_the_status_line_sits_above_the_view_in_the_red_message_style_and_the_messages_under_it`) | [decision 27](../docs/mockups/print-wizard/DECISIONS.md#layout-step), M7, departed from on the owner's order ([departures on the owner's order](#departures-on-the-owners-order)) |
| The view | View buttons in a corner (Zoom to instances, Whole plate, Top); at the bottom left the pointer line, 11 px, saying what is under the pointer (an instance's name, "Lay it on this face: 0.250 in tall", "Drag to turn · Shift: 45° steps") | [The Terms](../docs/mockups/print-wizard/DECISIONS.md#terms), M7 |
| The selection line | Nothing selected: "90 instances on the plate, 10 beside it.", where an instance the user dragged wholly off the plate (its footprint's box past any edge, and not beside the plate) is counted in neither; one: its name, footprint and height in its part's units; several: "5 instances move and turn together". Beside it at most one link: "Lay it the best way" when the selection does not lie its best way, "Put back as modelled" when laid differently from the model, nothing when it lies as modelled and that is its best way | [decision 57](../docs/mockups/print-wizard/DECISIONS.md#arrange-spacing-version-6), [decision 59](../docs/mockups/print-wizard/DECISIONS.md#words-on-the-panel-version-6) |
| The messages | `#layout-errors`, under the selection line and its link, above the figures line, where the mockup has them, in `panel/layout-step.js`'s `drawMessages`: first, under "Fix these 2 before Next:", one red message (`message`, kind `error`, the Parts step's style) for each problem with its button, and one more, `DO_NOT_FIT(n)` ("1 instance does not fit on the plate."), when instances wait beside the plate and no problem names any of them (`layout.js`'s `holdsByNote`: one laid down or turned with no free spot left), a click on it selecting the instances beside the plate; then anything the wizard moved. So every status that is not ok has a red message (test: `test_an_instance_laid_down_with_no_room_holds_next_with_a_red_message`). A message about a move, and "Arranged 16 instances.", goes at the user's first move or turn (`place`, for a note of kind `ok`), and otherwise when the user leaves the step; a problem stays until fixed. Drawn at every change, during a drag or a turn as well. **The view never moves on the page** (the final review, round 1): nothing above it changes height, and `keepHeight` sets the step's `min-height` to the tallest it has been since the user came to the step (`freeHeight` at each coming), so messages that go never shorten the page and the browser never pulls a scrolled panel down. A change of the view's own height (`#layout-view` watched by the step's `observeSize`, a `ResizeObserver`), which follows the panel's width, measures the kept height afresh while the step shows: without it a panel narrowed after being wide (a window out of full screen) kept the wide view's height as empty room under the view, and a panel scrolled down showed only that room (found Sat 2026-12-05, from round 1; test: `tests/layout-step.test.js`). The step is `display: flow-root` (`css/wizard.css`), so the figures line's 8 px bottom margin stays inside the step and its kept height counts it; outside the step that margin would count in the panel's height only while the step's content fills it, and the panel would grow 8 px shorter under a held drag when a message goes (tests: `test_the_view_never_moves_on_the_page_as_a_drag_makes_and_ends_a_problem`, `test_the_view_does_not_move_when_the_messages_under_it_go_with_the_panel_scrolled_to_its_end`, `test_the_view_does_not_move_under_a_held_drag_when_a_message_goes_in_a_tall_panel_scrolled_to_its_end`, at 320 and 680 px). Every sentence here is the wizard's | [decision 59](../docs/mockups/print-wizard/DECISIONS.md#words-on-the-panel-version-6) |
| The figures line | "340 × 320 mm, up to 340 mm tall, 12 mm apart" (5 mm with supports off; with a raft 8 mm, and the height less the raft's, "up to 338.6 mm tall"), the sizes only, from the catalog's entry of the plate's printer type and nozzle in the table of settings (`LAYOUT_SIZES` in `src/sentences/settings-sentences.js`); the summary's third line names the printer | [decision 55](../docs/mockups/print-wizard/DECISIONS.md#units-version-6), [decision 59](../docs/mockups/print-wizard/DECISIONS.md#words-on-the-panel-version-6); several printers' design |

**As built, stage 2.** The figures line names no printer: the plate's target is named once, in
the summary's third line, so item 10 of [Phase 5, the real printer](#phase-5-the-real-printer)
is replaced. `FIGURES` in `src/layout-sentences.js` is left unused. The plate's size follows the
plate's printer type and nozzle ([The configuration per plate](#the-configuration-and-the-table-of-settings)):

- **The centre move.** On a change of printer type or nozzle, `layout.js` moves every instance by
  the difference of the two plates' centres, stores it and checks it again, so a placement
  measured from the plate's centre is kept. A move back (Go back) puts every instance not moved
  since back exactly, and a move made in between is kept, moved back by the same difference.
- **A target that went** before a slice shows its sentence as a grey note under the view
  ([Which printer a plate is for](#which-printer-a-plate-is-for)).
- **Laid out for.** After Lay out for at the Send step, the store's plate `laidOutFor` (`{name,
  fromName, from: {target, nozzle}}`, written by `sending.js`) draws "Laid out for <name>, chosen on
  the Send step." (`LAID_OUT_FOR`) with **Go back to <name>** under the view, with the step's other
  messages; the line stays until a sliced file is made for the plate (the Send step's `noteDone`),
  so a slice accepted and then failed leaves it and its Go back.
- **`fitOn(entry)`** (`layout.js`): the plate's instances moved by the difference of the two
  plates' centres and checked by the placement check against another printer type's plate,
  `{outside, total}`, nothing moved or stored; the Send step's `fitCheck`, which `main.js` gives
  with `configuration.js`'s `catalogPrinter` finding the other plate.

Tests: `tests/layout.test.js` (the centre move, the gone note, `fitOn`), `test_layout_step.py`.

### Moving, turning and looking

The mouse works as in Onshape, not as in Orca (M2): drag an instance to move it; right-drag
to look around; Shift-drag, middle-drag or Ctrl with right-drag to slide the view; scroll to
zoom; a left-drag on empty plate looks around. Shift-click or Ctrl-click adds an instance to
the selection, and dragging one of a selection moves them all. F zooms to the instances,
Ctrl+1 looks from above, Ctrl+A selects every instance and Escape clears the selection; no
other key is designed for this step. A touch screen works for every click; the gestures are
designed for a mouse.

**The rotation handle** ([decision 62](../docs/mockups/print-wizard/DECISIONS.md#the-rotation-handle-version-7)):
a round handle beside the selection that turns it about the vertical. The user turns the part
itself, never a box round it: everything about the handle is fixed to the selected
instances and turns with them.

- **The pivot** is a point of the selection that a turn does not move: for one instance its
  footprint's centre (`x`, `y`, the centre of the box of the part as it lies, which the
  contract turns the instance about), for several the middle of their centres. Several small
  turns end exactly as one large one.
- **The handle** sits on a direction fixed to the selection (counted from the first selected
  instance's angle), `GAP_PX` (28 px) outside the selection's outline that way, joined to the
  outline by a stem. Its distance from the pivot is therefore the same at every angle, and
  after a turn it is where the pointer left it, with no jump at the release.
- **The turn** follows the pointer: the selection turns through the angle the pointer sweeps
  round the pivot, any number of times round, in whole degrees (the form the plate
  configuration takes, so nothing changes when the drag ends). Each instance turns rigidly
  about the pivot.
- **The selection's outline** is each selected instance's outline as it lies, dashed in the
  selection's blue, turned and moved with it: the coarse outline (at most 32 corners) that holds its footprint, which
  the worker's placement check returns for each instance at angle 0 (`shapes`). It never
  reshapes itself at the release.
- **Nothing moves by itself.** A new selection, or a lay-down within it, puts the handle at
  the back of the selection. Once the face patches of one selected instance are in sight it
  takes, once, the first direction in steps of 45° whose spot covers none of them; never
  during a drag, never while the pointer is on it, and never once the user has pressed on it
  (`handleSettled()` in the view's test hooks). After that the handle moves only as the
  selection turns or moves. A press on the view focuses it without scrolling the panel, so
  the plate never slides from under the pointer at the press.

The mesh moves before the frame is drawn, so the handle and the outline never lead it. A
readout beside the handle shows the first selected instance's orientation on the plate
("↺ 37°"). Holding Shift snaps that orientation to multiples of 45° (to the nearest whole
degree), taking effect at once when pressed or let go mid-drag; in a selection the first
instance snaps and the others turn by the same angle. The handle is drawn over everything.
When a drag ends each instance's angle is stored and the placement check runs on it.

### The orbit centre

Both 3D views, the Layout view and the layer preview, turn about what the user looks at, as
Onshape does. The point a turn of the view pivots about is its **orbit centre**, picked once when
the turn begins (a press of whichever button or finger turns that view, as below), never on a
frame:

1. the surface under the pointer: in the Layout view the nearest instance (the meshes' own
   triangles, the same ray test as a hover) or else the plate (the printer's rectangle at height
   0); in the layer preview the nearest of the instances' boxes, each cut at the height of the
   layer shown, or else the plate;
2. else the same at the centre of the view;
3. else the centre of the plate's contents: in the Layout view the centre of the instances' box,
   half their height up, or the plate's centre with no instance; in the layer preview the centre
   of the sliced plate's box, half way up to the layer shown.

When it is picked the camera's target moves along the view's axis to the orbit centre's depth,
which changes nothing on the screen; the view then turns rigidly about the orbit centre (about
the vertical for a sideways drag, about the camera's horizontal axis for an up-and-down drag,
the polar angle kept within the view's limit of 0.49π), so the orbit centre keeps its place on
the screen through the whole drag and nothing jumps when it begins. Panning and zooming do not
use the orbit centre: the Layout view's wheel zooms toward the plate under the pointer, the layer preview's
toward the target. Since every turn picks its orbit centre afresh and the target sits at its depth,
no sequence of zooms, pans and turns leaves the pivot floating away from every surface. Which
drags turn the view is unchanged: on the Layout step a right-drag, or a left-drag that begins on
no instance; on the Preview step a left-drag; one finger on a touch screen in both.

The sliced model in the layer preview is picked by its instances' boxes, not its toolpaths: a
file can hold millions of segments, and a box test of each instance at the drag's start costs
nothing that shows. A point picked on a box can lie a little in front of the toolpaths where a
part is not box-shaped; the view still turns about a point on the part. A sliced file shown with
no plate (no ghost) has no boxes, so only the plate is picked.

**As built.** `wizard/src/orbit.js`, pure geometry on plain arrays: `alongView` (the target moved
along the view, null for a point behind the camera or nearer than `MIN_DEPTH_MM`, 1 mm),
`orbitAbout(camera, centre, yaw, pitch, {minPolar, maxPolar})` (a polar angle already outside the
limits is never pushed further nor pulled back with a jump), `chooseOrbitCentre`, and the picks
`rayHitsBox`, `rayHitsPlate` and `rayHitsBoxesOrPlate`; and `orbitAboutWhatIsSeen(controls,
element, pick)`, which each view calls once on its OrbitControls. It takes over the controls'
`_handleMouseDownRotate` and `_handleTouchStartRotate` (to pick the orbit centre after the controls'
own start) and `_rotateLeft`, `_rotateUp` and `update` (to apply the turn about the orbit centre
before the controls' own update, which then finds nothing to turn): private methods of three.js
release 170's `OrbitControls.js`, so a new release of three.js must be checked against them. Tests:
`tests/orbit.test.js` (the orbit centre keeps its screen position when picked and through every
step of a turn, the polar limits, the order of the picks, the box and plate picks, and the wiring
on a stand-in for the controls: one pick a turn, after zooms and pans the target at the new
centre's depth); in Chromium, `test_a_turn_pivots_about_the_point_under_the_pointer_which_stays_still_on_the_screen`
(`tests_browser/test_layer_preview.py`), which shows the real controls call those methods. Not
seen with a person's hand on a real screen: how a turn feels on a trackpad and a touch screen.

### The selection's colour

One selection colour, on the owner's order (feedback item 29; a departure from the mockup,
whose selected instance kept its part's colour with a faint dark-blue emissive glow). Each
instance's body is drawn in the colour `bodyColours` of `wizard/src/panel/layout-colours.js`
gives it (`bodyColour(own, {bad, selected})` for each instance): `SELECTED` (`#2f81f7`, the accent of the handle
and the outline) while selected, whatever its part; `BAD` (`#d1242f`) while a message names it
(the model's `marked`); `SELECTED_BAD` (`#7a0f1a`, a darker red) when both, so that it reads as
breaking a rule and as selected, its dashed outline and the handle saying the second as well;
and otherwise its part's `PART_COLOURS` entry. The material stays Lambert with flat shading and
no emissive, so a selected body is lit and shaded and its shape reads. `paintAll` in
`layout-view.js` sets every body from `bodyColours(model, colourOf)`, the one function the Node
tests check, at every telling, during a drag too (`repaint`), on whichever geometry
the mesh draws, whole or coarse, so the coarse copies of a heavy plate carry the same colours at
rest and moving. Clearing the selection gives every instance its part's colour back. The face
patches lie on the selected instance, over the blue, so they are white (`PATCH_REST` 0.3,
`PATCH_HOVER` 0.75) where the mockup's were blue. No part colour is near the selection blue:
`PART_COLOURS` keeps every entry at least 30 (CIEDE2000) from `SELECTED` and from
`SELECTED_BAD`, and 25 from `BAD`; the mockup's slate blue `#9fb4c8`, lavender `#b7a6d6` and sky
blue `#8fc3d6` were 19, 26 and 23 from it and are replaced by sage `#b4bf96`, mauve `#d6a6c8`
and peach `#e0b090`, in the Parts step's pictures as in the view.

Tests: `tests/layout-colours.test.js` (the colour table for selected, unselected, selected and
bad, and bad; several selected among several parts; the selection cleared giving each part's
colour back; each part's colour asked once a pass; every part colour's distance from the three,
by a CIEDE2000 worked out in the test); `tests_browser/test_layout_selection.py` at 320 and 680 px
in software drawing, reading each instance's colour through the view's test hook `colour(id)` and
the pixels inside each instance's footprint from `snapshot()`: one selected and then one of each
of three parts selected, the only blue ones among six instances, the colours back when cleared;
a selected instance too close to another a darker red than the other, with its outline and handle
drawn; on two hubs of 150,000 triangles (past `REST_TRIANGLES`), the unselected one drawn as its
coarse copy at rest and both while held mid-drag, the colours the same. `red(id)` is true of
`BAD` and `SELECTED_BAD` alike. The patches' colour is tested on purpose: the hook `patchLook()`
gives each patch's colour and opacity (white, 0.3), and the middle of a patch in the picture is
a whitened blue (`test_the_face_patches_are_white_over_the_selected_blue`, at 320 and 680 px).
`make -C wizard look-layout-selection` (`tests_browser/look_layout_selection.py <folder>`) writes
the pictures ([the record](../docs/orchestration/phase-2-feedback/records/layout-selection-and-shared-orientation.md)).

### Laying an instance on a face

Selecting one instance shows translucent white rounded patches on the faces it could lie on;
a click on a patch lays it down on that face; a double-click on a flat face does the same. No
button and no mode; with two or more selected, no patches (M1;
[decision 49](../docs/mockups/print-wizard/DECISIONS.md#lay-on-face-faces-on-the-hull-version-5)).
**Hull patches** lie on the flat faces of the part's convex hull; **bounding-box patches** lie
on a side of the part's bounding box where no hull patch points that way, drawn like the hull
patches (M29;
[decision 61](../docs/mockups/print-wizard/DECISIONS.md#lay-on-face-faces-on-the-hull-version-5)).
Only patches in sight are drawn and clickable; the face the instance lies on has none; a
patch brightens under the pointer, and the pointer line says what laying it there gives
("Lay it on this side: 1.732 in tall"). Patches appear within `PATCHES_MS` of selecting; until
the worker has the faces, the instance is selected with no patches.

**Every instance of a part has the same face down** (feedback item 30). A lay carries to every
instance of the part: `layOnNormal(id, normal, {only})` and the selection's link
(`link.run({only})`) call `layAs(ids, normalOf, {only})`, which lays the instances asked for as
below and, unless `only`, every other instance of their parts on the same face
(`othersOfParts`), each by `layOnFace(lay, normal)`, the rule the instance clicked follows: about
its own footprint centre (`x`, `y` unchanged) and keeping its turn about the vertical (`angle`
unchanged). `only` is the pointer's Alt (`e.altKey` at the `pointerup` of a patch, at the
`dblclick`, at the link's click). The carried instances are not settled: they stay where they
stand, nothing is arranged, and the placement check that runs after the whole change marks any
then too close, across an edge or too tall, with the usual messages and buttons. One carried that
waits beside the plate (in `parked`) is laid the new way and waits there still
(`keepWaiting`): turned as `fit` says when it is now too long for the plate as it is turned, and
moved right until its footprint's box is wholly right of the plate again (`besideStill`, which
asks the worker's `check` apart from the placement check, so that no telling sees it across the
edge for a moment and Arrange's or a lay-down's message lets it go); never put on the plate, so
that the next Arrange places it lying the new way, as a single lay-down leaves a waiting one
waiting (decided by the builder: a single lay on a waiting instance settles it, which may bring
it on the plate; a carried one is not the user's to move). The change is one change: the
instances are stored once (`persist`) and checked once after it, so a sliced plate counts as
changed exactly as after one lay (`tests/invalidation.test.js`, "a lay carried to every instance
of a part"). The pointer line over a patch of a part with several instances says "Lay all 4 on
this face: 0.250 in tall · Alt-click: only this one" ("Lay both" for two; `POINTER_PATCH(kind,
height, units, count)`); the link's tooltip `LINK_TIP` "Every instance of this part. Alt-click:
only the selected ones." shows when the part has instances outside the selection; the list of
gestures says "Laying on a face and Auto-orient change every instance of the part. Hold Alt to
change only the selected ones." Keys are named "Alt" on every system: the wizard names no key
differently on a Mac ("Ctrl+A", "Ctrl+1"), and Option sets the same `altKey`. Alt is read at the
`pointerup` that ends the click: let go of Alt before the button and every instance changes;
press it only before the release and only the one clicked does (test:
`test_alt_is_read_when_the_pointer_button_is_released`).

**Arriving instances share the part's face** (the orchestrator's ruling on item 30, for the
owner to overrule). Instances added by a raised quantity arrive lying as `arrivingLay(key, best)`
says: when every instance of the part already on the plate has the same face down, that face,
laid from the part's best way by `layOnFace(best.lay, down)`; when they do not all agree (one was
laid alone with Alt), or the part has none, the part's best way (`best.lay`). Their angle and
place follow the rule of every arriving instance (turned to fit when too long, then settled near
the others). A part removed and added again has no instance left and arrives fresh (item 12).
Tests: two spacers stood on a side, the quantity raised to 4, the two new ones on that side;
one of two laid alone with Alt, the third arriving its best way.

Tests (`tests/layout.test.js`, each seen to fail before the change): a patch lays all three
spacers on that face, each where it stood with its own turn (one of them turned 30°), as
`layOnFace` lays one, and leaves the bracket untouched; with `{only: true}` only the one; the
instances stored in one write and the plate opened again with the new lays; three tiles stood on
an edge on a diagonal and laid flat by one click: the one clicked moved to a free spot as a
lay-down's rule says, the other two where they stood, too close, marked, with the message and
Arrange, which then fixes them; slabs waiting beside the plate laid the new way and still beside
it, then placed by Arrange lying that way; 25 slabs, those waiting made wider by the lay and kept
wholly right of the plate with Arrange's message still counting them; a bar waiting beside the
plate, squared, left too long by the lay and turned to fit; the link with and without Alt.
`tests_browser/test_layout_selection.py`: a click on a patch in Chromium lays every spacer, its
pointer line first saying "Lay all 3 on this … · Alt-click: only this one", and an Alt-click only
the one, the others as they were.

**Laying down never moves another instance**
([decision 26](../docs/mockups/print-wizard/DECISIONS.md#layout-step)):

| What follows a lay-down | Message |
|---|---|
| It still fits where it stood | None |
| It no longer fits: moved to the nearest free spot, turned if need be | Green: "L Bracket #1 no longer fitted where it stood, so it was moved to the nearest free spot." |
| No free spot: it waits beside the plate, marked as off the plate, already turned to fit the plate if it is too long as it lay | Amber: "L Bracket #1 no longer fits on the plate and waits beside it. No spot on the plate is free for it lying this way. The other instances stay where you put them; press Arrange to make room." |

A hull face can point any way, so the page keeps each instance's turn as a full rotation and
sends it as [An instance in phase 2](../contracts/plate-configuration.md#an-instance-in-phase-2)
says: `orientation` and `angle` when the turn is one of the six axes followed by a turn about
the vertical, and otherwise `rotation`, the unit quaternion `[w, x, y, z]` of the turn out of
the part's own coordinates, with `angle` the whole degrees about the vertical after it. The
footprint, its centre and the lowest point are the contract's for that rotation, so the
page's placement check and the slice service's place the instance alike.

### Parts arrive lying their best way

A new part's instances are laid down by auto-orient, and nothing is said (M3;
[decision 27](../docs/mockups/print-wizard/DECISIONS.md#layout-step)). **Auto-orient** does the
same on request (`autoOrient(ids, {only})`): for every instance when none is selected, and
otherwise for the selected instances and every other instance of their parts (feedback item 30),
each lying its own part's best way (`bestLaid`: kept where it stands with its turn, turned to fit
when then too long); with `only` (Alt held: the click's `altKey`, or Alt with Enter or Space on
the button, taken by its `keydown`) the selected instances alone. It arranges the plate in two
cases only, with nothing selected or with `only`, when the plate then breaks a rule other than
the height, and says "Arranged the plate again to make room."
([decision 59](../docs/mockups/print-wizard/DECISIONS.md#words-on-the-panel-version-6)). With a
selection and no Alt (`carries`) it arranges nothing, whether or not other instances changed
(the owner's answer to item 30: "Nothing moves by itself and nothing is arranged
automatically"), waiting ones kept wholly beside the plate (`besideStill`), and the check marks
what then breaks a rule (test: `Auto-orient with a selection and no Alt arranges nothing, even
when only the selected instances change`).
A too-tall message's Auto-orient (`run({only})`) does the same for the instance it names. Its
tooltip `AUTO_ORIENT_TIP`: "Lay every instance of the selected parts, or every instance when none
is selected, the best way. Alt-click: only the selected ones." Tests: Auto-orient of one tile
lays all three where they stand and with `only` the one; carried, it arranges nothing and the
three then too close are marked with Arrange; with `only` it arranges again as before; tiles and
rods selected together each lie their own part's best way and nothing moves; the too-tall
message's button carries; in Chromium, Alt-click and Alt+Enter on the toolbar button change the
selected one only and Enter all, and Alt+Enter on a message's button only the instance it names.

### Arrange

**Arrange** places every instance on the plate, in a compact pile about the plate's middle, at
the spacing the settings ask for, says "Arranged 16 instances.", and never turns an instance
([decision 64](../docs/mockups/print-wizard/DECISIONS.md#arrange-spacing-version-6), M6), where
Orca's arranging may. Arrange and Auto-orient stay two buttons. When Arrange cannot fit
everything and laying instances their best way would fit more, its message offers that as one
button: "Arrange placed 12 of 16 instances; 4 instances do not fit and wait beside the plate.
Arrange keeps how each instance lies. With 5 instances laid the best way, everything would
fit. Or lower some quantities and print the rest later.", with **Lay them the best
way: all fit**.

The wizard turns an instance about the vertical only when it has just laid it down itself and
it is then too long for the plate, by a quarter, an eighth or three eighths of a turn, the
first that fits, at four moments
([decision 64](../docs/mockups/print-wizard/DECISIONS.md#arrange-spacing-version-6)): a part
that arrives too long as it lies, before it is first arranged; an instance Auto-orient lays
down that is then too long; an instance a lay-down leaves beside the plate, which waits turned
so that Arrange can place it; an instance moved to the nearest free spot after a lay-down. A
353 mm rib on a 340 × 320 mm plate fits only on the diagonal.

### The placement rules, and what each problem says

The slice service's own rules
([Checks](../contracts/plate-configuration.md#checks), step 5), so that a plate the wizard
passes is one the slice service accepts: every instance's footprint at least `MARGIN_MM`
(3 mm) inside the printable area and, on a printer whose table entry has `keep_clear` (the P1P,
P1S, X1, X1 Carbon and X1E), as far from that area, no instance taller than the printable height less what a raft
lifts it ([Bed adhesion](#bed-adhesion)), and
`SPACING_SUPPORTS_MM` (12 mm) between shadows with supports on, `SPACING_RAFT_MM` (8 mm) with a
raft and supports off, `SPACING_MM` (5 mm) with neither. The messages below then say "with a
raft" in place of "with supports on", and "the printer prints up to 338.6 mm on a raft". An
instance's *shadow* is its part's true outline seen from above as it lies and is turned, the
union of all its triangles projected onto the plate, holes kept and overhangs counted as far
as they reach; its *footprint* is the convex hull of that, which the margin, the centre and
Arrange use ([The spacing rule: shadows](../contracts/plate-configuration.md#the-spacing-rule-shadows)).
So parts nested by hand pass when their shadows keep the spacing, though their footprints
overlap. Supports are on exactly as the plate
configuration's contract says: `enable_support` `"1"` among the changes, or the profile's
value `"1"` ([decision 57](../docs/mockups/print-wizard/DECISIONS.md#arrange-spacing-version-6)).
Next is off while any rule is broken.

| Problem | The message | Its button |
|---|---|---|
| Two instances too close | "L Bracket #1 and Gusset Plate #2 are 6.2 mm apart; instances need 12 mm between them with supports on. Drag one away, or press Arrange." | Arrange |
| Many instances too close | One message for all of them: "23 instances are closer than 12 mm with supports on. Press Arrange, or drag them apart." Each stays marked in the view | Arrange |
| Across the plate's edge | "Gusset Plate #3 is not fully on the plate: it crosses the left edge. Drag it inward, or press Arrange." | Arrange |
| Longer or wider than the plate takes as it is turned | "Shooter Hood Rib #1 is 352.7 mm (13.885 in) from left to right as it is turned; the plate takes 334 mm. Press Turn it to fit to turn it and arrange the plate again." Where it still stands on the plate, the message opens with "not fully on the plate" and goes on with the same sentences | **Turn it to fit**, in place of Arrange: turns it as on arrival and arranges again |
| Too near the corner the printer keeps clear (`NEAR_CORNER`) | "Gusset Plate #3 is too close to the plate's front left corner, which must stay empty on this printer. Drag it away, or press Arrange." | Arrange |
| Reaching that corner wherever it lies, as it is turned (`OVER_CORNER`) | "Gusset Plate #3 does not fit as it is turned: the plate's front left corner must stay empty on this printer. Press Turn it to fit to turn it and arrange the plate again." | Turn it to fit |
| A part that fits the plate at no turn | The same first sentence, then "Lay it down another way." | None |
| Too tall | "Shooter Hood Rib #1 stands 352.7 mm (13.885 in) tall; the printer prints up to 340 mm. Lay it down another way, or press Auto-orient." | Auto-orient |

**Red while dragging.** The check runs on every movement of a drag or a turn (`place`), on
the latest positions only. Every telling of the layout during a drag repaints the meshes'
colours from the model's `marked` (`repaint` in `layout-view.js`, the colours only: the
dragged meshes follow the pointer, not the model), in the same telling that sets the status
line at the top, so an instance a problem names turns red when the message appears and back
when the rule holds again, before the drop. Measured with `make -C wizard measure-layout`
before and after this was built: [the record of batch layout-1](../docs/orchestration/phase-2-feedback/records/layout-1.md).

**What the layout remembers when the parts change.** `layout.js` listens to the Parts step
on every step, not only on the Layout step: a part no longer among the Parts step's rows
(removed, or every part by Remove all parts) takes its instances out of the layout, with
their lay, angle and place, their selection, their mark of waiting beside the plate and the
part's best way, and the stored plate's `instances` are written without them
(`forgetRemoved`). The removal runs in turn, after any change of the instances still
running (a join placing new instances, Arrange, a lay-down), as every change of the list does.
The worker forgets the part's mesh at once, so a change still running stops quietly at its
next question about the removed part (`askAbout`, or a failed answer while a part on the
plate is no longer listed): no failure is shown, and the removal that follows tidies the
plate and checks it again; the next join places whatever the quantities still want. Tested
by removing either part while a join waits for a new instance's place. Every removal of
instances (`dropInstances`, for a part removed and for a lowered quantity) keeps the last
check's answer for the instances left, their indices moved to the new ones and every problem
naming a removed instance dropped, so the model, which the Layout view reads at every telling
on any step, is never worked out from a check older than the instance list; the problems of
the instances left stay shown until the new check answers, and the removal publishes them at
once, so what holds Next (`layoutProblem`) is theirs from the first telling. A removal also
moves the check's `version` and its own count (`drops`): a check in flight, which answers about
the list before the removal by its old numbers, is never taken (`runCheck` asks again about the
instances left). Tested with a check answer worked out before a removal and delivered after it
(`InThreadWorker.hold('check', { workedOut: true })`), the model read at every telling; with
three instances, the first removed and the other two too close, their problem, marks, bounds,
heights and outlines read at the first telling; and with an instance too long for the plate
keeping its Turn it to fit. A listener of the layout that
throws stops neither the others nor the change that told them: its fault goes to the page's
error event (`reportError`), which the page's reports about itself hear. Tested by removing
either of two too-close parts on the Parts step, with a listener reading the model at every
telling (`tests/layout.test.js`) and in Chromium
(`test_removing_one_of_two_too_close_parts_on_the_parts_step_frees_next_and_the_layout_step`). The same part added
again therefore arrives fresh, laid by auto-orient as a part never seen before. A part still listed, arriving or not, keeps its instances: a
changed quantity keeps the existing instances' lay, angle and place, and adding a different
part keeps every existing instance's.

An instance Arrange left beside the plate has no message of its own (Arrange's message counts
it), except one too long or too wide as turned, which has its row above and is not counted by
Arrange. A click on a message selects the instances it names. **An instance moved or turned while
Arrange, an auto-orient or a lay-down is being worked out** stays where the user put it. The other
instances take the places found for them, no green note is shown, and the check names whatever is
then too close or off the plate. **Turning supports on after
arranging moves nothing**: instances now too close get the usual message until the user
presses Arrange or drags them.

The instance names in messages are those the slice service gives: the part's name and a count
from 1 ("L Bracket #2"), counted in the order of the plate configuration's `instances`, so that
a message of the wizard and a refusal of the slice service name the same instance alike.

Open: saying that a part will need supports
([Saying that a part will need supports](README.md#saying-that-a-part-will-need-supports));
build nothing for it.

Tests (on the fake clock where timed, and on the real exported parts kept in the repository):
each problem row reached on purpose with its sentence and button; Turn it to fit turns and
arranges; Arrange keeps a 37° instance at 37°; Arrange's partial message and its button; each
of the four turning moments; a lay-down that moves to a free spot and one that waits beside;
supports turned on leaves positions unchanged and shows the too-close message; messages about
moves go on leaving the step; Delete, Ctrl+D, Ctrl+Z and Ctrl+Y do nothing; the rotation handle:
ten turns of 9° end as one of 90° in place and angle on a real part of no symmetry, and on
three instances turned about their group's centre, the pivot unchanged across turns, the handle
after the release where it was at the release and on the pointer's line, the outline the same at
the release as during the turn, and Shift snapping the orientation; instances red during a drag
exactly while the message at the top shows; F, Ctrl+1, Ctrl+A and Escape do what the table
says; a lay-down answered before the worker returns the faces shows no patches and then the
patches; Remove all parts, and a part removed and added again (with and without a page opened in
between), bring the part back fresh, while a changed quantity and a different part added keep
the existing instances' lay, angle and place.

**As built.** The step's behaviour is `createLayout` in `wizard/src/layout.js` (`model`,
`subscribe`, `resume`, `select` with `'only'`, `'toggle'`, `'set'`, `'all'` and `'none'`, `place`
and `endDrag` for a drag, `layOnNormal(id, normal, {only})`, `autoOrient(ids, {only})`, `arrange`,
`turnToFit`, `layAllBestWay`, `patches`, `plateAngle`, `settingsChanged`, `idle`; the model's
`link` and each problem's `action` take `run({only})`); its body colours are
`wizard/src/panel/layout-colours.js`; its sentences are in
`wizard/src/layout-sentences.js`; its drawing is `createLayoutStep` in
`wizard/src/panel/layout-step.js`, into the mockup's markup from `#layout-toolbar` to
`#layout-info` (without the mockup's `#btn-tilt` and `#rest-strip`, which belong to its other
mouse schemes and ways of laying down), and the 3D view `createLayoutView` in
`wizard/src/panel/layout-view.js`, three.js on the frame seam (`realFrames` in
`wizard/src/seams/frames.js`, the one place that asks for an animation frame), made the first
time the step is shown. An instance is `{id, part, lay, angle, x, y}`: `part` its part's row key
(`<sha256>.<units>`), `lay` the unit quaternion of how it lies, `angle` its degrees about the
vertical after that (a fraction only during a turn, whole when the drag ends) and `x`, `y` its
footprint's centre; the stored plate's `instances` keep `{part, lay, angle, x, y}`, and one the
page cannot use is dropped and made up from the part's quantity. The plate configuration the
worker is asked about names each part `p1`, `p2`, … in the order of the plate's instances, and
each instance by `instanceTurn(lay, angle)`; the worker's answers carry the contract's `angle`,
of which only the change from the one sent is taken, since an orientation may hold a quarter turn
of the lay. Instances follow the arrived parts' quantities when the step is shown and, while it is
shown, whenever the parts change, and when the Preview step is entered (`layout.catchUp()`, asked
by the Preview step before it reads the plate, so that a tab click from the Parts step past the
Layout step slices the quantities as they stand); the Layout step tells its listeners once more
after the joined instances are stored; the first instances of a plate are arranged without a message,
and those that join a plate already laid out are put at the middle of the instances on the plate
and settled (the worker's `settle`), every other instance where it stands. Each time the step
is shown, every part on the plate has its best way asked of the worker once (`orient`), those
of a page opened again included, and a page opened again runs the placement check on its
stored instances before it says anything fits. The opening sets the stored step before
`layout.resume()` takes up the stored instances, so entering the Layout step joins nothing until
then (`loaded`): no check is asked and nothing is told before the stored plate is taken up. The
opening sets the store's `layoutChecking` when the stored plate has instances; `resume()` tells
the view at once (each instance drawn as its part's mesh arrives: the Layout step syncs the view
on every change of the parts) and then, on the Layout step, joins (which checks), and on any
other step forgets the instances of parts gone and checks the rest. While the instances wait
for their first check (`model().checking`: loaded, instances, `checked.at < 0`, no failure; before
`loaded`, the store's word) the model's status is `{ok: false, checking: true, first: CHECKING}`
("Checking the layout…", drawn with the class `checking`, grey on no ground), the selection
line empty, no message, `holds` null, and the store's `layoutChecking` true, which holds Next
and the tabs past the step with `CHECKING_HELD` ("Layout first: the layout is being checked.";
`whyNotLeave`). A failure that leaves them unchecked (the worker failed as a whole) ends the wait
in its report's words as the status line, and they hold Next. Measured on an aarch64 Linux
machine without a graphics card: 45 to 322 ms from a reload on two real parts, 669 to 698 ms on
all eight. `publish()` writes the model's `holds` and `checking` to the store whatever the step,
so a plate left with no instance holds nothing. A check's answer is taken only about the plate
it was asked of (`stale()` in `runCheck`): one naming a part no longer listed stops as
superseded, the removal that follows in turn checking again; one asked before the plate's
`plateId` changed is asked again. A move whose place or angle is not a finite
number is not taken. Supports are on as
`supportsFor` says (the user's change of `enable_support`, else the profile's override, else the
table's `process_values` for its process). The figures line gives the sizes only, naming no
printer ([What is on the step](#what-is-on-the-step)). An instance's name in the
messages is its part's own name and the slice service's count ("L Bracket #2", counted as the
slice service counts "L_Bracket #2"). The status line counts the problems' messages; instances
beside the plate that Arrange's or a lay-down's message accounts for hold Next as "2 instances do
not fit on the plate.", and one beside the plate that nothing accounts for (a part joining a full
plate, a page opened again) has the wizard's own message "Gusset Plate #3 waits beside the plate:
no spot on the plate is free for it." with Arrange. Beside the plate means wholly to the right of
it and put there by the wizard: `layout.js` keeps the ids Arrange, a lay-down's `settle` and a
joining part's `settle` left beside the plate, and every instance of a page opened again (the
stored plate keeps no such mark, so one the user had dragged there waits beside the plate
until it is moved), and `place` takes an instance out of them unless its footprint's centre
moves less than `IN_PLACE_MM` (0.01 mm: a turn in place with the rotation handle is not a
move), so one the user drags wholly off the right edge has the `OFF_PLATE` message ("crosses
the right edge") like one dragged off any other edge. Arrange's message and a lay-down's
amber one keep the ids they count (`waiting`) and are worked out afresh from those still
beside the plate: dragged one of two away, "Arrange placed 1 of 3 instances; 2 instances do
not fit…" becomes "Arrange placed 1 of 2 instances; 1 instance does not fit…", naming only
the one left, and the message goes when none is left; Arrange's offer and its button stay as
Arrange worked them out. `WAITS_BESIDE` is held back only for an instance a shown message
counts. Two or more pairs too close are one message;
a crossing of several edges names them ("the right and back edges"). Auto-orient arranges the
plate again whenever, once laid, it breaks a rule other than the height, for a selection as for
the whole plate. "Turned Rib #1 and arranged 1 instance." follows Turn it to fit, and "Laid 30
instances the best way and arranged again: every instance now fits." the offer of Arrange's
message, whose second button is Back to Parts, as the mockup has it. The view draws only when
something changed; a press on the handle, a patch, an instance (or the box of its footprint,
through a hole), or empty plate is taken in that order; a double-click on a triangle within 1
degree of a hull patch's direction lays the instance on that patch. While the view moves (a
drag, a turn, the camera turned) on a plate of more than 250,000 triangles, and at rest on one of
more than 250,000 too (`MOVING_TRIANGLES`, `REST_TRIANGLES`: a press on an instance draws two frames
at rest back to back, the selection and then its patches, and at 500,000 at rest those two frames
held the main thread 0.39 to 0.47 s at the start of a drag on the real mix), each instance is drawn as its part's coarse copy (the worker's `coarse`,
`geometry/coarse.js`: the corners gathered into a grid over the part's box, at most the
instance's share of the figure, in powers of two), the selected instances whole at rest; an
instance whose coarse copy has not come at rest waits for it rather than hold the page. Without a
graphics card the view is drawn without antialiasing (`softwareDrawing`). A lost drawing context
is reported as `drawing_context_lost` and the view draws again when the browser gives it back
(three.js's renderer keeps the context restorable and sets itself up again). Each use of the view,
from showing the step to leaving it, is measured for its drawing summary (`beginUse`, `endUse`;
[What the wizard reports about itself](#what-the-wizard-reports-about-itself)). A part's bytes are sent
as a `Blob` by the transport seam: sent as an `ArrayBuffer`, a 7.5 MB upload held the main thread
350 to 560 ms in the browser tests.

Tests: `tests/layout.test.js` without a browser window, on the fake front server, the fakes of
the storage and the real worker's code in the test's thread, on the contract's parts, a made rod,
slab, rib and beam: every problem row with its sentence and button, Turn it to fit, Arrange at 37
degrees, Arrange's partial message and its offer, a lay-down that fits, one moved and one beside,
Auto-orient arranging again, the turning moments of arrival and of Auto-orient, supports turned
on, the messages going on leaving the step, instances following quantities and a part arriving on
the step, the stored layout taken up and an unusable stored instance, Auto-orient, Arrange's offer
and an instance beside the plate with its own message on a page opened again, Arrange's partial
message with no offer, several instances laid down at once (moved and beside), the empty plate,
Auto-orient arranging again for an instance left across an edge, a move that is not a number,
the selection line and its link, the patches found once, a lay-down answered before the worker
returns the faces (the worker's `faces` held by the fake worker's `hold('faces')`: no patches
until it answers, then the patches), a worker that has failed, the rotation handle's geometry
(`wizard/src/turning.js`: `pivotOf`, `turnedAbout`, `placedShape`, `gripOf`, `createSweep`,
driven through `place` and `endDrag` on the real part `elevator-block-carriage.stl`: ten turns of
9° against one of 90°, alone and three together, the pivot, the handle at and after the release,
the outline, the sweep past a whole turn and Shift), and what the layout remembers when the parts
change (Remove all parts, a part removed and added again, with a page opened in between, a quantity
changed, a different part added). `tests/geometry/settle.test.js` and
`tests/geometry/coarse.test.js` for the geometry it added. `tests_browser/test_layout_step.py` in
Chromium on the real clock (the view draws on animation frames, which a paused fake clock never
runs): the view draws and fills roughly the expected part of the view, a drag moves an instance
and its problem shows its message and Arrange fixes it, a click selects and a click on empty plate
clears, the rotation handle on a real part (the pivot fixed, the handle at a steady distance
and on the pointer's line, after the release where it was at the release, the outline unchanged
at the release, the angle the pointer swept), three instances turned about their group's centre,
Shift snapping mid-drag, the instances red during a drag at every telling exactly while the
status line is red and back at once, a patch lays an
instance down with the pointer line, the four keys and Delete, Ctrl+D, Ctrl+Z, Ctrl+Y and
Backspace doing nothing, the help, the seven widths with no sideways scroll and the view square
then 4:3, and a malformed file of the largest size ending in its notification, the main thread's
longest hold reported against 250 ms, never asserted ([How it is tested](#how-it-is-tested)). `tests_browser/test_layout_holds.py`, at 320 and 680 px: the status line
under the toolbar and above the view in the red message's style, the red messages under the
view, and the status line back in green, the same height, once fixed; the view not moving on
the screen through several drags in a row that make a problem, change its words and end it,
the words changing while held; the view not moving when the messages under it go with the
panel scrolled to its end; and an instance laid down with no room holding Next with its red
message. `tests_browser/test_layout_reload.py`, on the real parts (three `inner-spacer.stl`, two
`pulley-v3.stl` laid on their side, one spacer turned 30° and 1 mm from another): after a reload
and after a sign-in trip that land on the Layout step, every stored instance drawn with its lay,
turn and place as before (the view's `placed(id)`) and checked, its red instances, message, red
status line and Next as before; Next and the Preview and Send tabs held and no slice submitted;
a reload with a third part still arriving, the plate checked and drawn meanwhile and the part
joining when it arrives; the page opened on the Parts step, the Layout step opened after; with
the worker's answer to the check held in the page (`HOLD_CHECKS`), the step's "Checking the
layout…", its empty selection line, Next and the Preview and Send tabs held, then the plate
drawn, checked and held as before once released; and Remove all parts while the check is held,
a new part, the Preview tab: no problem of the old plate ever in the store.
`tests/layout.test.js` holds the same opening without a browser window (the modules made before
the opening sets the store, as in the page; the worker's `check` held and worked out when asked):
nothing joined, asked or told before the stored plate is taken up; the wait's model and store,
settled by the answer; the wait ended on another step, for an empty stored plate, for a plate all
beside the plate, for a part whose stored bytes cannot be read, and by a worker that fails; an
answer after Remove all never published, after a reload and with the Layout step left during a
lay's check; and the last part removed on the Parts step clearing the step's problem.
`make -C wizard look-layout-step` writes the mockup's Layout step beside the built one at 320, 480,
520 and 680 px in each state the mockup shows into `docs/orchestration/phase-2/look/wizard-5b/`,
and `make -C wizard measure-layout` the view's frame rate at 150 instances into
`docs/orchestration/phase-2/look/wizard-5b/frame-rate.json` (run directly with a path as its one
argument, `tests_browser/measure_layout.py` writes there instead), on four plates: the real mix,
`hub-150k.stl` and `hex-spacer.stl` arranged, and 150 L's of 16 mm with 4 mm arms that the script
writes and nests by hand in rows of three, 5.5 mm apart between shadows (`nested_status` records
that the status line passes it), with each placement check during the drag timed from the
question to the answer. The view counts a frame only
when something changed, and a turn changes in whole degrees, so a turn that sweeps few degrees
draws few frames: for a turn, read the frame times and the hold, not the frames a second.
`tests_browser/look_layout_turning.py <folder>` writes pictures of the rotation handle before,
during and after a turn of one real part and of three, and of an instance red mid-drag, at 320
and 680 px; `tests_browser/look_layout_nesting.py <folder>` pictures of the contract's corners
nested by hand (passing, and one pair too close), the same after Arrange, and a spacer in a ring's
hole, at 320 and 680 px. The browser tests of nesting: three corners nested 5.5 mm apart passing
and a pair at 4 mm named with its distance, and a spacer in a ring's hole passing at 10 mm clear
and named at 4 mm.

## The geometry, in a worker

**Keeping the page answering.** Nothing holds the browser's main thread for more than
`MAIN_THREAD_HOLD_MS` (250 ms), on any step, with any plate up to the limits, on the machine
without a graphics card. By design the **worker** (`wizard/src/geometry.worker.js`) does
everything that reads or works with the internals of an STL file or a sliced file's paths:
reading a part for drawing; finding the faces a part can lie on; auto-orient; Arrange; the
placement check on a full plate; preparing a sliced file for the Preview step. The main thread
keeps drawing and the user's gestures. Hashing a part uses the browser's own digest, which
needs no worker. Every result arrives a moment after it was asked for, so each job has a "not
yet" state (a row without its picture, an instance selected before its patches appear); a
part's geometry is handed to the main thread as transferable buffers, so it is not copied
twice. The page measures the longest stretch the main thread was held by a heartbeat: a 10 ms
timer on the main thread, the hold being the longest gap between two beats, the gap still open
since the last beat counted too (a hold just before the measuring stops is a hold), for its tests and
its reports ([What the wizard reports about itself](#what-the-wizard-reports-about-itself)).
The browser's long-task timing is not the measure: in the second trial Chromium reported long
tasks of 0.1 to 0.9 s during steps whose answers all came back in under 0.3 s while the
heartbeat never went more than about 15 ms between beats
([the trial's notes](trials/geometry/README.md)).
Open: why Chromium's long-task timing reports those tasks; until it is known, a long-task
figure is reported beside the heartbeat's and never counted against `MAIN_THREAD_HOLD_MS`.

As built: the page starts its one worker through the worker seam (`geometryWorker` in
`wizard/src/seams/worker.js`, a module worker from the page's own built files), and asks it
everything through `createGeometryClient` in `wizard/src/geometry-client.js`: each question one
message with an id, answered by its own reply whatever order the replies come in; a part's bytes
copied to the worker and never transferred, since the page keeps them in the browser's storage and
uploads them; and a worker that fails as a whole (its script cannot load, an error it did not catch)
answers every question waiting, and every later one, with `wizard.layout_failed`, so no question
waits for ever, and sends one `layout_failed` report the first time it fails
([What the wizard reports about itself](#what-the-wizard-reports-about-itself)). The heartbeat is `createHoldMeter` in `wizard/src/hold-meter.js` (`start`, `longest`,
`stop`), on the clock seam's `steadyClock`: the browser's high-resolution clock
(`performance.now()`), which never steps, for the wall clock (`Date.now()`) steps whenever the
machine's time keeping corrects it, and a hold measured across a step is wrong by the step (an
aarch64 Linux machine stepped it back 104 ms every 30 s, which took a one-second hold to 896 ms;
`test_a_second_use_of_the_layout_view_measures_its_figures_afresh` sets the wall clock back during
its hold). The running wizard exports both (`wizard.geometry`, `wizard.holdMeter`).

**A part's picture** on its row is drawn in the worker (`drawPicture` in
`wizard/src/geometry/picture.js`), in software, without a WebGL context of its own, of which a
browser gives a page only a few: the part as modelled, in millimetres, flat shaded in its colour
(`PART_COLOURS`, by its place on the plate), seen as the mockup's pictures are (a camera of 30
degrees from the direction (0.55, −0.7, 0.45), the bounding sphere fitted with a twentieth to spare,
the mockup's sky, ground and two lights, brought down by a fixed exposure of 0.72 so a face lit by
both is near the part's own colour rather than white), each pixel the average of 2 by 2 samples, on
a transparent ground. It is drawn at `PICTURE_CSS_PX` (44) times the screen's density, up to three,
and put on the page as a canvas of class `thumb`, which the mockup's style sheet sizes as
`.part-item .thumb` (`partPicture` in `wizard/src/part-picture.js`). It takes 18 ms for
`hub-150k.stl` on Node; in Chromium, reading a part, drawing its picture and putting it on the page
held the main thread at most 12 ms (the heartbeat's longest gap, the open gap up to the heartbeat's
stop included) for every kept part, `hub-150k.stl` included. Pictures of each kept part, at 88
pixels, are in `docs/orchestration/phase-2/look/wizard-3/`, made again with `make -C wizard
look-parts`, which prints each part's hold.

All of it is written fresh: an implementer may read Orca's source to understand a method,
and no Orca code, comment or constant name enters the repository.

**Reading a part without changing it.** The worker reads a binary STL to draw, measure and lay
it out and never changes its bytes. For an inch part it multiplies the coordinates by 25.4 in
memory only; the slice service alone applies the scale to what is sliced
([Units](../slice/README.md#units)).

### Finding the faces a part can lie on

The method of [the note on hull faces](../docs/research/2026-11-21-lay-on-face-hull-faces.md),
with two rules of PenguinSlicer's own for round parts
([Finding the faces a part can lie on](README.md#finding-the-faces-a-part-can-lie-on);
[decision 49](../docs/mockups/print-wizard/DECISIONS.md#lay-on-face-faces-on-the-hull-version-5),
[decision 61](../docs/mockups/print-wizard/DECISIONS.md#lay-on-face-faces-on-the-hull-version-5)):

1. The part's convex hull (`geometry/hull.js`): quickhull, each face keeping the corners outside
   it, the part's repeated corners dropped first, a corner within `HULL_EPS_MM` of a face on it.
2. Hull triangles joined into flat faces, spreading to neighbours whose normal matches the
   first triangle's (not the neighbour's) within `FACE_JOIN_DEG`; then a face all of whose
   corners lie within `FLAT_GAP_MM` of a larger neighbour's plane, turning from it by less than
   `FLAT_TURN_DEG`, is made part of that neighbour (an exported flat face comes out of the hull
   as a large piece and thin strips a tenth of a degree off, where a fillet's corners sit a
   thousandth of a millimetre above it).
3. Faces dropped under `MIN_FACE_MM2` (5 mm²), with a corner sharper than `SLIVER_DEG`, and all
   but the `MAX_FACES` (254) largest.
4. A face dropped when a hull face it reaches through faces that all turn from it by less than
   `ROUND_SIDE_DEG` (20 degrees) is at least half its size: the facets of a round side, also
   when the facets are unequal or have slivers between them; a flat face beside a chamfer keeps
   its patch. Except that a face of at least `MIN_CONTACT_MM2` that is mostly the part's own
   surface (its triangles within `FLAT_GAP_MM` and `FLAT_TURN_DEG` of it cover at least half
   of it) is not dropped on account of one that mostly bridges a hollow or a step: on
   Elevator Top Inner each side's flat face sits 3 degrees from a hull face of the same size
   bridging down to a smaller lower block, and the rule as first written dropped both.
5. A face dropped (`no_first_layer`) when the part laid on it would rest on no face of its own,
   by the slice service's rule for `slice.rests_on_an_edge` with its figures
   (`restsOnNoFace` in `geometry/first-layer.js`): the part's triangles with every corner within
   `ON_THE_PLATE_MM` (0.001 mm) of the face's plane add up, seen from above, to less than
   `REST_AREA_MM2` (0.01 mm²), and no disc `FIRST_LINE_MM` (0.62 mm) across fits in its section
   half `FIRST_LAYER_MM` (0.3 mm) above the plane. The section is taken as the slice service's
   `first_layer_section` takes it: each triangle crossing that height gives one segment, an
   edge two triangles share cut from the same end so that both give the same point to the last
   bit; the segments are chained end to end through every point where exactly two meet, and
   only a chain that closes, of three segments or more, is a ring of the section. A chain left
   open (a triangle missing near the plate) and one broken where three or four segments meet (a
   triangle doubled) are no part of it, as shapely's `linemerge` followed by `is_ring` has it;
   so a part doubled whole has no section, as the slice service's symmetric difference of two
   equal rings is empty (`first-layer.test.js` doubles and removes each of the L's 20
   triangles in turn, and doubles the L and the rods). Discs are tried touching the rings'
   edge from inside, every 0.02 mm along it. A segment's inside is the side on which a point
   0.00001 mm (`SIDE_MM`) off its middle is inside the section by the even-odd rule, as the
   slice service takes it, never the triangles' winding: the slice service slices a part wound
   inside out, or partly so, with only the warning `slice.part_inside_out`, and the face across
   such a part's hollow is dropped as for the part wound outwards (`first-layer.test.js` turns
   the L inside out, and turns each of its triangles in turn). A segment with the section on
   neither side (two rings along one line, the part's inside both ways) is no edge (the test of
   two boxes along one plane). The even-odd ray runs across the segment, along whichever plate
   direction is nearer its normal, and looks only at the segments of its own row or column,
   each as wide as a segment is long on average and no narrower than 0.0001 mm
   (`RAY_CELL_MM`): on a section of long strips cut finely along their length a ray along the
   strips would meet every segment of the strip, once for each segment (the test of the L cut
   into 600 strips bounds the segments looked at to under 100 for each segment). The figures
   are the default process's first
   layer, since faces are found once for each part whatever the settings. Such a face is a hull
   face across a hollow whose rims meet the plane in edges, not faces: the real Orca refuses the
   part laid there for its empty first layer, and the slice service names it
   ([The faces offered, against the real Orca](#the-faces-offered-against-the-real-orca)). A
   hull face across a hollow whose rims are rounded is kept, as Orca slices it: on the real
   blocks such rims are millimetres across half a layer up.
6. A bounding-box patch for each of the six sides of the part's bounding box with no kept face
   pointing within `BBOX_COVER_DEG` (30 degrees, plus half a degree for rounding) of it; end
   patches included, even where they stand the part too tall (M29). A face dropped at step 5
   covers no side; the patches of this step are not tested by step 5's rule. So a part whose
   hull faces on a side are all dropped at step 5 is offered a bounding-box patch there that
   may rest on edges too: a 12-pointed star prism (radii 50 and 30 mm) loses its 12 side faces
   and is offered `+x`, `-x`, `+y` and `-y` patches on which `restsOnNoFace` holds
   (`tests/geometry/first-layer.test.js`, which also catches a dropped face counted as
   covering a side).

`findFaces` in `geometry/faces.js` gives every joined face with the step that dropped it, and the
patches, each `{kind: 'hull' | 'box', normal, area, outline}` in the part's own coordinates. A
click turns the instance by the shortest rotation that points the chosen face straight down,
keeping its turn about the vertical (`layOnFace` in `geometry/turn.js`); the instance's turn is a
unit quaternion, sent as the contract's `orientation` when it is one of the six axes followed by
whole degrees about the vertical and as `rotation` otherwise (`instanceTurn`). Faces are found once
for each part and turn with it. Each patch is marked with auto-orient's test of whether the part
would stand on it without tipping (`stable`) and how tall it would stand; no patch is dropped for
tipping, because the plate holds a print's first layer whichever way its weight falls, and a
filter tried on the real parts dropped Elevator Top Inner's four flat sides. Still not handled:
a round side of fewer than 18 facets, which bend more than 20 degrees apart, and a part modelled
at an angle to its axes, whose bounding box does not meet its rim square, and a part whose hull
faces on a side all rest on edges (the star prism of step 6), whose bounding-box patches there
rest on edges too and are answered `slice.rests_on_an_edge`; none occurs among the real parts
kept in the repository.

### The faces offered, against the real Orca

The real Orca is the oracle of the faces offered, in a test and never in the product.
`make -C wizard offered-faces` (`wizard/scripts/offered-faces.js`) writes
`contracts/examples/placement/offered-faces/real-parts.json`: the eight real parts of
`contracts/examples/parts/real/`, each named as a plate configuration names a part (`name`,
`sha256`, `units` `"mm"`), and one pose for each patch the worker offers on each, in the order of
its patches. A pose has an `id` (the part's file name and the patch's index), the `patch`
(`index`, `kind`, `side` for a bounding-box patch, `normal`, `area_mm2`), `area_rank` and
`orient_rank` (from 1, by area and by auto-orient's cost), `chosen` (whether auto-orient lays
the part on it), and the `instance` exactly as the plate configuration's phase 2 instance
carries it: the part laid on the patch from as modelled, as a click lays it
(`instanceTurn(layFor(normal), 0)`), at the middle of the default set's plate, (170, 160). The
fast suite fails when the committed file differs from what the code writes
(`tests/geometry/offered-faces.test.js`), so a change to the rules that changes what is offered
changes the file in the same commit.

The slice service reads the file twice ([its details](../slice/README-details.md#the-faces-the-wizard-offers)):
its fast suite checks that no pose is one its rule for `slice.rests_on_an_edge` would name, and
its upstream check slices every pose through its HTTP interface, one instance alone over the
default set with supports off, and requires each to slice. The 56 poses slice in about 75 s
with the pinned Orca. Before step 5 of finding the faces, 60 poses were offered and Orca refused
one: Elevator Block Bottom Inner on a hull face of 2,999 mm² across a pocket. Of the 60, 21 were
hull faces of the three blocks with none of the part's own faces on the plate; 17 of those rest
on rounded rims, are millimetres
across half a layer up and slice, and step 5 keeps them; it drops four, the refused one and
three that Orca slices with a first layer under a line across.

What the oracle cannot show is whether the wizard offers every face a person would want; that
is for a person to judge from the second trial's pictures
([the trial's notes](trials/geometry/README.md)).

### Auto-orient

`autoOrient` in `geometry/orient.js`. Candidates: the patches above, and the part as modelled. A
candidate counts only if it is stable (the centre of mass, dropped straight down, lands inside the
outline of the triangles that touch the plate, those within `CONTACT_GAP_MM` of it) and at least
`MIN_CONTACT_MM2` (25 mm²) touches. The cost, lower being better: the area of downward triangles
within `OVERHANG_DEG` of straight down that do not touch, divided by the area touching (at least
1 mm²), plus `HEIGHT_CHARGE_PER_MM` for each millimetre of height, plus `NO_CONTACT_PENALTY` under
`MIN_CONTACT_MM2`. The part as modelled is kept when its cost is within `AS_MODELLED_MARGIN` of the
best, so that a hub whose two ends were cut a little differently is not turned over. A part with no
candidate (a sphere) stays as modelled. It runs once for each part when the part arrives, finding
the faces on the way, so selecting an instance later only fetches the patches already found.

### Arrange and the placement check

**Arrange** (`arrangePlate` in `geometry/arrange.js`) works on each instance's footprint, as it
lies and as it is turned (held by an outline of at most 32 corners), grown by half
the spacing and `ARRANGE_SLACK_MM` on each side; it never turns one. Whether a spot is free is read
from a map of the printable area less the margin in squares `ARRANGE_CELL_MM` across, each marked
when a grown outline touches it, so two instances whose grown outlines share no square are at least
the spacing apart and an arranged plate always passes the placement check, with up to about a
millimetre more room than the spacing. Two packers run and the better result is kept: a shelf
packer (largest first, each at the first free spot on a `PILE_GRID_MM` grid scanning from the
front-left corner, slid towards that corner a square at a time, the group then centred) and a pile
packer (largest first, every free spot on a `PILE_GRID_MM` grid near the pile, the whole plate when
none is free there, scored by the pile's area, how square it stays and how near the middle, the
best refined at `PILE_REFINE_MM`, the pile centred). Fewer instances left beside the plate wins;
the smaller pile breaks a tie. An instance left beside the plate is put to its right, clear of it.
On a printer with `keep_clear`, a spot is free only where `clearOfCorner` (`geometry/placement.js`)
finds the footprint the margin and `ARRANGE_SLACK_MM` from that area; each scan also tries the last
spot of its rows and columns, where a part nearly as large as the plate has its only clear one;
`turnToFit` tries the area too; and where centring the pile would bring an instance to it, the pile
makes the largest part of that move, in sixteenths each way, that keeps every instance clear.
A curved or L-shaped part takes up its hollow side too, so Arrange never nests; a user nests by
hand, which the placement check passes, and Arrange packing shadows is future work in
[the plan](../docs/plans/penguin-slicer-plan.md). A shadow lies inside its footprint, so
footprints kept the spacing apart hold shadows at least as far apart, and an arranged plate
passes the check on shadows. On the second trial's two plates of 150 instances the shelf packer
won both times.

**The placement check** applies the three rules of the slice service: the margin and the height
on the footprint and its centre exactly as the plate configuration's
[Coordinates](../contracts/plate-configuration.md#coordinates) define them (the convex hull of
the turned part's vertices seen from above, its centre the centre of the turned part's bounding
box), and the spacing between shadows as
[The spacing rule: shadows](../contracts/plate-configuration.md#the-spacing-rule-shadows)
defines them; it runs on every movement of a drag with up to 150 instances. The wizard's check and the
slice service's are kept in agreement by one shared set of plates, some just passing and some
just failing, kept with the contracts and run by both components' tests
([Shared plates for the two placement checks](../slice/README.md#shared-plates-for-the-two-placement-checks)).
Their folder, the form of each plate's file with its `expected` answer, the plates each rule
needs and the agreement asked of the two checks (exactly the expected answer on every plate,
each 0.01 mm from its rule's figure except the two height plates, 0 and 1 mm from it) are fixed in
[Shared plates for the placement checks](../contracts/plate-configuration.md#shared-plates-for-the-placement-checks);
the slice service's builder wrote the set first, before anything else of its phase 2. A
plate the wizard shows green and the slice service refuses is a defect in one of them.

`checkPlate` in `geometry/placement.js` gives the problems in the slice service's order (every
instance across the margin, then every one too tall, then every pair too close, `i < j`), each
`{rule, instances}` with its amounts in millimetres: for `off_plate` the `edges` crossed (`left`,
`right`, `front`, `back`; none when the instance is only too near the area the printer keeps
clear), `reach`, how far past the margin inside each of them, and the footprint's `size`; for
`too_tall` its `height`, the `limit` for it and `raft`, whether a raft is off that limit; for
`too_close` the `distance` (between shadows) and the distance it `need`s. The layout's `checked()`
gives the last check's problems and the bounds it judged, which the plate engine tells Claude from.

**Parts with settings of their own.** The layout's message to the geometry worker names in `by_part`,
by the part's key, only the parts that have changes of their own, each `{supports, lift}`: whether it
has supports, and how far its raft lifts it. `lift` beside them is what the plate's raft lifts the
others. `plateOf` makes of each the part's own spacing and height; between two instances the larger
spacing holds, and Arrange packs the whole plate at the widest any part on it asks for
(`widestSpacing`). A message with no `by_part` is judged as one plate throughout.

`checkPlate` takes `parts`, mapping each
part key to `{points, positions}`: the hull's corners, from which footprints are made, and the
triangles, from which shadows are (`pointsOf(parts)` gives the corners alone, which `arrangePlate`,
`placeNear`, `turnToFit` and `placedOutlines` take). Footprints are kept for each part and turn,
keyed by the part's hull corners as read, and shadows keyed by its triangles as read, never by
the plate configuration's part key (which means nothing beyond one plate configuration: a key
may come to point at another part read under another key, or at a part read again in other
units), so a check never answers from the footprint or shadow of a part the key pointed at
before, and a part forgotten takes both with it. Pairs are compared only when their bounds come
within the spacing, then only when their 32-corner outlines and then their footprints are closer
than the spacing (a shadow lies inside its footprint, which lies inside the 32-corner outline);
only those pairs have their shadows measured. Whether two footprints overlap is decided by
separating axes with both outlines projected on each edge's normal, so that an edge between two
corners a rounding apart, which points any way at all, never sets one outline apart from another
that lies inside it (tests in `tests/geometry/placement.test.js`: such an outline by hand, and a
pulley laid over the middle of an elevator block, the plate the slice service refused on the walk
with the real Orca). Instances are named as the slice service names them (`instanceLabels`).

**Shadows** (`geometry/shadow.js`). No union of triangles is built. The distance between two
shadows that do not meet is the least distance between their *edges*: the projected triangle
edges less every edge with triangles of non-zero projected area on both of its sides (no part of
the outline: every point inside it is inside the shadow), less every edge whose other side the
shadow's triangles cover all along (the edge moved `SIDE_MM`, 1e-5 mm, that way and clipped to
each triangle near it, the pieces joining from end to end), less edges seen as the same segment
from above (the rings of a straight wall). What is left holds the whole outline, and every point
of it is in the shadow, so the least distance between two instances' edges is the distance
between their shadows whenever they do not meet. Shadows that meet with no edge near another are
found by *marks*, one corner of each connected run of edges, tested inside the other shadow's
triangles: if two shadows overlap, some whole run of one lies inside the other. Worked out:
- once for each part (`topologyOf`): its corners with repeats joined, each edge with the third
  corner of every triangle that has it, and whether it is closed and wound one way (every edge
  in exactly two triangles, once each way round);
- once for each part and lie (`layShadow`, about the footprint's centre): the triangles that
  cover the shadow seen from above (for a closed part those facing up alone, which cover it all,
  half the triangles; otherwise every triangle not seen edge on), with a grid of up to
  `TRIANGLE_GRID_MAX` (256) squares a side for the test of a point; the edges; the marks; a
  triangle seen end on from every side is a mark of its own;
- once for each part, lie and angle (`turnedShadow`), the last `ANGLES_KEPT` (16) angles kept:
  the edges turned, in a grid of squares the spacing across.
`shadowDistance` takes the edges of the instance with fewer and, for each, compares only the
other's edges in the squares within the least distance found so far (at first the spacing), each
once, with an exact segment-to-segment distance (0 when they cross); then the marks of each in
the other. It answers the distance when it is under the spacing, else a figure not under it. The
first check that measures a part's shadow in a lie pays for `layShadow`: on Node 194 ms for
`hub-150k.stl`, 43 to 131 ms for the larger real parts, under 15 ms for the smaller; the real
parts keep 447 to 2,861 edges of 4,608 to 39,054 triangles, `hub-150k.stl` 600 of 150,000.
Made-up parts at the triangle limit cost more, once for each lie: a column of 152,800
triangles with uneven walls about 1.5 s, a comb of 13,000 thin teeth (156,000 triangles) 1.0
to 1.9 s (Node, Thu 2026-12-03); every later check 0.1 to 26 ms. Whether a side of an edge is
covered (`sideCovered`) is asked once for all the edges one above another that look the same
from above, which is what keeps the comb's teeth to the figure above; edges of uneven walls are
each different, so for the column each edge is asked on its own. No real part of the repository comes near.
Tests in `tests/geometry/shadow.test.js`: the owner's row of nested L's passing at 5.01 mm and the
pair at 4.99 mm named with its distance, the same at 12 mm with supports on, a part standing on
another's middle (0, either order), a part in a frame's hole and in its solid, an overhang, a part
not closed with a fin seen edge on, an open box, an arranged plate of L's and real parts passing,
and 150 random pairs of closed and open parts in every lie and angle whose named distance is
within 1e-6 mm of the exact definition computed over every pair of projected triangles.

**The worker's messages** (`geometry/messages.js`, run by `geometry.worker.js`; the tests run the
same messages in their own thread): `read` (`key`, `buffer`, `units`; answers the triangles, the
box and the corners for drawing as a transferred `Float32Array`), `faces`, `orient` (with the
contract's fields for the turn), `arrange` and `check` (`plateConfiguration`, `geometry` mapping
each of its part keys to the key a part was read under, `printer` with `min`, `max` and `height`,
and `supports`), `picture` (`key`, `px` a whole number from `MIN_PICTURE_PX` 16 to `MAX_PICTURE_PX`
512, `colour` a whole number `0xrrggbb`; answers `width`, `height` and `pixels`, RGBA not
premultiplied, as a transferred `Uint8ClampedArray`), `forget`, and for the Layout step `settle`
and `fit` (the `check` fields with `index`, one instance of the plate configuration: where it
goes after a lay-down, `{how: 'fits' | 'moved' | 'turned' | 'beside', instance}`, every other
instance where it stands, `fits` when the placement check passes it where it lies (shadows, so a
part nested by hand stays nested) and a spot found as Arrange finds one, on footprints, and the first of a quarter, an eighth and three eighths of a turn that
makes it fit the plate, `{fits, angle}`; `settleInstance`, `placeNear` and `turnToFit` in
`geometry/arrange.js`) and `coarse` (`key`, `maxTriangles`; a coarse copy for drawing, its corners
a transferred `Float32Array`). `check` also answers each instance's footprint `bounds` and
`heights`, and its `shapes`: the coarse outline holding its footprint at the contract's angle 0,
about the footprint's centre, the same at every angle, which `layout.js` turns into the outline
as the instance itself lies at its angle 0 for the rotation handle and the selection's outline. Each answer is `{id, ok: true, result}` or `{id, ok: false, error, fault}`,
the error an error report of the wizard's own and `fault` whose it is (`part`, `page` or `layout`,
by which the worker's client reports it: [What the wizard reports about itself](#what-the-wizard-reports-about-itself)):

| Code | When | `message`; `remedy` |
|---|---|---|
| `wizard.part_not_drawable` | A file the reader cannot read (shorter than the header, cut off or padded, no triangles, over `MAX_PART_BYTES` or `MAX_PART_TRIANGLES`, a coordinate not a number), or a part with no hull (flat, a line, a point) | "PenguinSlicer could not read this part's shape and did not add it."; "Export the part again as a binary STL and add it again." Not retryable; `detail` says what was wrong |
| `wizard.layout_failed` | A message about a part never read, a message the worker does not know, an `arrange` or `check` with an instance the slice service would refuse as `slice.bad_plate_configuration` (`x` or `y` not a finite number, `angle` not a whole number from 0 to 359, both or neither of `orientation` and `rotation`, an orientation not one of the six, a `rotation` not four finite numbers of length 1 within 1e-6, a `ref` naming no part of the plate configuration or a part missing from the message's `geometry`), or the geometry's own code failing | A failure of the service, in the service's words: "Something went wrong inside PenguinSlicer."; "Tell PenguinSlicer developers what you were doing when it happened." Retryable (reloading the page may mend it and loses nothing, since the page keeps the plate in the browser's storage, [What the browser keeps](#what-the-browser-keeps)); `detail` names the fault |

Tests (`wizard/tests/geometry/`, on Node's runner): on the eight real exported parts kept in the
repository and the two made parts, the faces, patches and the way auto-orient lays each, as the
second trial recorded them (less the four hull faces step 5 drops, which the trial offered),
that every flat face of a real part (a hull face of at least
25 mm², at least half of it the part's own surface) has a hull patch, and that the faces step 5
drops are the four the slice service names; the committed poses of
[The faces offered, against the real Orca](#the-faces-offered-against-the-real-orca) are what the
code writes; step 5 on an L across its open corner (dropped), two rods on the face beneath both
(kept), ridges sloping 30 degrees (0.52 mm across half a layer up: dropped) and 20 degrees
(0.82 mm: kept), and those ridges cut flat to 0.012 mm² (kept) and 0.008 mm² (dropped); each step of finding faces
on small solids made in the tests (a box, a cylinder, a hex prism, a wedge, chamfers, a stepped
block, a round side with slivers between its facets, a strip a few thousandths of a millimetre
off a face); the hull checked against every corner of a real part and of random spheres; the
placement check against every shared plate, with the expected answer of each, and in the slice
service's order, with each of the four edges of the margin reached on purpose, two instances too
close front to back in either order, and a part key that comes to point at another part;
laying an instance on a face keeps its turn about the vertical; the sentences of each error
report are the guide's; Arrange never changes an orientation, keeps the spacing with supports on and
off, centres the pile, and leaves beside the plate what does not fit; each of the reader's
refusals and each error report through the worker's messages; a part's picture (its size, its
transparent corners, the part filling it uncut, three shades on a cube's three faces in sight, the
same picture for a part read in inches as in millimetres, and the `picture` message's refusals), in
`tests/geometry/picture.test.js`; the client's questions and replies, a worker failing as a whole,
the picture's size at each density and the heartbeat, in `tests/geometry-client.test.js`, with the
worker run in the test's own thread (`InThreadWorker` in `tests/fakes/worker.js`). In Chromium
(`tests_browser/test_worker.py`), the page's own worker reads `pulley-v3.stl` and `hub-150k.stl` and
draws each picture, and a malformed file of the largest size ends in `wizard.part_not_drawable`,
each with the main thread's longest hold measured by the heartbeat on the real clock and reported
against 250 ms; and `tests_browser/test_layout_step.py` hands the page such a file as a drop does,
which ends in the notification of a part the page cannot draw, its longest hold reported the same
way ([How it is tested](#how-it-is-tested)).

## The Preview step

Entering the step submits the plate; when the slice is done it shows the result
([decision 28](../docs/mockups/print-wizard/DECISIONS.md#preview-step)). Coming back to a plate
already sliced as it stands shows the result without slicing again. A slice goes on without its
page: leaving the step, a refresh, a lost network or a closed lid leave it running, and coming
back with the same plate finds it going or finished (M17;
[decision 29](../docs/mockups/print-wizard/DECISIONS.md#preview-step)). A changed plate (a part
moved, a setting changed) starts a new slice, which replaces that plate's own earlier unfinished
slice. Its look is `#slice-card`, `#preview-errors` and `#preview-result` in the mockup, under
"Preview" in `css/panel.css`.

**A slice cannot be cancelled by hand.** There is no Cancel button on the slicing card, no
state "cancelled by the user", and no request to cancel a slice job. A user who no longer wants
the slice steps back and changes the plate, or leaves it to finish.

### Submitting a plate

The page makes a [plate configuration](../contracts/plate-configuration.md) in its phase 2
form with stage 1's two fields, as [From a profile to a plate configuration](../contracts/plate-configuration.md#from-a-profile-to-a-plate-configuration)
says, and sends it as `POST /api/slices` with the configuration's two ids beside it:

| Field | From |
|---|---|
| `plate_id` | The stored plate's id: a random UUID made when the plate began (a new tab with an empty plate, Remove all parts, a change of group) and kept for as long as the plate lives |
| `submission_id` | A new random UUID each time the page decides to slice: entering the Preview step with a plate not yet sliced as it stands, Slice again, Turn on Supports and slice again, and submitting again by itself after a slice job ended `cancelled` with `cancel_reason` `shutdown` or after the slice service restarted. The same value when it repeats a submission whose answer did not arrive, while the slice service is stopping, and after uploading parts the slice service said were missing |
| `parts` | Each part on the plate under a key of the page's own (*proposed*: `p1`, `p2`…), with its `name`, `sha256` and `units` |
| `instances` | The Layout step: each instance's `ref`, `orientation` or `rotation` ([Laying an instance on a face](#laying-an-instance-on-a-face)), `angle` (whole degrees), `x` and `y` (the footprint's centre on the plate, millimetres) |
| `printer`, `filament`, `process` | The chosen profile's, as worked out for the printer type and nozzle ([The configuration and the table of settings](#the-configuration-and-the-table-of-settings)) |
| `nozzle_flow` | The chosen profile's, when it names one (always, from the configuration's format 2: `high_flow` in stage 1) ([the nozzle's flow](../contracts/plate-configuration.md#the-nozzles-flow-and-the-filaments-changes)) |
| `overrides` | The chosen profile's own `overrides`, with the user's changes on top; a change put back to the profile's value is left out |
| `filament_overrides` | The chosen profile's filament changes, written for the nozzle's flow; left out when there are none. G-Flex PETG is Generic PETG's filament profile with G-Flex's 29 changes, `filament_id` PMPE20 among them, so the sliced file's summary names `filament_id` PMPE20 and the filament profile "Generic PETG" |
| `build_plate` | The build plate chosen, only when it is another than Textured PEI and the table's row lists it ([the contract](../contracts/plate-configuration.md#the-build-plate)) |
| `local_time` | The browser's clock, `YYYYMMDD-HHMM` |
| `config_filament_id`, `config_profile_id` | The configuration's ids of the chosen filament and profile, when it names them; the front server writes them into the slice job's line with the names from the merged configuration and removes them before the plate configuration reaches the slice service ([the submit's ids](../contracts/wizard-front-server.md#the-configuration-format-2-its-history-and-the-catalog)) |

The fields are in the order of the example `slice-submit.json`. The chosen profile is found by
the stored plate's ids first, then by its names (a plate stored before the ids). A profile with
no filament profile or no Orca print settings for the printer type and nozzle makes no plate
configuration (`wizard.plate_not_ready`, below).

The page keeps the slice job's id from the answer, the `submission_id` and the time it
submitted, in the stored plate, with a fingerprint of what it submitted (`fingerprint` in
`wizard/src/plate-configuration.js`: a hash of the plate configuration less its two ids, its
`local_time` and the configuration's two ids, which name the profile and not what is sliced),
by which it knows whether the plate is "already sliced as it stands". `nozzle_flow` and
`filament_overrides` are in the fingerprint, so a plate the page of before sliced, whose plate
configuration had neither, shows as changed after the deploy that brings stage 1 and is sliced
again. Each submission's body is checked against `MAX_PLATE_CONFIGURATION_BYTES`
before it is sent.

| Answer | The page |
|---|---|
| `202` with `slice` (`id`, `plate_id`, `submission_id`, `progress`) | Keeps the id, shows the first report and opens the progress stream. A repeat of an accepted submission answers the same slice job |
| `422` `slice.part_missing` with `where.missing_parts` | Uploads each listed part again from the browser's storage (by its `sha256` and `units`) and submits again with the same `submission_id`, showing nothing. A second `slice.part_missing` for the same submission is handled the same; a third (*proposed*) is shown as a failure and reported as `page_failed`, so that it never loops. An instance whose `ref` names no part (`slice.part_missing` with no `missing_parts`) is a fault of the page, shown as a failure |
| `422` or `400` with a refusal of the plate | The failure, as [When a slice fails](#when-a-slice-fails) says |
| `503` `slice.busy` | [No room to wait](#no-room-to-wait) |
| `503` `slice.stopping` | [While the slice service is stopping](#while-the-slice-service-is-stopping) |
| `429` `front.too_many_requests`, `503` `front.slice_unreachable`, no answer | A quiet retry with the same `submission_id` |

### The slicing card

A ring gauge with the percentage, the stage in words (the report's `stage_label`), the time taken,
a bar, the list of stages with the current one marked, and the line
"Slicing goes on if you step back; change the plate and it starts again."
([decision 30](../docs/mockups/print-wizard/DECISIONS.md#preview-step), departed from: no Cancel
slice, and no time left). The stages, in order with their words, and the rule for a stage the
page does not know, are [the progress report's](../contracts/progress-report.md#a-slice-jobs-reports); the
`fraction` is Orca's own, passed through. The report's `expected_s` is read by nothing: the card
shows no time left, no "finishing" and no "taking longer than the expected", since the slice
service's estimate is right only to within about a factor of two on the plates it was fitted to
and five times over on the 100 spacers (phase 2 review, item 15). The mockup's place for
the time expected (`#slice-expected`, after its `.slice-sep`) holds only the no-news line, in
amber (`.late`), so the mockup's style sheet and ids stay its own; the card's model has `news`
and `stalled` and nothing of the estimate.

| State | The report | What the user sees |
|---|---|---|
| Waiting behind other slices | `queued`, with `ahead` | The ring empty; the stage line "Waiting for the slicer: 2 slices ahead of yours." (or "1 slice ahead of yours."), updated as `ahead` falls; the time waited counting up |
| Waiting while the slice service is stopping | The answer `slice.stopping` | The ring empty; a stage line that the slicer is restarting (*proposed*: "The slicer is restarting; your plate will start when it is back."); the time waited counting up |
| Slicing | `running` | The ring, the percentage, the stage and the time taken ("0:31 elapsed") |
| The front server cannot be reached | A request of the page's has failed for `RETRY_QUIET_S`, or the progress stream counts as failed | The figures stop, and after the time taken, in amber, "no news since 0:41" |
| Reconnected | The first report after that state | One line on the card: "Reconnected at 1:05. The slice kept running; the progress below is up to date." |
| The slice service restarted | `GET /api/slices/<slice>` answers `404` `front.slice_unknown` for a slice job submitted less than `SLICED_FILE_KEEP_S` ago | The ring and the stages back to the start, and the line "This slice began again from the start." (`SLICER_RESTARTED`, which says nothing of what stopped or started inside the service, item 21) when the slice had begun: a `running` report came for it, or its card already said so. A plate still waiting had never started, and a page that came back does not know, so neither card has the line. The page has uploaded the parts again and submitted the plate again by itself, with a new `submission_id` |
| Ended because the slice service was asked to stop | `cancelled`, `cancel_reason` `shutdown` | The same as the row above: the page submits the plate again by itself with a new `submission_id`, and the card starts again, with that line when the slice had begun: a `running` report came for it, its card already said so, or the `cancelled` report's `elapsed_s` is above 0 (a page that came back, or a `running` report the page missed); tested in `tests/slicing.test.js`, the last by a slice seen only `queued` whose cancelled report counts 4 s run |
| Replaced by the same plate's later slice | `cancelled`, `cancel_reason` `replaced` | Nothing: the page already follows the later slice job |

So a slice ends without a result, other than by failing, only by being replaced or by the slice
service being asked to stop; `cancel_reason` `requested` never reaches a page.

### While the slice service is stopping

A submission answered `503` `slice.stopping` started nothing. The slicing card shows the waiting
state above, and the page submits the same plate configuration again by itself, with the same
`submission_id`, at the waits of [Retrying](#retrying), until it is accepted or until
`RETRY_TOTAL_S` (300 s) have passed since the first such answer. This is not the message that the
server is being slow, since the front server answered, so the panel line stays empty; only past
the 300 seconds does it say "The server could not be reached.", with Try again, which resubmits
and starts the 300 seconds afresh.

### No room to wait

A submission answered `503` `slice.busy` (one slice running and four waiting): an amber message in
place of the slicing card, with the slice service's sentence ("The slicer is busy with other
plates."), the wizard's own line "Your plate is unchanged.", and **Slice again**, which submits
with a new `submission_id`. The page does not try again by itself, since a silent queue outside
the slice service's own would hide how busy it is from the person waiting. The message is amber,
since nothing is wrong with the plate.

**Everyone shares the slice service's places.** There is no limit on slice jobs for each user: a
user with several tabs, each with its own plate, may have a slice of each running or waiting, and
one tab's slice job never ends another's, because a slice job is replaced only by a later one with
the same `plate_id`.

### When a slice fails

A failed slice (a refusal of the submission, or a `failed` report with its `error`) is a red
message in place of the slicing card: the report's `message` and `remedy`, with its buttons
([decision 32](../docs/mockups/print-wizard/DECISIONS.md#preview-step)). The wizard's buttons: the
one for the report's `action`, for the actions that have one
([the error report's actions](../contracts/error-report.md#actions)); **Slice again** when the
row says so; and its own Back to Layout, Back to Parts or Back to Settings. The codes below,
which the page acts on by name, are fixed and never renamed
([Codes a user interface acts on](../contracts/error-report.md#codes-a-user-interface-acts-on)).
A failure of the service ([Who writes the sentences of a failure](#who-writes-the-sentences-of-a-failure))
is not in the rows: it has **Slice again** when `retryable` is true and no button when it is
false, no button for its `action`, and no Details (`failureButtons` in `wizard/src/slicing.js`).

| Failure | Codes | The wizard's buttons |
|---|---|---|
| The plate is not acceptable to the slice service although the Layout step passed it (a disagreement between the two placement checks, or a fault of the page) | `slice.placement_off_plate`, `slice.placement_too_tall`, `slice.placement_too_close`, `slice.crosses_edge`, `slice.nothing_on_plate`, `slice.left_off_plate`, `slice.too_many_instances`, `slice.too_many_parts`, `slice.part_too_large` | Back to Layout |
| Empty layers, supports off | `slice.empty_layers`, `action` `enable_supports` | **Turn on Supports and slice again**; Back to Layout. Folded Details |
| Empty layers, supports on (a fault in the part's mesh) | `slice.empty_layers_with_supports` | Back to Parts. Folded Details |
| A profile or setting not accepted | `slice.unknown_printer`, `slice.profiles_not_offered`, `slice.bad_overrides`, `slice.bad_filament_overrides`, `slice.unknown_filament`, `slice.setting_past_printer_limit` (the last three Slice again and Back to Layout until Mon 2026-12-21, when the documentation's review found them unrouted); and the page's own `wizard.plate_not_ready` | Back to Settings |
| Two instances' paths would meet | `slice.orca_too_close` | Back to Layout |
| An instance rests on no face of its own: laid on a bounding-box patch, which step 5 of [Finding the faces a part can lie on](#finding-the-faces-a-part-can-lie-on) does not test; with `initial_layer_line_width` or `initial_layer_print_height` set away from the default process's, which the slice service reads and step 5 does not; on a face within a few hundredths of a millimetre of step 5's threshold, where the wizard's disc sampling and the slice service's polygon offset differ; or on a plate laid out by another page version | `slice.rests_on_an_edge`, `action` `choose_orientation` | Back to Layout |
| Nothing printable | `slice.no_layers`, `slice.print_empty` | Back to Parts |
| Too slow: past the slice service's time limit, 240 seconds as built | `slice.timeout` | **Slice again**; Back to Parts |
| The sliced file would be larger than 50 MB | `slice.output_too_large`; `front.sliced_file_too_large`, in a `failed` report, should one reach the front server | Back to Parts; no Slice again, since the same plate would give the same file |
| Too large: past the most memory the slice service allows one plate | `slice.out_of_memory` | Back to Parts; no Slice again, since the same plate would fail the same way |
| Orca failed with only a general reason | `slice.orca_failed` | **Slice again**; Back to Layout |
| A failure of the service: Orca crashed, stopped or could not start, its sliced file missing, damaged or unsaved, working files unwritable, profiles unreadable, a malformed plate, the slice service's own fault, the front server's or the page's | `slice.bad_plate_configuration`, `slice.profile_unreadable`, `slice.bad_units`, `slice.part_missing` without `missing_parts`, `slice.orca_crashed`, `slice.orca_killed`, `slice.orca_missing`, `slice.orca_unstartable`, `slice.no_output`, `slice.unreadable_output`, `slice.no_gcode`, `slice.output_unwritable`, `slice.scratch_unwritable`, `slice.unexpected`, the front server's of that kind, `wizard.bad_answer`, `wizard.plate_configuration_over_size` | **Slice again** when `retryable` is true; otherwise none |
| A code the wizard does not know | Any other | **Slice again**; Back to Layout |

The sentences are the slice service's ([its list](../slice/README.md#when-things-go-wrong)); for
example, too large reads "This plate is too large to slice.", with no figure of the service's,
and its remedy to remove some instances or the largest part and print them later, or for a single instance to split or simplify
the part. There is no "plate too large" refusal before slicing (fake 9): a plate too heavy to
slice ends as too large or too slow.

**Turn on Supports and slice again** sets `enable_support` to `"1"` (with `support_type`
`tree(auto)`) among the changes and runs the placement check at 12 mm first. A plate that passes
is submitted. One that does not is not: the wizard goes to the Layout step, which says "Not
sliced: with Supports on, instances need 12 mm between them." with the usual messages. Nothing
moves by itself ([decision 57](../docs/mockups/print-wizard/DECISIONS.md#arrange-spacing-version-6)).

**Entering the Preview step on a plate the check holds.** A step tab is held by the store's
`layoutProblem` at the click; a settings change that widens the spacing is checked by the
worker after it (`layout.settingsChanged`), so the click can come first. `enter()` waits on
`ready()` (the Layout step's catching up and its check), and when it would submit, a plate
`layoutProblem` holds is not submitted: `layout.notSliced(NOT_SLICED_LAYOUT)` ("Not sliced: the
layout needs a change first.") and `panel.goTo('layout')` (test: `entering the Preview step on a
plate the Layout step's check holds, found once its check has run, submits nothing and goes to
the Layout step`). A kept slice of the plate as it stands is followed as before.

### Orca's own sentence under Details

On the two empty-layers failures, and nowhere else, the folded Details hold two things: the slice
service's sentence of where to look on the part (its `remedy` carries what to do; the place is in
its sentences), and the report's `orca_sentence`, when present, shown as text after "Orca Slicer: "
("Orca Slicer: Object can't be printed for empty layer between 9.9 and 11.34"). The wizard adds
nothing and never reads `detail`.

Tests: each row reached on purpose from the fake front server, with the buttons listed; an
unknown code as the last row; out of memory and too large a file offer no Slice again; Turn on
Supports on a plate arranged at 5 mm goes to the Layout step with the line and submits nothing,
and on a plate at 12 mm submits with `enable_support` `"1"`; `orca_sentence` shows under Details on
both empty-layers codes and is absent elsewhere even when the fake sends one.

### Submitting, following and failing, as built

`wizard/src/slicing.js` (`createSlicing`) is the behaviour of everything above, from
[Submitting a plate](#submitting-a-plate) to here; `wizard/src/panel/preview-step.js` draws it
into the mockup's `#slice-card` (without `#btn-cancel`), `#preview-errors` and
`#preview-result`; its sentences are in `wizard/src/slicing-sentences.js`.

- **The plate configuration** is `plateConfiguration` in `wizard/src/plate-configuration.js`,
  made from the stored plate (`storage.plate()`: its parts, its instances as the Layout step
  keeps them, its settings with their changes) and the configuration in the store. Its fields
  are in the contract's order; the parts are keyed `p1`, `p2`… in the order of the plate's
  parts, and only those an instance names are sent; a part's name is cut to 200 characters; an
  instance's turn is `instanceTurn`'s, `orientation` when the lay is one of the six, else
  `rotation`. `description` is not sent: the contract lists no such field, and the slice service
  refuses a field it does not list. `tests/plate-configuration.test.js` makes the contract's
  example field for field and gives back the instances of the thirteen shared plates; the
  page's plate configurations of those thirteen plates and of the example were read by the real
  slice service, each as its `expected` says.
- **The fingerprint** (`fingerprint`) is 53 bits of cyrb53 over the plate configuration's JSON
  less `plate_id`, `submission_id` and `local_time` (the time moves each minute); kept with the
  slice in the stored plate's `slice` as `{id, submission_id, fingerprint, submitted_ms}`.
  Entering the step with the fingerprint of the slice in hand changes nothing on the step
  while that slice is slicing or sliced; a plate that failed or found no room to wait is not
  sliced, so entering the step submits it again with a new `submission_id`. With the
  fingerprint of the stored slice on a page that has none in hand, the stored slice is
  followed and nothing is submitted; a stored slice of another fingerprint is never followed.
  Otherwise a new submission. Whether a sliced plate is the plate as it stands is
  [A sliced plate is the plate as it stands](#a-sliced-plate-is-the-plate-as-it-stands).
- **Parts still arriving** are waited for: the page's `ready()` (`main.js`) waits for the Parts
  step's work (`parts.idle()`) before the Layout step's catching up, so that the plate read is
  the plate with every part the user added; meanwhile, when the store counts a part arriving,
  the card shows with its stage line "Waiting for your parts to arrive" (`WAITING_PARTS`) and the
  time waited, over what the step showed, which comes back when the wait ends with nothing
  newer. A part that arrives there joins the plate at once, so the Parts step's "arrived after
  you left" notification is given on the Settings and Send steps only.
- **Before sending,** a plate whose filament or profile the configuration does not hold is the
  wizard's `wizard.plate_not_ready` ("This plate cannot be sliced: its filament or profile is
  not one the configuration offers.", Back to Settings), and a body over
  `MAX_PLATE_CONFIGURATION_BYTES` is `wizard.plate_configuration_over_size`, a failure of the
  service in the service's words, its figures in the detail only, with no button (`retryable`
  false: the page's plates always fit, so the same plate fails the same way); neither is sent.
- **Before any answer** the card shows the first stage, "Waiting for the slicer", with the time
  waited. A running report with no `stage` (the slice service's first after a slice starts)
  marks no stage current and shows no stage line. While waiting (behind others or while the
  slice service stops) the time line reads "0:12 waited"; while slicing "0:31 elapsed", and
  nothing more however near or far past the seconds expected (phase 2 review, item 15). The
  no-news line ("0:41 elapsed · no news since 0:31", in amber) names the card's time at the
  last report, the stage line adds " (last heard)", the ring and the bar stay where they were
  and the ring's layers go out; the time taken goes on counting. "Reconnected at …" shows for
  `RECONNECTED_LINE_S`. The line that the slice began again stays while the card shows.
- **The stopping answer** is sent again at the waits of retrying until accepted; at
  `RETRY_TOTAL_S` the request is parked on the retry board as failing since the first stopping
  answer, which gives the red line with Try again; Try again, or any other request's answer,
  sends it again and starts the 300 seconds afresh.
- **Parts missing** are uploaded again from `storage.partBytes`; a listed part the browser no
  longer holds, or one listed in another form, ends with the `slice.part_missing` report itself
  shown; an upload refused ends with that refusal. A third `slice.part_missing`, and one with
  no `missing_parts`, also send a `page_failed` report.
- **A slice job unknown** (`404` `front.slice_unknown`, on the stream or on asking) submitted
  less than `SLICED_FILE_KEEP_S` ago by the page's clock is the slice service restarted; one
  submitted longer ago has expired, and the page does not slice again by itself: the expired
  message of [A sliced plate that expires](#a-sliced-plate-that-expires), in the wizard's
  sentence, and entering the step again slices, as for any plate not yet sliced.
- **A running report without a number in `elapsed_s`** (which the contract requires) counts the
  time taken from the card's start. A report naming another slice job than the one followed is
  ignored.
- **A part uploaded again** after `slice.part_missing` must be answered with a record naming
  the `sha256` and `units` asked for, as for a first upload: once more when it names others,
  and the second time `wizard.bad_answer`, shown, with a `page_failed` report.
- **The buttons** are `failureButtons(report)`: the action's button (`enable_supports`,
  `slice_again`), then the code's row, the first primary. Turn on Supports and slice again sets
  the Supports quick change to On, waits for the Layout step's check, and with a problem calls
  `layout.notSliced`, whose grey line shows above the Layout step's messages until the user
  leaves that step.
- **Once sliced** (`done`), the step shows the result ([The result](#the-result), "As built").

Tests: `tests/slicing.test.js` reaches every row of the Preview step's tables above, every
code of [When a slice fails](#when-a-slice-fails) with its buttons, Details only on the two
empty-layers codes, the two hours split at 7,199.9 and 7,200 s, the stopping answer's waits and
its red line at 300 s; `tests_browser/test_preview_step.py` draws the card, no room to wait and
a failure in Chromium at 320 px, the sentences as text and the detail never shown;
`make -C wizard look-preview-step` puts each state beside the mockup's at four widths
([the pictures](../docs/orchestration/phase-2/look/wizard-6/index.html)).

### A sliced plate is the plate as it stands

No use of a sliced file ever sees one made from inputs other than the ones the user now has
(phase 2 review, item 22). Every use goes through `slicing.model()`: the result's figures
(`result.preview`), the Send step's card (`result.send`), the layer preview's ghost and file
(`result.ghost`, `result.file`), Download (`result.download`), Send to a printer
(`sending.js`'s `doneSlice`) and the print card's failed print (`printing.js`). `model()` gives
`done` only while the plate as it stands is the plate the sliced file was made of, worked out at
that call (`stands()`): the same `plate_id` (so that Remove all parts, even with the same parts placed
the same, is never the old plate's slice), its stored instances making up its parts' quantities
(`laidOut`), and the same fingerprint of the plate configuration made now from the stored plate
and the configuration in the store. Otherwise it gives `changed`, which every use treats as no
sliced plate. The answer is kept until the stored plate (`storage.revision()`, which moves on
with every change of the plate in memory), the configuration in the store or the slice followed
next changes, so that the many readings of one telling or one draw build and fingerprint the
plate configuration once; a change is seen at the next reading all the same (test: `whether the
sliced plate stands is worked out again only after the stored plate or the configuration
changes`). A change put back makes the plate the sliced plate again, and the same sliced file
is offered again, since its inputs are again the user's.

- **The store's `sliced`,** which holds a tab click past the Preview step, follows the same rule:
  worked out by `plateChanged` (told by the Layout step, the Settings step, the Parts step and
  the store) after every change, and set by `stands()` when a slice ends, so that a slice that
  ends after a change made while it ran never marks the plate sliced.
- **A plate changed under the Preview step** (the configuration read again by the panel's
  `reloadConfiguration()` or when the page becomes visible again, the only changes that step allows) is read again as
  entering the step reads it, and sliced;
  each plate once, so that a plate that cannot be made to stand never loops. **Under the Send
  step** the page goes to the Preview step, which does the same.
- **Every input,** with each way it changes, and every use are tried in
  `tests/invalidation.test.js`; `tests_browser/test_invalidation.py` shows the cases that need a
  real page (a slice that ends after a move on the Layout step, the configuration read again on
  the Send step, a part still arriving). The cases, and what each showed, are in
  [the review's record](../docs/orchestration/phase-2-feedback/records/invalidation-review.md).

### The result

When the progress report is `done`, it carries `sliced_file`, the sliced file's details; a page
that has the slice job's id but not that report asks `GET /api/slices/<slice>/summary`.

| Part | What it shows | Mockup |
|---|---|---|
| Print time and filament | Large: "3 h 12 min", "84 g PETG", from the summary's `print_time_s` and `filament_g`, with the filament's name; shown at once, before the layer preview | [decision 33](../docs/mockups/print-wizard/DECISIONS.md#preview-step) |
| One quiet line | The instances, the layers (`layer_count`) and how long the slice took | [decision 33](../docs/mockups/print-wizard/DECISIONS.md#preview-step) |
| Warnings | The summary's `warnings` and the `part_warnings`' `message`, in amber | |
| The layer preview | A 3D view of the sliced plate with a layer bar at its right; the readout under the view, "134 / 134 · 40.2 mm", one line at 320 px; the bar moves with the arrow keys and reports its layer to a screen reader; two small buttons step one layer down or up; **Reset view**; a "?" icon: "Drag to turn, right-drag to pan, scroll to zoom; drag the bar on the right to go through the layers." | [decision 33](../docs/mockups/print-wizard/DECISIONS.md#preview-step) |
| Next | Goes to the Send step once the plate is sliced | [decision 34](../docs/mockups/print-wizard/DECISIONS.md#preview-step) |

A number the summary gives as `null` is left out of its line rather than shown as a failure. The
Preview step's mouse differs from the Layout step's on purpose: here a left-drag turns the view and
a right-drag slides it, since nothing can be moved.

**As built.** `wizard/src/slicing.js` keeps the sliced file's details in its `done` view
(`model()` gives `{kind: 'done', report, details, slice, body}`, `body` the plate configuration
that was submitted, or made again from the plate as it stands for a followed stored slice); a
`done` report whose `sliced_file` lacks `file` or `summary` makes it ask the summary, whose `410`
`front.sliced_file_expired` is the expired message and whose other refusals are shown as a failure
with the last row's buttons; a `200` whose `sliced_file` lacks `file` or `summary` is
`wizard.bad_answer`, shown the same way, and the plate is not sliced. `wizard/src/result.js` (`createResult`) works out what is drawn, with
the words of `wizard/src/result-sentences.js`; `wizard/src/panel/preview-step.js` draws it into the
mockup's `#preview-result`:

- **Print time and filament** are the mockup's `.stat` boxes: "3 h 12 min" (`hoursMinutes`: whole
  minutes, at least one above none) and "84 g PETG" (the grams rounded, then the stored plate's
  filament name).
- **The quiet line** is "3 instances · 200 layers · sliced in 0:52": the summary's `instances` and
  `layer_count` and the `done` report's `elapsed_s` as m:ss; each left out when it is not a number.
  The mockup's "of 0.3 mm" layer height is not shown: no field the page is given holds it.
- **The warnings** are a list in the panel's amber (`--warn`) under the quiet line
  (`.result-warnings` in `css/wizard.css`), each sentence as text: the summary's `warnings`, then
  the `part_warnings`' `message`s. The first `WARNINGS_SHOWN` (3, *proposed*, in
  `result-sentences.js`) show; the rest are folded in a closed `details` under "8 more warnings"
  (`MORE_WARNINGS`), since Orca warns once for each instance and eleven lines pushed the view below
  the first screen. A list drawn again keeps the fold open when the user opened it.
- **The layer preview** is made by the step through its `createView` option (`createLayerPreview`
  with the frame and clock seams, `startPreviewWorker`, software drawing as the browser says, the
  printer's plate from `printerOf`, and the page's reports) in `#viewer-container`, only when the
  Preview step is in sight with the details in hand; it is kept while the plate stays this sliced
  plate, so that coming back to the step finds it drawn without fetching the file again, and
  destroyed by a new slice, a failure or the expiry. `result.file()` fetches `GET
  /api/slices/<slice>/file` with the page's headers (`expect: 'bytes'`, retried as any request);
  `result.ghost()` gives the plate configuration's instances with each part's corners
  (`geometry.mesh('<sha256>.<units>').positions`) under its key, or `null` when a part's corners
  are not at hand, so that the preview draws without the ghost rather than failing; the first layer
  is timed from the moment the step opened. While the file is fetched and read, the readout's place
  says "Reading the sliced file", with the worker's percentage while it reads the G-code; the
  readout is a polite live region (`aria-live`) for the layer, and is `aria-busy` while the file is
  read, so that a screen reader is not told each percent. The view's opaque canvas is hidden
  (`visibility: hidden`) until its first frame is drawn, so that the view shows its own light
  background (`--canvas-bg`) while the file is read, never a black rectangle.
- **The preview's own failure** (`wizard.preview_unreadable`, `wizard.preview_failed`,
  `wizard.preview_not_drawable`, and a refusal of the file other than as expired) is an amber
  message in place of the view and its row (`.preview-view-message`), since the plate is sliced and
  Next stays on, with **Slice again** for `wizard.preview_unreadable` only, the one a new slice can
  mend (`offersSliceAgain`); the print time, filament and quiet line stay.
- **The readout** is `readout()` of `preview/layer-bar.js` in `#layer-readout`, which never wraps;
  below 480 px of panel the row's gaps narrow to 4 px, the spacer gives way to Reset view's own
  margin and the two small buttons are 24 px wide, so that "4250 / 4250 · 339.9 mm" fits on one
  line at 320 px beside Reset view and the "?" (`css/wizard.css`). While the file is read (the
  readout `aria-busy`), "Reading the sliced file: 37%" is longer than any figure, so below 480 px
  the two small buttons, which can do nothing yet, are hidden and give it their room; the readout
  has `min-width: 0` and is cut with an ellipsis rather than push the row past the panel. The two small buttons
  (`#btn-layer-down`, `#btn-layer-up`, labelled "One layer down" and "One layer up") call
  `stepLayer(∓1)`, **Reset view** `resetView()`; the three are off until the first layer is drawn.
- **The colour key** is the mockup's `#btn-key` and `#pv-key` at the view's top left: four rows,
  a stripe and a name each (`KEY`), closed until asked for, closed again by its icon, a click
  elsewhere or Escape; a press on it never turns the view.
- **The "?"** is the mockup's `#btn-preview-help` with `#preview-help` above it, opened and closed as
  the Layout step's.

Tests: `tests/result.test.js` gives the two figures, the quiet line, the warnings and each figure
left out when `null`, the summary asked when the done report lacks the details and each of its
answers (a `200` without valid details among them), the file fetched with the page's headers and
each of its refusals, Slice again offered for `wizard.preview_unreadable` alone of the preview's
own failures, and the ghost with and without a part's corners; `tests_browser/test_result_send.py`
draws the result in Chromium at 320 px on a real sliced file: the figures, the readout busy while
the file is read, the view drawn with its bar, the readout moved by the two buttons and by the
keys, Reset view, the colour key's four rows, closed by Escape, by its icon and by a click
elsewhere, a press on it never reaching the view, the "?" opening and closing, the canvas hidden
while the file is read and shown once drawn, the readout whole on one line at 320 px with the
longest figures and with the reading words, no sideways scroll after Slice again both while the
new file is read and once its first layer is drawn (`no_sideways_scroll_reading_and_drawn`), the
warnings past three folded, the view found drawn on coming back without a second
fetch, a slice that ends on the Layout step fetching nothing until the Preview step is in sight,
the warnings in amber as text, and a file the preview cannot read in place of the view; `make -C wizard look-result-send` puts each state beside the mockup's at
four widths ([the pictures](../docs/orchestration/phase-2/look/wizard-8/index.html)).

### A sliced plate that expires

The sliced file's details carry `expires_at` and `expires_in_s`; the page counts `expires_in_s` on
its own clock from the moment the answer arrived, and never compares `expires_at` with its own
clock. Both are `null` while a delivery job that uses the sliced file has not ended; from phase 5
the new moment arrives in the delivery job's final report and in `GET /api/printer/mine`. At that
moment, on the Preview and Send steps only, the page shows a grey message in place of the result
on the Preview step and in place of Send on the Send step: "This plate's slice has expired. A
sliced plate is kept for two hours after it is sliced or after its last print ends. Slice it again
to print it; your parts, layout and settings are unchanged.", with **Slice again**, which goes to
the Preview step and submits with a new `submission_id`. The sentence is the wizard's. If a request
is refused first with `410` `front.sliced_file_expired` (the summary, the file, a send), or
`GET /api/slices/<slice>` answers `failed` with that error, the front server's sentence is shown in
the same place with the same button. A notification that says the sliced plate "is still here"
goes at the same moment. The page does not slice again by itself. On another step nothing shows,
and entering the Preview step afterwards slices, as for any plate not yet sliced.

**As built.** `slicing.js` counts `expires_in_s` with one timer on the clock seam, set afresh each
time details arrive (the `done` report, the summary, and the summary Download asks first:
`takeDetails`) and ended when the view leaves `done`; the clock seam cuts a wait longer than a
browser's timer holds (`LONGEST_TIMER_MS`, 2,147,483,647 ms, about 24.8 days, past which a
browser fires a timer at once) into waits it can, each counted from the moment the wait began
(`timerClock`), so that a figure that large expires at its moment and not at once; at its moment the view is `expired` (`model()`
gives `{kind: 'expired', report, what, todo, actions}`), the plate is not sliced and the store's
`expired` is true, whatever step the user is on. The message is drawn as a grey `message` (`info`)
in `#preview-errors` on the Preview step and in `#send-printer` on the Send step, where the panel
hides `#final-action` while `expired` holds; on any other step nothing shows. The wizard's sentence
is `EXPIRED_WHAT` and `EXPIRED_TODO` of `slicing-sentences.js`, the guide's sentence split into what
happened and what to do. The front server's sentence is shown when the summary, the file or the
details Download asks are refused with `410` `front.sliced_file_expired`, when the progress stream
or asking answers `failed` with that error, and when the stream or the asking is refused with it
(which the contract's `/events` and `GET /api/slices/<slice>` never answer, but its table of codes
makes `front.sliced_file_expired` the expired message wherever it comes from); a slice job the
front server no longer knows two hours or more after it was submitted shows the wizard's sentence.
**Slice again** submits on the Preview step and, on the Send step, goes to the Preview step, whose
entering submits the plate (not sliced), so it is submitted once, with a new `submission_id`. At
the moment of expiry the panel drops the notification keyed `STILL_HERE_NOTICE`
(`sliced-plate-still-here`), the key phase 5's notifications that say the sliced plate "is still
here" are to use. The Send step keeps the card of what will be printed under the message.

Tests: on the fake clock, the message replaces the result at exactly `expires_in_s` after the fake
front server's answer arrived, not a second before, whatever the page's wall clock says; it shows
on the Send step in place of Send; on the Layout step nothing shows and the next Preview submits; a
refused Download shows the front server's sentence; "is still here" goes; `expires_in_s` `null`
shows no expiry until a later report gives one. Built: `tests/result.test.js` for each, with a new
slice ending the earlier count, a `failed` report, a stream refused with `410`
`front.sliced_file_expired` and a slice job unknown at two hours each ending in the message, and
Slice again from both steps; `tests/clock.test.js` for a wait longer than a browser's timer holds,
fired at its moment and cancelled between its parts; `tests_browser/test_result_send.py` for the message
at its moment on the Preview and Send steps in Chromium, Slice again slicing, and a Download
refused as expired.

## The layer preview

**What must be achieved** ([The layer preview, as a requirement](README.md#the-layer-preview-as-a-requirement)):
the wizard shows the sliced file's own toolpaths, fetched with `GET /api/slices/<slice>/file` (with
its headers; never stored), and the user inspects them layer by layer, with the appearance below.
The worker reads `Metadata/plate_1.gcode` from the archive ([the sliced file](../contracts/sliced-file.md#contents))
and prepares what is drawn. **The method** is the first trial's method C
([wizard/trials/preview/README.md](trials/preview/README.md), and the
[trial's record](../docs/orchestration/phase-2/records/wizard-1a-trial-preview.md) for its figures and
why; it reads Orca's comments in both their forms, `; FEATURE: ` and `; CHANGE_LAYER` for a Bambu Lab
printer, `;TYPE:` and `;LAYER_CHANGE` for another maker's): every segment a box as wide as its line
and as tall as its layer, its top and its long side
towards the camera drawn, six vertices of its own (instanced drawing is far slower in software
drawing), walls' tops 0.01 mm over the lines that end against them; while moving (turning the view
or dragging the layer bar), every D-th layer of a coarser reading (arcs within 0.1 mm), each box D
layers tall, D the smallest of 1, 2, 4, 8, 16 within 200,000 boxes, no ghost; at rest, the full look
drawn into an image off the screen in pieces of at most 100,000 boxes, each after a fence shows the
one before is drawn, then the ghost as a piece of its own, then copied to the screen; the vertices
and the ghost uploaded 8 MB a frame behind a fence, and uploaded again after a lost drawing context;
a first frame of one box to build the pipelines; a box at most 5.1 mm tall (its height is a byte of
fiftieths of a millimetre), so D is never so large that a box of D layers would be taller.

**The appearance** ([decision 33](../docs/mockups/print-wizard/DECISIONS.md#preview-step)):

- Four fixed colours, one for each group of line types, whatever the filament:

  | Group | Line types | Colour |
  |---|---|---|
  | Walls | Outer and inner walls | Blue `#2b5c9e` |
  | Infill | Sparse and internal solid infill | Orange `#e0912f` |
  | Top and bottom surfaces | Top and bottom surfaces | Green `#2f9e7a` |
  | Supports, brim and raft | Supports, their interface, the brim and the raft, which Orca names as supports | Violet-grey `#9a8fb8` |

  The filament's colour is never used here.
- The **colour key**, a joined box from a small icon at the view's top left: four rows, a stripe
  and a name each, always all four, closed until asked for. No line type can be hidden.
- Each line as wide as the settings' line width at its distance from the camera, never under one
  pixel.
- Walls shaded by the way they face, by darkening only, from the walls' blue facing the light to a
  darker blue facing away, never toward another group's colour.
- The current layer drawn over the layers below, unshaded, at least two pixels wide.
- Above it each instance a ghost, a faint grey, mostly transparent shape cut at the current layer;
  gone when every layer is shown.
- No combs and no show-through at any viewing angle, edge-on and zoomed in included, for the view
  at rest. While the view is moving a simpler look is allowed, the four colours kept; the full look
  returns when it comes to rest.

**The four requirements beyond the look:**

1. At least `FPS_GRAPHICS_CARD` (30) frames a second in Chrome on the machine with a graphics card
   and `FPS_SOFTWARE` (10) on the one without, while the view is turned or the layer bar dragged, on
   a 14.1 MB sliced file and on a plate at the 150-instance limit.
2. Every 3D view (the parts' pictures, the Layout view, the layer preview) draws again after the
   browser loses its 3D drawing context, without a reload.
3. No combs and no show-through, at rest.
4. Proof by test renders of real sliced files (several plates, supports on and off, several layer
   counts, several viewing angles including edge-on and zoomed in), looked at one by one by a
   person when the preview is first built and whenever its drawing code changes.

The first layer is drawn within `FIRST_LAYER_S` (5 s) of opening the Preview step on a sliced
plate, with the print time and filament shown at once; the page stays under `PAGE_MEMORY_MB` with
the preview of a 14.1 MB sliced file open at the largest plate.

The sizes: the heaviest plate the Popcorn Penguins print has about a million lines of printer
instructions in an 8.8 MB sliced file; twelve of the robot's largest block give 10.8 MB, 14.1 MB
with supports on; 150 instances are allowed; a sliced file is at most 50 MB. Known: the flat-strip
method took 4 to 21 seconds a frame without a graphics card (4.2 s for 152,101 segments; 10 to 21 s
for some 400,000), which made Chrome lose every 3D view on the page; with a graphics card it was
fast but showed combs and show-through.

Tried first in phase 2 ([The risks to try first in phase 2](README.md#the-risks-to-try-first-in-phase-2)),
as [How the trials and measurements are run](#how-the-trials-and-measurements-are-run) says: method C
reaches 10 frames a second typical (10 to 20 measured) and no hold over 250 ms (113 to 198 ms) on the
three plates without a graphics card, with the required look at rest, the ghost included, as read from
the screen; the margin on a busy machine is thin (the trial's record). The owner's part (the renders,
and Chrome on the Mac) is still open.

Tests: a lost 3D context in each view, caused on purpose, draws again without a reload, twice in
one page; the layer bar by arrow keys and its screen-reader layer; the colour key always has four
rows; the readout is in millimetres; by Playwright in Chrome's engine on real sliced files, the
preview draws something and not a blank or an error, fills roughly the expected part of the view,
shows the four colours, changes when the layer bar or the view moves, and draws again after the
context is lost, any comparison with a kept picture with a wide tolerance; the same for the Layout
view.

**As built, the view.** The layer preview is the page's own view, `createLayerPreview(element,
options)` in `wizard/src/panel/layer-preview.js`, which the Preview step's result places in the
mockup's `#viewer-container` (a `.gl-view`); the result's card, the readout and its two buttons,
**Reset view**, the "?" and the colour key are the Preview step's, around it. The view puts its
canvas (`.gl-canvas`) first in the element and the mockup's layer bar (`#layer-slider.layer-slider`
with its `.ls-track`, `#ls-fill.ls-fill` and `#ls-thumb.ls-thumb` holding `#ls-label`,
`role="slider"`; the mockup's ids, so the page holds one view) after it, hidden until a file is
drawn and again after a failure. Out of sight (its element without an `offsetParent`: another
step shows) it draws nothing and asks for no frame, as the Layout view does; what it had left to
draw waits, and its `ResizeObserver` asks for a frame again when it is shown. (Found by the batch
printer-fixes-wizard: behind the Send step it asked for a frame every frame, and the drawing work
of each piled up on the graphics side.)
Its options: `frames` (the frame seam), `clock` (the clock seam's `steadyClock`, for its own heartbeat of
`hold-meter.js`), `startWorker` (`startPreviewWorker` of `wizard/src/seams/preview-worker.js`),
`printer` (`{min: [x, y], max: [x, y]}`, the plate drawn under the toolpaths; 0 to 340 by 0 to 320
when left out), `software` (whether the browser draws 3D in software: then a pixel ratio of 1, else
the screen's of the moment up to 2, followed at each zoom or move to another screen as the Layout
view's is, [The Layout step](#the-layout-step)), `report(what, {detail})` (the page's reports about itself:
`drawing_context_lost` at each lost context, `page_failed` once for a file that cannot be read or
drawn), `onFailure(error)` (a failure after `show` has resolved to `{ok: true}`, as an error
report: the drawing failing on a later frame, or when built again after a lost context; the view
then draws nothing more and hides its bar until the next `show`), `onProgress({stage, fraction})` (`unpacking`, `reading` with how far through the G-code,
`preparing`; `fraction` `null` where it cannot be known) and `onLayer({index, layers, z})` (each
change of layer, for the readout: `readout(index, layers, z)` of `wizard/src/preview/layer-bar.js`
gives "134 / 134 · 40.2 mm"). Its methods: `show(bytes, plate, {since})` draws the sliced file
`bytes` (an `ArrayBuffer`, kept by the caller, never stored), with the ghost of `plate`
(`{instances, meshes}`: the plate configuration's instances and each part's corners for drawing
under the key its instances name, as `geometry.mesh(key).positions` gives them; `null` for no
ghost), the first layer timed from `since` (the moment the Preview step opened, on the frame seam's
clock; the call itself when left out); it resolves once the first layer is drawn, to `{ok: true,
layers}`, or to `{ok: false, error}` with an error report, or to `{ok: false, stopped: true}` when a
later `show` or `destroy` came first, which also stops the worker. `layer()` gives `{index, layers,
z}`; `setLayer(index)` and `stepLayer(±1)` move the bar (the two small buttons); `resetView()` puts
the camera back on the instances; `summary()` gives the fields of the drawing summary the view
knows (`view`, `fps_typical`, `fps_worst`, `first_layer_ms`, `longest_hold_ms`, `instances`,
`sliced_file_bytes`, `sliced_file_lines`), to which the reports module adds the machine's
([What the wizard reports about itself](#what-the-wizard-reports-about-itself); `fps_typical` and
`fps_worst` are `null` while the view has not moved, and the front server refuses a summary without
them, so none is sent for such a use); `beginUse(opened)` begins a new use of a view already drawn,
its figures measured afresh; `endUse()` ends a use once its summary is read, stopping the heartbeat
until the next `beginUse`; `destroy()` stops everything and removes the canvas and the bar. For the tests, the renders and
the measurements it also has `look({ghost})` (the pixels of the full look, read on the frame that
puts it on the screen), `untilRest()`, `setView(name)` with the fixed angles of `views`,
`showMoving()` and `stillAgain()`, `drive(kind, steps)` (the first trial's paths, `turn` and
`layers`, a step a frame), `state()`, `decimate()`, `groups()`, `orbitCentre()` (the centre the
last turn of the view picked) and `toScreen([x, y, z])` (where a point is on the canvas, in CSS
pixels). A turn of the view pivots about its orbit centre, as
[The orbit centre](#the-orbit-centre) says; the sliced model is picked there by its instances'
boxes (the ghost's `bounds`), each cut at the layer shown, never by its toolpaths.

**As built, the reading.** A worker of its own for each sliced file (`wizard/src/preview.worker.js`,
started through the seam and stopped once it has answered, which gives back its memory; its one
message is `prepare` of `wizard/src/preview/reading.js`, run in the tests' own thread by
`tests/fakes/preview-worker.js`) reads the archive (`preview/gcode.js`, inflated by the browser's
own `DecompressionStream`), reads the G-code twice (the full reading, arcs within 0.02 mm and runs
merged within 0.01 mm, and the coarser one for the look while moving, 0.1 and 0.05 mm), makes the
boxes (`preview/boxes.js`, `MOVING_BUDGET` 200,000, `MAX_BOX_MM` 5.1) and places the ghost
(`preview/ghost.js`, by the plate configuration's one transform, `orientation` or `rotation` alike),
and transfers every buffer to the page. An arc of a damaged file is cut into at most 4,096 chords.
The bytes and the parts' corners are copied to the worker, never transferred. The drawing is
`preview/drawing.js` on WebGL 2 directly, three.js giving only the camera and its controls
(`PIECE` 100,000 boxes, `UPLOAD_BYTES` 8 MB); the frame rate of the summary is
`preview/frame-stats.js`. A lost drawing context draws again from the prepared data the view keeps,
the ghost included. A drawing gives back every buffer, vertex array, framebuffer, renderbuffer,
program, shader and fence it made at once (`dispose()`), when a new `show` starts, on a failure, on
`destroy` and when it fails while being built, so that a second show never holds two drawings'
graphics memory until garbage collection.

**The preview's failures,** the wizard's own, in `wizard/src/preview/preview-errors.js`:

| Code | When | Message | Remedy | Retryable |
|---|---|---|---|---|
| `wizard.preview_unreadable` | The sliced file is not a zip archive, has no `Metadata/plate_1.gcode`, cannot be inflated, has no layers, has layers but no extrusion to draw, has a layer taller than a box can be, or has a `; Z_HEIGHT:` that is not a number of millimetres from 0 up or a `; LAYER_HEIGHT:` that is not one above 0 (the detail names the line) | The service's words: Something went wrong inside PenguinSlicer. | Tell PenguinSlicer developers what you were doing when it happened. | yes: a new slice may mend it, so the message offers Slice again; the sliced file can still be downloaded |
| `wizard.preview_failed` | The preview's worker fails as a whole, or the drawing code fails, or the page gives an instance no part's corners: a fault of the page's own | The service's words, as above | As above | yes: reloading the page may mend it |
| `wizard.preview_not_drawable` | The browser gives no WebGL 2 context | This browser cannot draw the layer preview: its 3D drawing is turned off or missing. | Turn on hardware acceleration in the browser's settings, or use a current Chrome; the sliced file can still be downloaded on the Send step. | no |

Each is also reported once as `page_failed`, with its code and detail. Tests: on Node, the reading
on the two small real sliced files of `wizard/tests/sliced/` (made by Orca 2.4.2 through the slice
service, with their plate configurations, listed with their hashes in
[their README](tests/sliced/README.md)) and on G-code made in the test, every code above produced
on purpose, the progress, the worker stopped once it has answered or when no longer wanted; in
Chromium (`tests_browser/test_layer_preview.py`), the coarse checks of the first trial on those
files, the show answered on a frame that drew toolpaths, the ghost and its absence at the top
layer, two lost contexts in one page each reported, the bar by keys and by a drag (the look while
moving from the press until the release), the summary, the first layer timed from the caller's
`since`, a file that is not a sliced file (reported once), the drawing made to fail on purpose
while it is built, after the first layer and when built again after a lost context (one
`page_failed`, no bar, the last two told through `onFailure`), a later `show` and `destroy`
stopping the earlier one and its worker at once, every graphics object of a drawing given back by
a new `show` and by `destroy`, and the walls' sides only ever darker than their blue. Two rules of
the look are guarded by the test renders alone: the current layer at least two pixels wide and
unshaded.

## The Send step

One decision: send this sliced plate to the printer now, or download it. Its look is `#send-live`,
`#send-printer`, `#send-summary`, `#send-errors` and `#final-action` in the mockup, under "Send" in
`css/panel.css`.

**Phase 2** builds the step with less on it, under its name Send, so that the five steps never
change their names or order: the card of what will be printed with the instances by part, the
print time and the grams, and no printer's name; no plate-clear line and no caret; one button,
**Download the sliced file**; no printer-status icon and no message about pairing.

| Part | What it shows | Mockup |
|---|---|---|
| What will be printed | A card: from phase 5 the printer by name; the instances by part ("16 on one plate", then "8 × Gusset Plate", "4 × L Bracket"…), the print time and the grams. The printer's state is not repeated here | [decision 35](../docs/mockups/print-wizard/DECISIONS.md#send-step) |
| The plate-clear line (phase 5, a printer paired) | The last message above the button, in the step's one style of message: "Check that the plate is clear and PETG is loaded." in bold, then "Send starts the print at once." | [decision 35](../docs/mockups/print-wizard/DECISIONS.md#send-step), departed from (the owner's testing, Sat 2026-12-05) |
| The Send button (phase 5) | A wide blue button, "Send to Shop H2S", with a caret whose menu offers **Download the sliced file**. Choosing from the menu changes what the button does; it does not act; the menu's send item has the button's label. Send sends at once, with no confirmation. By keyboard, Enter on the caret opens the menu on its first item, arrow keys move, Escape closes. Back keeps its width | [decision 36](../docs/mockups/print-wizard/DECISIONS.md#send-step), M23 |
| Download | Saves the sliced file to the user's computer, by a plain link to `GET /api/slices/<slice>/file?group=<id>`, so that the browser saves it without the page holding it, under the name of the details' `file`; leaves a notification naming the plate in words and the file's true size (`size_bytes`) | [decision 36](../docs/mockups/print-wizard/DECISIONS.md#send-step), fake 11 |
| No printer paired (phase 5) | Nothing names a printer: no printer's name on the card, no plate-clear line, the button Download the sliced file with no caret, beside the message of [When Send is not offered](#when-send-is-not-offered) | [decision 42](../docs/mockups/print-wizard/DECISIONS.md#send-step), departed from |

A Download refused because the sliced file expired is shown as
[A sliced plate that expires](#a-sliced-plate-that-expires) says: the page asks the details first
(*proposed*), so that the refusal reaches the page rather than the browser's download.

Tests: in phase 2 the step has the card, the one button and nothing that names a printer; Download
fetches with the current group in the query and shows the notification with the true size; an
expired file shows the expired message in place of the button.

**As built, phase 2.** `wizard/src/panel/send-step.js` (`createSendStep`) draws the step into the
mockup's `#send-live` (empty until phase 5), `#send-printer`, `#send-summary` and `#send-errors`,
and the footer's `#btn-do`, "Download the sliced file", alone in `#final-action` with no caret
(`index.html`):

- **The card** is the mockup's `.card` with its `dl.send-sum`, without the Printer row: Instances,
  "2 on one plate" large, then a list of each part's instances in the order of the plate
  configuration's parts ("2 × Bracket", or the name alone for one); Print time, large; Filament,
  "16 g" large then " of PETG", the stored plate's filament name. The count is the submitted plate
  configuration's instances; a figure the summary gives as `null` leaves its row out. The card
  stays under the expired message.
- **Download** (`result.download()`) asks `GET /api/slices/<slice>/summary` first (the
  *proposed* of the table above, settled so): `410` `front.sliced_file_expired` is the expired
  message in place of Send, with the front server's sentence; any other refusal, and a `200` whose
  `sliced_file` lacks `file` or `summary` (`wizard.bad_answer`), is a red message in `#send-errors`
  with its own sentences, the button kept, until the plate changes (the view leaves this sliced
  plate's `done`: a changed plate reaches the Send step only through a new slice). Details that
  arrive count the expiry afresh. Then the browser saves `api.link('/api/slices/<slice>/file')`
  (`?group=<id>`) under the details' `file`, through the download seam `wizard/src/seams/download.js`
  (`saveLink`: a hidden link with `download`, clicked), so that the page never holds the file, and
  the panel's notification says "Downloaded the sliced file of 2 instances (1.8 MB)." (`DOWNLOADED`;
  the size by `fileSize`, the one rule for sizes ([Sizes](#sizes)), so a file at the 50 MB cap
  reads "50 MB" as `slice.output_too_large` and `front.sliced_file_too_large` give the cap; a
  `size_bytes` that is not a whole number from 0 up is left out, as `null` is, with
  `DOWNLOADED_NO_SIZE`). Details that arrive once the view is no longer this sliced
  plate's `done` (it expired, or a new slice ended) are set aside: `{ok: false}`, nothing saved,
  no notification, nothing taken. While one is under way `#btn-do` is `aria-busy="true"`, with
  the progress pointer and opacity 0.75 (`css/wizard.css`, designed here: the mockup draws no
  busy button), and a press does nothing. `result.file()` sets aside a file that arrives after
  the same change in the same way (`{ok: false, stopped: true}`), and `slicing.expire(report,
  slice)` acts only on the sliced plate it names.
- The panel shows `#final-action` on this step, off until the plate is sliced and hidden while the
  expired message shows (`panel.js`).

Tests: `tests/result.test.js` gives the card's figures, Download's order (the details, then the link
with the group, then the notification with the true size), its refusal as expired and otherwise,
a `200` without valid details, details held until the plate has expired or a new slice has ended
(nothing saved, no notification, the view unchanged), the file for the preview held across an
expiry, a refusal as expired naming another sliced plate, a size below 0 left out, and nothing
done with no sliced plate;
`tests_browser/test_result_send.py` draws the step at 320 px with the card, the one button, no
caret, no plate-clear line and no word naming a printer or pairing, saves the real sliced file by
Chromium's download with its name and the group in its address, shows the notification, the two
refusals and a `200` without valid details as red messages with nothing saved, a second press while
the summary is held doing nothing (one summary, one save, one notification) and the button busy
until the summary is in, and a refused
Download's message gone once a changed plate is sliced.

**As built, phase 5** (items 4 and 5 of [phase 5](#phase-5-the-real-printer)).
`wizard/src/sending.js` works out the printer's part of the step and sends; `send-step.js` draws it.
With no printer the page can show (`printerStatus` null or `offered` false, or its `printer` null)
the step is exactly phase 2's above, and Download is phase 2's in every state.

- **`sendView(printerStatus, {now, group, filament, offsetMin})`** gives `kind`: `none` (phase 2's
  step), `unpaired`, `ready` (`free` and `failed`: the plate-clear line, the mockup's `.clear-plate`,
  "Check that the plate is clear" in bold, then " and PETG is loaded. Send starts the print at once.",
  the filament the stored plate's), `waiting` (`not_heard_from`: the line, a `p.hint`), `offline`,
  `unreachable`, `not_understood` (the amber messages, each with the action Download the sliced
  file), `busy` (a `current` that is not the user's, whatever the `state`: the print's rows win;
  and the user's own other plate, below), `mine` (`current.sender.you`: the button off and
  following the stage, "Sending…" for `sending` and `starting`, "Preparing…" for `preparing`
  (and an older front server's `heating`), "Waiting for a
  person…", else "Printing…") and `held` (a print's state
  with no `current`, which the contract never sends: Send off, nothing shown). The offline minutes
  count on from the answer as the details' do, and say "at least" with `silent_at_least` true.
- **The user's own other plate** (*proposed*, settled by the batch printer-fixes-wizard): a
  `current` with `sender.you` is another plate's, sent from another tab or browser, by
  `printing.elsewhere(delivery)`, `sendView`'s option `elsewhere`, which makes it `busy`. It is
  never so for a delivery job this page has followed (also once it has
  ended, until the status says so), nor while a `202` of this page's whose `delivery` it could
  not read awaits `GET /api/printer/mine` (`awaiting`). A delivery job that `live` of
  `GET /api/printer/mine` named is another plate's when its `slice` is not the sliced plate's
  (`liveSlices`). Any other is another plate's once `GET /api/printer/mine` has answered
  (`opened`): at the opening after the coming back has run (`printing.start()`,
  which follows any live print of this page's plate). While it has not answered (before the opening has run
  or after a refusal), the print stays `mine`, since it may be
  this page's own. Once the opening has run, each status that names a print of the user's that
  the page cannot place (not followed here, with `opened` false or a `202` awaiting) asks
  `GET /api/printer/mine` again, one ask in flight at a time (`settle`, `unplaced`): so a change
  of group, a change and back before the answer, and a refusal (at the opening, after a change,
  or after a `202`) are settled by the next answer, at most one status (10 s) later, and a print
  with nothing to place asks nothing. An answer asked before a change of group (counted by
  `epoch`, so a change and back is still a change) settles nothing and names nothing in
  `liveSlices`, and the answer asked for an earlier `202` never ends a later one's wait. The
  opening's answer, when the group changed while it was asked, is the other group's: neither its
  last print nor its live delivery job is taken, and the new group's is asked. Its print card
  says "…, sent by you", with the figures and "Send comes back when the printer is free; nothing
  queues." as for another user's plate.
- **The card of a print the page does not follow** (PR-10, in place of the busy card): the print
  card drawn from `current` ([When Send is not offered](#when-send-is-not-offered)), under it in
  `#send-printer` only the line "Send comes back when the printer is free; nothing queues."
  (`view.line`).
- **No printer paired** (phase 2 review, item 17): the amber message, its `.what` "Sliced file
  cannot be sent directly to printer." (`NO_PRINTER_WHAT`) and its `.todo` one link, the whole
  sentence "Follow these instructions to pair a printer with PenguinSlicer." (`NO_PRINTER_LINK`;
  the owner's "Penguin Slicer" written as the product's one name), an `<a>` to
  `DOCS_LINKS.pairPrinter` (`wizard/src/docs-links.js`, `/docs/set-up-a-printer`) with
  `target="_blank"` and `rel="noopener"`, styled by the mockup's `.msg .todo a`. The whole
  sentence is the link, not "these instructions" alone, so its name read aloud says where it
  leads and it is a large target at 320 px. Nothing names the group, Orca Slicer or Bambu Studio.
  No action button in the message, since the footer's button, right under it, is Download the
  sliced file with no caret. Pairing itself stays in the printer details, reached from the
  printer-status icon on every step ([Pairing a printer](#pairing-a-printer)); the page of
  instructions says so.
- **The button** (`model().button`): with a printer paired, "Send to Shop H2S" and the mockup's
  `#btn-do-caret` and `#do-menu` (built by `send-step.js` and put in `#final-action` only then,
  so that phase 2's step has no caret), its items "Send to Shop H2S" and "Download the sliced
  file". Choosing an item changes `action` and the button's words, never acts, and puts the focus
  on the button. When "Send to <name>" does not fit the button (its `scrollWidth` beyond its
  `clientWidth`: "Send to Bambu Lab printer" at 320 px), `send-step.js` writes `T.SEND`, "Send",
  in its place, with the whole label as the button's `aria-label` (set only while it is
  shortened; a label that fits is its own accessible name), and measures again whenever
  `#final-action` changes width (a `ResizeObserver`), so a widened panel shows the whole label
  again; the menu's item keeps the whole label, and Download is never shortened (*proposed*). By keyboard, Enter or Space on the caret opens the menu on its first item, the
  arrow keys move round it, Escape closes it with the focus back on the caret; a click elsewhere,
  or Escape with the focus still on the caret, closes it. Send is off unless the view is `ready`,
  while a send waits for its answer (`aria-busy`), during a rate limit's wait and from a send's
  `202` until the printer's status next answers ("Sending…"); Download chosen from the menu is on
  whenever the plate is sliced. The panel turns `#btn-do` on with the sliced plate at each change of
  the store; the step puts its own state back after it.
- **Send** (`sending.send()`) is `POST /api/printer/deliveries` with `{"slice"}`, with
  `onAttempt` counting its attempts. While it waits for its answer (`busy`) the button keeps its
  words, off, and the plate-clear line stays. `202`: `sent` is kept, the button says "Sending…", the
  plate-clear line goes (Send has been pressed, so its check is past) and a press of Send sends
  nothing, until the status's next answer, after which the line and Send come back only if the
  view is `ready` again; the status is asked at once (`printerStatus.refresh()`), after whose answer the view decides; a
  `202` arriving once the plate is no longer this sliced plate keeps nothing. From item 6 the
  delivery job is handed to `printing.js`, and while it is followed and has not ended the button
  follows its stage and the line stays hidden (`model().following`), whatever the status says
  ([After Send](#after-send), "As built"). `409`
  `delivery.job_in_flight` to a send made more than once (its first answer lost) asks
  `GET /api/printer/mine` and takes `live` as the `202` when its `slice` is this one. `404`
  `front.slice_unknown` and `410` `front.sliced_file_expired` are `slicing.expire(report, slice)`:
  the expired message, in the refusal's sentences, with Slice again, in place of Send. Every other
  `409` of a `delivery.*` code (the table's nine and any the page does not know) is the refusal,
  a warn message in printer delivery's sentences at the top of `#send-printer`, above what the
  printer's status shows; it goes when the user presses Send again, when the plate is no longer
  this sliced plate, when the configuration in use changes, and once a status answer shows the printer
  able to take a plate (`ready`) after one that showed it unable, so that it never vanishes under
  the busy printer's card it explains. `429` `delivery.rate_limited` is a red message in `#send-errors`, Send
  off for its `Retry-After` (`retryAfterS`, or `PAIRING_RATE_LIMIT_FALLBACK_S`), then both gone;
  the limit is the user's, so the red message stays with Send's wait across a new sliced plate and
  a change of the configuration in use, and never goes before it.
  `front.sliced_file_not_ready` and any other code are a red message in `#send-errors`, the button
  kept. After every refusal the status is asked at once; nothing is sent again by itself.
- The printer's part of the step is drawn afresh only when what it says changes, so that no button
  is replaced under the pointer at each answer of `GET /api/printer`.

Tests: `tests/sending.test.js` (every `kind` of `sendView` from the example files, the line beside a
busy printer, the user's own other plate at each stage, the button and its menu, Send and each answer: `202`, a second
press while the send waits for its answer and another between its `202` and the status's answer, the nine refusals each asking the status at once and never sent again, the refusal that
stands beside a busy printer's card and the one that goes once the printer can take a plate, the repeat
after a lost answer both ways, the slice unknown and expired, a fault of the page, the rate
limit's wait on the fake clock, a late `202`) and `tests_browser/test_send_printer.py` in Chromium
(the card's printer row, the plate-clear line, the split button, the menu by pointer and by
keyboard, Send's request and the button following the user's plate, the plate-clear line kept
while the send waits for its answer, gone while "Sending…" shows (also after a `202` whose delivery
job the page cannot read, so that no print card follows it) and back once the status shows the
printer free, the print card of a busy printer's print with its line, Cancel sending from a user
who did not send the print, the three amber
messages each downloading, the line, no printer paired naming none, a refusal beside a busy printer's card,
expired in place of Send, the rate limit's wait, Send alone when its label does not fit and the
whole label again once the panel widens, and no sideways scroll at 320, 480, 520 and 680
px). `make -C wizard look-pairing-send` writes the step beside the mockup's in its five printer
states and the caret's menu, and the screens the mockup never drew, at the four widths, into
`docs/orchestration/printer/look/wizard-p2-pairing-send/`.

**As built, the nozzle and Print from** (items 15 and 16 of
[By phase](#phase-5-the-real-printer), PR-13 and PR-14 of
[printer delivery after the first prints](../docs/plans/2026-12-04-printer-after-first-prints-plan.md)).
The rules are the relay's; the page shows its verdict and decides nothing.

- **Asking for the plate.** `createPrinterStatus` takes `plateSlice()` (`main.js`: the done slice
  job's id while the store's `step` is `send`, else null) and asks `GET /api/printer?slice=<id>`
  with it; the answer kept in the store carries `slice`, the id it was asked with (left out without
  one). A store change that puts a sliced plate on the Send step that the last ask was not made
  for asks at once; leaving the step asks nothing more than the regular asking.
  `sendView(status, {slice})` reads `for_plate` only from an answer whose `slice` is the sliced
  plate's, so a verdict is never shown for another plate.
- **Read apart.** `isPrinter` does not read `nozzle`, `filament_sources` or `for_plate`:
  `printer-model.js`'s `forPlateOf` and `filamentSourcesOf` check each apart, and one the page
  cannot read is taken as null (a `send_allowed` that disagrees with `refusal`, a refusal that is
  not an error report, a place of no form, a source with a field of the wrong type), so the icon and
  the details are as they were. A colour other than `#RRGGBB` (`COLOUR`) is null and never reaches
  a style; the material, the name and the reason are set as text.
- **The nozzle.** A printer that would take a plate (`free`, `failed`) whose verdict holds a
  `refusal` is the kind `nozzle`: Send off, the relay's `message` and `remedy` as the amber message
  (with no Download action: Download stays in the caret's menu), no plate-clear line and no
  sources. A `409 delivery.nozzle_mismatch` to a send is the refusal as any other `delivery.*`
  `409` (in place of Send, the status asked at once, never sent again); when the status then
  holds the same sentence, it shows once.
- **Print from.** With a verdict and a list of sources, `sendView` gives `sources` (each with
  its `key`, `placeKey`'s `external` or `ams:<unit>:<slot>`, and `warning`, the relay's sentence
  for it) and `preselected`; `send-step.js` draws them as the summary card's last row, `dt`
  "Print from" (`.print-from-term`), and in its `dd` a `fieldset.print-from` named by `aria-label`
  "Print from", one `label.source` each: a radio
  button (`name="print-from"`, off for a source that cannot be chosen), the colour's swatch
  (striped for none), where it is in bold ("External spool", "AMS 1, slot 3", "AMS HT 1",
  *proposed*), then the source's `profile` where the relay gives it, else its material ("not
  reported" for neither), then the spool's name unless it is the same words ("empty" alone for
  an empty slot; the words from `send-step.js`'s `sourceWords`; a `profile` absent, from a front
  server of before it, is read as `null` by `printer-model.js`), the mark "Not read from the
  spool" (`NOT_READ_FROM_SPOOL`, a `span.not-read` on its own line, 12 px in the muted colour,
  the mockup's `.hint`, its `title` `NOT_READ_FROM_SPOOL_TIP`, "The printer could not read this
  spool. Its material and colour are what was set on the printer's screen, or the printer's own
  default.", taken by the panel's tooltip) under a source whose `notReadFromSpool` is true
  (`sending.js`'s `notReadFromSpool`: not `identified`, not empty, a material reported), and
  for any other source that cannot be chosen the relay's `reason` under it. The relay's
  warnings are shown as they come; none turns Send off.
  The warning of the source chosen is an amber message in `#send-printer`'s `.source-warning`,
  under the card and above the plate-clear line; Send stays on. The
  plate-clear line drops the filament ("Check that the plate is clear. Send starts the print at
  once.", `CLEAR_PLATE_REST_SOURCES`). `createSending` keeps the user's pick (`pick(key)`) for the
  sliced plate while its source is listed and choosable; otherwise the preselection is chosen, and
  with neither Send is off until a choice. A pick whose source an answer no longer lists as
  choosable is forgotten for good, as it is with a new sliced plate or a change of group. The send
  is `{"slice", "print_from": <the place>}`; with no sources reported, or no verdict yet, the step
  and the send are as before (`{"slice"}`, the plate-clear line naming the filament). The list is
  drawn afresh only when what it shows changes; a choice moves the check and the warning in place,
  so the radio under the pointer or the focus is never replaced (the card is drawn afresh only
  when what it shows changes). Like the plate-clear line, the
  list is gone while the plate is on its way and comes back above Send once the print has ended.
  The three new refusals of a send (`delivery.filament_source_gone`, `_empty`, `_unnamable`) are
  shown as every other.
- **The page's line `source_chosen`** (built Mon 2026-12-14, from
  [the design of G-Flex PETG as a filament](../docs/specs/2026-12-13-g-flex-petg-filament-design.md),
  "What the log holds of a send"). `pick(key)` of a choosable source other than
  `view.preselected` tells `createSending`'s `sourceChosen({preselected, picked, slice})` (in
  `main.js`, `reports.sourceChosen`), `preselected` the place of the source shown as
  preselected (`null` when none is), `picked` the place picked, `slice` the sliced plate's slice
  job. It is told once for each move away from the preselection and each change of the source
  picked: a pick of the preselection tells nothing and forgets the last line told, so the next
  pick of another source after it is told again, the same one included; the same pick again
  (also after its source went and came back) tells nothing; a new sliced plate starts afresh,
  as does a change of group. Whatever `sourceChosen` does or throws, the step goes on, and
  nothing is drawn for it. `reports.sourceChosen` sends it as the ending lines are sent: within
  `REPORTS_PER_MIN`, held until the limit lets it go; once, and after one not taken (a front
  server of before refuses it `400`; the page cannot tell that from a loss) none again for the
  page load; a place or an id the contract does not allow is never sent.

Tests: `tests/sending.test.js` (the verdict turning Send off with its sentence, a `409
delivery.nozzle_mismatch`, no verdict or one for another plate, a verdict the page cannot read,
the sources with the preselection and their warnings, nothing preselected, a warning, an empty and
an unnamable source, the choice across status answers and when its source goes, the place in the
send, each new refusal, a colour of another form, the choice forgotten with the plate and the
group, and `source_chosen`: the preselection writing nothing, another written once with both
places, a third again, coming back and leaving again, nothing preselected, a new sliced plate,
a line that fails leaving the step alone); `tests/reports.test.js` (`source_chosen`'s fields,
a malformed place or id never sent, held for the limit, none again after one not taken);
`tests/printer-status.test.js` (the status asked with `slice` only on the Send step with a
sliced plate, and at once when it arrives there; a malformed nozzle, list or verdict leaving the
icon and the details as they were); `tests/printer-fakes.test.js` and
`tests/python/test_fake_front_server_printer.py` through `tests/fakes/printer-cases.json` (both
fakes answer `for_plate` only with `slice`, and the four new refusals); and
`tests_browser/test_send_printer.py` in Chromium (the nozzle's message with Send off and Download
from the menu, a refused send's sentence once, each source on one line with its swatch, a name
holding a tag shown as its characters, a colour of another form reaching no style, the
preselection, the warning, the choice kept across an answer and sent, nothing preselected and the
arrow keys, no sources as before, the choice above Send after the print has ended). The fakes'
shapes are the contract's examples `printer-free-for-plate.json` and
`printer-free-for-plate-nozzle-refused.json`, and the four refusals' own example files.
`make -C wizard look-pairing-send` adds the nozzle, Print from and its warning to the screens
the mockup never drew.

**As built, the owner's testing of Sat 2026-12-05** (a departure from the mockup's Send step on
the owner's word, listed under [Departures on the owner's order](#departures-on-the-owners-order)).
The composition, the one style of message, the card of the last print and the estimate; each
detail here is *proposed*, settled while building.

- **One column.** `section.step[data-step="send"]` is at most 480 px wide, held at the left
  (`css/wizard.css`), and `.send-cols` is `display: block` at every width, overriding the
  mockup's two columns from 680 px. The markup's order (`index.html`) is the reading order:
  `#send-ended` (the card of the last print), `#send-live` (the print card), `h3#send-again`
  (the heading over sending again, hidden but after a print), `#send-summary` (the one card, Print
  from its last row), `#send-errors` (a refused Download's or send's red message),
  `#send-printer` (the step's messages). The mockup has `#send-printer`, `#send-summary`,
  `#send-errors`; `tests/page.test.js` holds the ids to the mockup's order but for that reordering
  and the two new ids. `#wiz-nav.on-send` has a right padding of `max(14px, calc(100% - 494px))`,
  so Back and Send keep to the same 480 px column.
- **The step's messages, in one order** (`#send-printer`): a refused send, the message of a
  printer that cannot take a plate now, the line of a busy printer or one not heard from (an
  `info` message, `.printer-line`), the warning of the source chosen (`.source-warning`), and the
  plate-clear line last.
- **One style of message.** Inside the step every `.msg` has the panel's white ground and a
  `var(--line)` edge, its kind told only by its 4 px left edge (`warn` `--warn-line`, `error`
  `--danger`, `info` `--accent`, `ok` `--ok`), and its `.what` in ink, never amber or red. The
  plate-clear line is such a message (`message({kind: 'warn'})` with the class
  `.plate-clear-line`): `.what` "Check that the plate is clear" with the rest of its first
  sentence, `.todo` "Send starts the print at once.", split at the first ". " of
  `CLEAR_PLATE_REST`; the mockup's `.clear-plate` box and its "⚠" are no longer drawn. The quiet
  line on the print card is a `warn` message too (`.pc-quiet`), as are the waiting message, a
  refusal and a print stop's sentence on the card.
- **The secondary Send.** While `printing.model().outcome` is not null, `print-card.js` puts the
  class `print-ended` on `#wizard`, and `#final-action`'s primary buttons are drawn white with
  `--accent` words and edge (`#ddf4ff` on hover). Nothing else of the button changes.

Tests: `tests_browser/test_send_printer.py` (Print from as the card's last row and its warning
between the card and the plate-clear line), `tests_browser/test_print_card.py` (the card of the
last print above the heading, the summary card and the plate-clear line, at 320 and 900 px, and
Send drawn as a secondary button until the card goes) and `tests/page.test.js` (the ids and their
order). `make -C wizard look-send-step OUT=<folder>` writes every state of the step at 320 and
900 px with an `index.html` naming the owner's point each answers (`tests_browser/look_send_step.py`).

### The printer choice

**As built, stage 2** of the plan before other Onshape groups (Thu 2026-12-17, against the fake
front servers, and joined with the real front server, relay and printer connector against two
simulated printers), from
[the printer choice at the Send step](../docs/specs/2026-12-15-several-printers-design-details.md#the-printer-choice-at-the-send-step).
The pure parts are `src/send-choice.js`; the state is `src/sending.js`'s model, which gains
`printerChoice` while the printers list is of now (rows, the chosen row, the nozzle's lines, the
step's own lines, `download`, `noPrinter`, `holdsCard`, `sendOff`, `printer`); the drawing is
`src/panel/send-step.js`, the card's Printer row the Settings step's menu of rows (kept, so a pick
or the focus outlives each answer) or plain text, with the nozzle's lines under it.

- **One source for the chosen printer.** The chosen row is the plate's target, which lives in the
  store's plate; the printer's status follows the printers list for it
  ([The printers list](#the-printers-list)), so the print card, the last ending, the outage's
  cases and Print from describe the chosen printer with no change of their own. The rows
  are those of [the Printer menu](#the-printer-menu), the Settings step's. A
  fitted nozzle with no flow matches by size alone and reads as its size ("0.4 mm").
- **The lines under the menu** (`nozzleLinesOf`): "Nozzle chosen: 0.6 mm High Flow", then for a
  connected printer "On Shop H2S now: …" (amber when it differs) or "On Shop H2S now: not reported
  yet", and for one not connected "Last reported by Shop H2S: …"; last, where there is a choice,
  "Build plate chosen: Textured PEI" (`SEND_BUILD_PLATE`). A printer that does not take it, or whose
  filament does not go on it, is held with Change settings and Go back (`otherPrinterLine`).
- **A change of printer** (`choosePrinter(key)`) writes `{target, nozzle, targetGone: null}` into
  the store's plate and the printer's configuration as `group`, keeping the target, the nozzle and the
  configuration before for Go back. A change to another printer type has
  its outcome worked out once for each target, nozzle and sliced file (`changeOutcome`), the check
  first (`checkBody` and `checkLine` through `POST /api/profiles/check`, with the plate's changes
  from `main.js`), then `fitCheck(type)` (`layout.fitOn`):
  - the same printer type and nozzle: the sliced file is sent, or downloaded for a printer type;
    Go back is cleared after `printer_chosen` is told;
  - a check that refuses: the Settings step's amber line, with **Change settings**;
  - a configuration that lacks the filament or the profile chosen (`missing`, from
    `configurationWaiting.missing` once it is read): "<printer> has no <filament> set up. Choose a
    filament on the Settings step." or "<printer> has no <profile> profile for <filament>. Choose a
    profile on the Settings step." (`CHOOSE_A_FILAMENT`, `CHOOSE_A_PROFILE`), with **Change settings** and
    Go back;
  - some instances outside the other plate: "1 of 1 instances do not fit on Bambu Lab X1 Carbon (256
    × 256 mm) as they are laid out." with **Lay out for <name>**, which opens the Layout step with
    `laidOutFor` ([The Layout step](#what-is-on-the-step));
  - otherwise "<name> is a <model>. The parts are sliced again for it." (or "The parts are sliced
    again for a <model>.") with **Slice for <name>**, which opens the Preview step.
  A check that fails leaves Slice for on. Go back stands while a change asks for work. A change
  that waits for work keeps the card of the last sliced file with the change line and Go back.
- **A printer type with no such nozzle** (choice 2 of the joins). The nozzle chosen stays across a
  change of printer: a printer whose printer type lacks it is held, not written to the plate
  (`pending` in `sending.js`). The menu shows the row chosen, the summary and the button (off)
  name it (the store's plate `heldTarget`), the line "A Bambu Lab A1 has no High Flow nozzle.
  Choose a nozzle for Bench A1 on the Settings step." (`NO_HIGH_FLOW`, or `NO_SUCH_NOZZLE`) stands
  with **Change settings** and **Go back to <name>**, nothing is sliced, and `printer_chosen` says
  `change_settings`. Change settings writes the target, whose nozzle then settles to that printer
  type's own, which the Settings step shows chosen. The plate's target rule is unchanged
  everywhere else.
- **The nozzle's line** (`nozzleLineOf`), once the parts are sliced for the chosen printer type and
  nozzle, in three cases: "PenguinSlicer cannot check the nozzle until Shop H2S reports it." and "Send turns on when it does. You can download the file now." (Send off); "Shop H2S has a
  0.4 mm standard nozzle. Fit the 0.6 mm High Flow nozzle." (Send off until the poll that reports
  the nozzle chosen), with "Slice for the 0.4 mm standard nozzle instead" only where the catalog
  holds the fitted nozzle, which sets the nozzle and opens the Preview step; "Shop H2S does not
  report its nozzle flow. Check that it has a 0.6 mm High Flow nozzle." (grey, Send on).
- **A printer that is printing**, chosen: "Shop H2S can take a new print once this one ends.
  PenguinSlicer does not queue prints." in place of phase 5's line of a busy printer.
- **The free-printer line** (`freeLineOf`): when the chosen printer is not free and another
  supported printer of any configuration is free and takes the plate as it is, the first by name: "Bench H2S is free and
  can print these parts as they are laid out." with **Choose Bench H2S**.
- **The order of the lines** (`LINE_ORDER`): the nozzle's line, a refusal (the relay's verdict on
  the plate), the chosen printer's state line, the change line, the free-printer line, the
  signed-commands warning, the plate-clear line (only while Send is on), the nozzle's grey line.
- **The plate-clear line** names the printer connector after the printer when the list has more
  than one (`plateClearOf`). The other models' refusals come as the relay's verdict; the
  signed-commands warning (`signedWarningOf`, from `printer_warnings`) is amber with **How to
  check**, linking the documentation page `printer-models` at the section for the model's family
  (`guideOf`, from `FAMILY_LINKS`, else `DOCS_LINKS.models`), and Send stays on.
- **No supported printer:** the built heading carries "You have no printer yet." and
  "To add one, press No printer at the top of the panel.", or "PenguinSlicer cannot send to your
  printers yet." and "Each printer's line in the configuration says why.", with no
  link; Download stays.
- **A target that went** with a slice: "<remover> removed <name>. <next> is chosen in its place."
  or "<name> is no longer among your printers. <next> is chosen in its place."
  (`targetGoneLine`, over `plate.targetGone`).
- **The send** names `printer` and goes out for that printer's configuration (the call option
  `group`); the front server finds the sliced file among the user's own. An accepted one is the
  last printer from then on (the store's `lastPrinters`; the front server keeps it); `delivery.printer_was_removed` drops the printer from the list.
  `printer_chosen` is told once for each change, through `reports.pageLine`, with its outcome
  (`same_slice`, `slice_again`, `lay_out`, `change_settings`, `download_only`, `slice_instead`).
- **A print followed on one printer holds Send on that printer only** (`liveOn` in `sending.js`):
  a user with a print on one printer may send another plate to another at once.
- **Sliced files per printer type and nozzle.** `sending.js` keeps a map of them (`slices`) in
  memory only; a return to another printer type slices again, since `slicing.js` does not yet show
  a kept slice of another printer type.

`main.js` gives `createSending` `storage`, `changes`, `fitCheck` and `printerChosen`. Tests:
`tests/send-choice.test.js`, `tests/sending-several.test.js`; in Chromium
`tests_browser/test_send_choice.py` and `tests_browser/test_page_wiring.py` (a change to another
printer type checked with the plate's changes, an instance that does not fit, `printer_chosen` with
`lay_out`, an accepted send as the start of new parts). The browser tests of one printer
(`test_keyboard.py`, `test_pairing.py`, `test_printer_icon.py`, `test_send_printer.py`,
`test_print_card.py`) run against a front server of stage 1 (`printers_before=True`), which is
the page's one-printer path.

Open:

- **A printer type of another plate size changes the plate at once.** The centre move follows the
  store's plate size, so choosing such a printer type at the Send step moves the instances before
  Slice for or Lay out for is pressed; the sliced plate no longer stands, and the page can go back
  to the Preview step and slice again by itself. The spec has Lay out for apply the move and Slice
  for open the Preview step. Deferring the centre move to Lay out for changes the configuration's
  working-out per plate; left for a later unit or stage 3's work on a plate open when the
  configuration changes.

### After Send

Send is `POST /api/printer/deliveries` with `{"slice": "<id>"}`, and `print_from` when the
printer reports its filament sources ([The Send step](#the-send-step)), and nothing else: the front server
writes the plate's one-line description itself (the recommendation of
[Who writes the one-line description of a plate](README.md#who-writes-the-one-line-description-of-a-plate),
built until the owner rules). Every answer and code is the contract's
([`POST /api/printer/deliveries`](../contracts/wizard-front-server.md#post-apiprinterdeliveries--send),
[The codes of the printer requests](../contracts/wizard-front-server.md#the-codes-of-the-printer-requests)),
with its example file; the fake front server answers those files.

| Answer | The page |
|---|---|
| `202` with `delivery` (the delivery job object: `id`, `slice`, `sent_at`, `ended_at`, `progress`) | Keeps nothing of it in the browser's storage (a returning page asks `GET /api/printer/mine`), shows the print card and opens the delivery job's progress stream. A send the page sent again because its answer was lost is answered so too, with the same delivery job |
| `404` `front.slice_unknown`, `410` `front.sliced_file_expired` | Shown in place of Send with Slice again; for `410`, the expired message |
| `409` printer delivery's refusal (`delivery.not_paired`, `delivery.connector_never_reported`, `delivery.connector_silent`, `delivery.no_printer_status`, `delivery.printer_unreachable`, `delivery.printer_state_unrecognised`, `delivery.printer_busy`, `delivery.printer_paused`, `delivery.job_in_flight`) | Its sentences in place of Send; never retried by itself; asks `GET /api/printer` at once |
| `409` `delivery.job_in_flight` to a send the page had sent before | Asks `GET /api/printer/mine` and follows `live` when it uses the same slice job, as if its first answer had arrived, else as the row above (a second defence only: the relay checks a repeat first and answers it `202`, before its limit and every refusal, so this comes to a resent send only once the earlier delivery job has ended) |
| `429` `delivery.rate_limited` | Its sentence where the button is |

The **print card** at the top: the plate in words ("16 instances, on Shop H2S"), its stage on a
track (Sending, Starting, Preparing, Printing, Done), and its figures: percent, layer of total, time
left, expected finish and when it was sent. The button is off and follows the stage ("Sending…",
"Preparing…", "Printing…", "Waiting for a person…")
([decision 37](../docs/mockups/print-wizard/DECISIONS.md#send-step), M11). The mockup's Heating step
is Preparing, departed from on Sat 2026-12-05: on the H2S's first real print the printer homed,
changed filament, calibrated, cleaned its nozzle and levelled the bed for six minutes before its
first layer, reported no heating step at all, and its main state read running throughout. Under the
track the card gives the stage in the words of printer delivery's progress report, `stage_label`.
Which of printer delivery's ten stages stands under which word of the track
([The stages](../delivery/README.md#the-stages-what-a-user-sees-and-what-can-be-cancelled),
[its states and stages](../delivery/README-details.md#states-and-stages)):

| Track | Printer delivery's stages |
|---|---|
| Sending | The three waits (for the connector, for the printer, for an earlier print), the fetch and the upload |
| Starting | Starting, and "start not shown yet" |
| Preparing | Preparing, whatever step of its preparation the printer names; from a front server of before `preparing`, Printing while the printer's stage is a heating one |
| Printing | Printing |
| Preparing or Printing, the card amber | Waiting for a person, under the step the card last stood at (Printing when none) |
| Done | The delivery job's final `done` |

| State | What the user sees | Mockup |
|---|---|---|
| On its way, until printer delivery allows the print to start | **Cancel sending**, which sends `POST /api/printer/deliveries/<delivery>/cancel`. Cancelled (`200`, or `202` and then the stream's `cancelled`): a notification, "Sending cancelled. Nothing reached Shop H2S and nothing will print. Your sliced plate is still here.", which goes when the plate is sent again. From the moment the relay has allowed the start, Cancel sending is no longer offered; a cancel that arrives just after is answered `409` `delivery.start_being_sent` or `delivery.cancel_too_late`, whose sentence the card shows while it goes on following the plate | [decision 37](../docs/mockups/print-wizard/DECISIONS.md#send-step), M22 |
| From the moment the relay allows the start until the print ends | The figures, and **Stop print** in Cancel sending's place when the status offers it (`current.stop_offered`, PR-11): the card offers exactly one of the two at any moment. Stop print asks first ("Stop your print of 8 instances of Gusset Plate? This cannot be undone.", with Stop print and Keep printing), then sends `POST /api/printer/print-stop` naming `current.print`; while the print stop is on its way it reads "Stopping…" and is off. No pause or resume: that is done at the printer's screen | [decision 38](../docs/mockups/print-wizard/DECISIONS.md#send-step), departed from (PR-11) |
| Waiting for a person | The head "Waiting for a person" and an amber message: the printer's own sentence for its fault, quoted with its code (`The printer says: "No print plate detected. Please make sure it is placed correctly." (0500-8061)`, or `The printer reports 0500-8061.` when the relay's table holds no sentence), then the relay's `at_the_printer`; no expected finish. A stage, never an end | [decision 39](../docs/mockups/print-wizard/DECISIONS.md#send-step), departed from (PR-9) |
| Ended, however it ended | The print card goes; the card of the last print takes the top of the step ([The user's last print](#the-users-last-print)): "Print failed" with the printer's sentence quoted in amber, "Stopped at the printer", and the rest; when it ended, how long it took, the layer reached and sent at; the stages and the code under folded Details; under the heading "Print it again", Send back under the plate-clear line, drawn as a secondary button. No red box | [decision 40](../docs/mockups/print-wizard/DECISIONS.md#send-step), departed from (PR-10; the owner's testing, Sat 2026-12-05) |
| Finished | The card of the last print with its green tick: "Print finished", a full bar, when it finished, how long it took, sent at | [decision 40](../docs/mockups/print-wizard/DECISIONS.md#send-step), [decision 60](../docs/mockups/print-wizard/DECISIONS.md#the-users-last-print-version-7), departed from (the owner's testing, Sat 2026-12-05) |

After a print that finished or failed, Send is enabled again for the same sliced plate, under the
plate-clear line, for as long as the sliced file is kept; the final report's `sliced_file_kept` (not a slice job's `sliced_file`, the sliced file's details) gives
the new moment of expiry. Nothing says "late" or "behind its estimate" (M24). What the printer
really reports while waiting and on failing is unknown until recorded in phase 5; the quoted
sentences are examples.

**As built** (item 6 of [phase 5](#phase-5-the-real-printer)). `wizard/src/printing.js`
(`createPrinting`) follows the user's own delivery job and works out the card (`printCard`, from
the delivery job's latest report); `wizard/src/panel/print-card.js` (`createPrintCard`) draws it into
the mockup's `#send-live` as its `.print-card`, at the top of the step above the card of what will be
printed. Settled while building (each *proposed*):

- **Which delivery job.** One at a time: the one a `202` names (`sending.send()` hands it to
  `printing.sent(slice, delivery)`), or, for a `202` whose `delivery` the page cannot read, `live` of
  `GET /api/printer/mine` when its `slice` is this one. It is followed by `followJob` with
  `firstIsCurrent` on `GET /api/printer/deliveries/<delivery>/events` (asking every `POLL_S` on
  `front.too_many_streams`). The live card stays whatever the plate becomes meanwhile (it is the
  user's print); a failed card stays while the plate is still the sliced plate it printed, until the
  plate is sent again. A print belongs to the configuration it was sent in, which its delivery job
  names (`configuration`): `GET /api/printer/mine?configurations=all` finds the user's own in any, and every
  request about a print (its stream, a cancel, a stop, a stop-following) is made for that
  configuration (`api.forConfiguration`), so choosing another printer or configuration never ends the
  following. The card names the print's own printer (`printerOf`). A
  report is taken only when its `job` is the delivery job's id, from its stream, an asked report, a
  cancel's or a stop-following's answer and `GET /api/printer/mine` alike; one naming another job is
  dropped, never shown on the card.
- **The track** (`trackOf`): the three waits, the fetch, the upload and a stage the page does not know
  under Sending; `starting` and `start_not_shown` under Starting; `preparing` under Preparing
  (`PREPARING_AT`), with or without the printer's word. From a front server of before `preparing`:
  a running `printing` that carries none of the printer's own word yet (no `printer_stage` and no
  `percent`: the relay's report of the connector's acknowledgment of the start, before the
  printer's first report) stands under Starting, with no stage line under the track, unless the
  card has already had the printer's word on this delivery job: then it stays at the place that
  word last gave (`printerAt` of the job, Preparing or Printing), which is the first report after
  a restart of the front server, and the card then keeps its last figures (below); the printer's
  own word always leads, back to Preparing included; `printing` under Preparing while
  `printer_stage` is `heating_bed` or `heating_nozzle` (`HEATING`, kept for that front server
  only), else under Printing. `waiting_for_person` stands under the step the card last stood at
  (`printerAt`, Printing when none), amber (`wait`); `done` lights every step. **Ticks** (PR-9,
  `trackSteps`): a step before the present one is ticked, but Preparing and Printing only once a
  stage of theirs is in the report's `printer_stages_seen` (`printing` under Printing, every other
  name, each a stage of the preparation, under Preparing), the list kept through a report that
  does not carry it (a restart's first); a report with no such list (a connector that does not
  pass on the printer's report) ticks every step before the present one. The card's head is the
  mockup's words for the step ("Sending to Shop H2S", "Starting the print", "Printing", "Waiting
  for a person"), and the wizard's "Preparing to print" for Preparing;
  under the track one line gives `stage_label`, with `printer_stage_label` after a colon when it
  says more, left out when it says what the head says; a wait's line is `stage_label` alone, never
  joined to a printer stage.
- **The figures:** the big figure and the bar are the share sent, of the file uploaded to the
  printer while it uploads (`bytes_sent` of `bytes_total` on a report of the stage `uploading`, the
  same share as `current.sent_percent` of the printer object), else the printer's `percent`; none
  while the file is fetched (nothing has reached the printer), while preparing (the printer's
  percent then is the slicer's estimate of the time behind it, 27 at layer 0 on the H2S) or while
  neither is known. The layer, time left and expected finish are shown while preparing, as the
  printer gives them, 0 included (`PRINTER_KINDS`). The cells, the mockup's: layer of total, time left and expected finish
  (`remaining_min` from the report's arrival, or from its last news when it has gone quiet; no
  expected finish while waiting for a person), and sent at (the delivery job's `sent_at`). A
  figure the report leaves out (the relay withholds it until it is this print's, PR-9) or a
  negative `remaining_min` is left out, never a placeholder (`figureCells`; the owner's testing of
  Sat 2026-12-05). From Starting on, but while waiting for a person, a print without the printer's
  time left shows **the estimate** (`estimateOf`): the delivery job's `sent_at` plus the sliced
  plate's own `print_time_s`, the job's `printTimeS`, read from the slicing model while the plate on
  the step is the one sent (`printTimeOf`, asked again at each drawing until known, for a
  returning page whose details arrive later): "about 1 h 40 min", `time left, estimated`, and
  "about 10:53 pm", `expected finish, estimated` (`T.ABOUT`, `T.ESTIMATED_CELL`), while that
  moment is at least a minute ahead of the page's clock (`printCard`'s `now`, so the estimate
  counts down at each drawing, at least at every status answer, every ten seconds). With no
  estimate (another plate on the step, or a print the page does not follow) or one whose moment
  is past, the time left reads `T.NOT_KNOWN_YET`, "not known yet", once. While the plate is on its way those cells are left out. The cells sit in
  as many columns of at least 120 px as the column holds. Between two reports of
  the same step only these change, in place, so no button is replaced under the pointer.
- **The figures kept through a restart** (the architecture's restart table: "a print card keeps
  its last figures"). The delivery job keeps `figures`: the `percent`, `layer`, `total_layers` and
  `remaining_min` of its last running `printing` or `waiting_for_person` report that carried the
  printer's word, with the moment they are as of (the report's arrival, or its last news when it
  had gone quiet). A running `printing` with none of the printer's word, once such figures are
  kept, shows them: the big figure, the bar and the cells, the expected finish reckoned from that
  moment, not from the restart's report; only the figures, never `printer_stage_label` or a
  waiting message, so a pause is not shown again as news. The next report with the printer's
  figures replaces them. A page that has kept none (opened in those seconds) shows none.
- **The wait after the upload.** Once a report of `uploading` has shown `bytes_sent` equal to
  `bytes_total`, the delivery job keeps `uploaded` until a fetch or an upload begins again; a
  running `waiting_for_printer` or `waiting_for_earlier_print` then shows the bar full and "100%",
  and the line under the track begins with `T.FILE_ON_PRINTER`, "The file is on the printer.",
  before printer delivery's `stage_label` (*proposed*). The same waits before any upload are as
  before: no figure, an empty bar, the `stage_label` alone.
- **Cancel sending** (the mockup's `danger-outline` button) while the report is `queued` or `running`
  in a stage before the start; "Cancelling…" and off while `cancel_requested`. `200` is taken as the
  final report; `202` as the latest, its `cancelled` report then arriving on the stream. A
  `cancelled` final report ends the card with the notification, kind `info`, keyed as the "still
  here" notification is (`STILL_HERE_NOTICE`), so that it goes when the plate is sent again and when
  the sliced plate expires. `409` `delivery.start_being_sent` and `delivery.cancel_too_late`: the
  sentence on the card in amber, Cancel sending gone for this delivery job, the card following on.
  `delivery.already_finished`: the delivery job's report asked and taken. `front.delivery_unknown`:
  `GET /api/printer/mine` asked (below). `429` `delivery.rate_limited`: its sentence on the card in
  red, Cancel sending and Stop following off for the `Retry-After` (or
  `PAIRING_RATE_LIMIT_FALLBACK_S`). Any other refusal: its sentence on the card in red.
- **Stop print** (PR-11, T11.6; the contract's "Stopping a print", built against the fake front
  servers fed its shapes to be built). The card's `printStop` (`stopParts` in `printing.js`):
  offered once the start is allowed (the report past the stages before the start, or Cancel
  sending refused as too late) when the status's `current` naming this delivery job has
  `stop_offered` true and its `state` is past `sending`; never while Cancel sending is offered.
  Between the report that shows the start allowed and the status that says so, the page asks
  `GET /api/printer` at once and Stop print stands off, when the status's `connector.outdated`
  is false, so that a connector that can stop never leaves the card with neither button
  (*proposed*). On another user's card, and on one started at the printer, it is offered when
  `current.state` is past `sending`, `current.print` is not null and `stop_offered` is true. The
  question (`T.STOP_PRINT_QUESTION`, *proposed* words but for the contract's own): "Stop your print
  of …? This cannot be undone.", "Stop Alex Chen's print of …? This cannot be undone.", "Stop the
  print that was started at the printer? This cannot be undone.", the description `current`'s,
  left out when the status has none; Stop print and Keep printing, which changes nothing and
  gives the focus back. Going ahead sends `POST /api/printer/print-stop` with `{"print":
  <current.print>}` (the delivery job's id on the user's own card until the status names it). The
  print stop shown is the later asked of the report's `print_stop` and the status's
  `current.print_stop`: `asked`, `given` or `sent` reads "Stopping…" (`T.STOPPING`), off, also
  after a restart of the front server, the print stop being in the relay's record; `lapsed` and
  `not_stopped` show its error report's two sentences in amber above the buttons and Stop print
  back. A `202`'s printer is shown at once. Refusals: `delivery.nothing_printing` its sentence in
  amber, the status asked; `delivery.print_stop_unavailable` its sentence in amber and Stop print
  gone for that print; `delivery.not_started` its sentence in amber, the report and the status
  asked, so that the card offers Cancel sending again; `delivery.already_finished` and
  `front.delivery_unknown` as for Cancel sending (on another user's card, the status asked);
  `429` `delivery.rate_limited` its sentence in red, Stop print off for the `Retry-After`; any
  other its sentence in red.
- **A warning answered from the card** ([design](../docs/specs/2026-12-22-printer-warnings-design.md);
  the contract's "Answering a warning"). `src/pause-warning.js`: `warningParts` works out what the card
  shows of the status's `current.pause_warning`, and `createPauseWarning` sends the answer; the card holds it
  as `warning`, on the user's own print and on any other. The words are in `src/pause-warning-sentences.js`,
  but for `todo` and `risk`, which are the relay's. Buttons stand only for what `answers` lists: for the set `failing`, **Ignore and continue** alone. **Try again** on
  a camera warning is sent at once; every other press asks first. Any set but `bed` asks the one question, whose
  `risk` says what fits it. While buttons stand, `todo` takes the
  place of `at_the_printer`. A press carries the id of the warning it was about, and nothing is sent when the card has
  moved on to another.
  *Tests:* `tests/pause-warning.test.js`; in Chromium, `tests_browser/test_print_card.py`; and the whole
  path with the real parts, the second test of `together/tests/test_browser_camera.py`.
- **The camera's picture on the card** ([design](../docs/specs/2026-12-22-printer-camera-design.md#on-the-print-card)).
  `src/print-picture.js`: `pictureParts` works out the card's `picture`, and `createPrintPicture` (`printing.picture`) takes
  one, through [the camera](#the-camera-view)'s `takePicture`, which `main.js` hands to `createPrinting`; without it
  it throws, so that a page can never quietly say there is no camera. It is offered while the card's kind is
  `waiting`, and by `endedCard` for a print that failed (`endedThere`: the printer object's last ending is that print and
  no other goes on), when `hasCamera` says so of the printer object, as in the camera view; `pause_warning.picture` is not read.
  The picture is kept by print and printer, so it stays through every change of the card of that print, and goes with
  **Close the camera** or a change of group. Take a picture shares the row of the answers; once there is something to put
  away, the picture's two buttons have a row of their own under it. The line of its time grows older in place, never by
  building the card again under the pointer. An `error` of its `<img>` (`gone`) takes the picture away and says so. What
  went wrong is `picture.error`, a message of its own beside what is said of an answer; an error report's "Try again" is
  written "Take a new picture." here, since the card's **Try again** answers the printer. `main.js` gives the Send step
  `cardHasPicture`, which hides its camera view while the failed print's card has the button.
  *Tests:* `tests/print-picture.test.js`; in Chromium, `tests_browser/test_print_card.py`.
- **Waiting for a person** (PR-9): an amber message, `faultLine(printer_fault)` (the printer's
  sentence quoted with its code, `T.PRINTER_SAYS`, or, when `message` is null, empty or blank,
  the code with our words that the printer gave no description of it, `T.PRINTER_REPORTS`, "The
  printer reports 0500-0200-0003-000A and gives no description of it.": the one place, so no
  fault is ever a blank line or an empty quotation), then `hintLine(printer_fault)`, the contract's
  optional `hint`, PenguinSlicer's own words, as `T.OUR_HINT` ("PenguinSlicer's note: …") in the
  message's `.ours` line under `.what`, muted (`wizard.css`), left out when there is none, then
  `at_the_printer`; without a fault the page can read, `at_the_printer` alone (a hint is never
  shown alone), and without either, `stage_label` with a full stop. The printer details' amber
  line of a wait joins the same three. The printer's and the relay's text are set as text, never
  as markup.
  **Ended** (PR-10): the print card goes; on the Send step the card of the last print, elsewhere
  the one line where the last-print note stands
  ([The user's last print](#the-users-last-print)). A real cancel (`cancelled` without
  `stopped_by`) and a print no longer followed keep their notifications; `detail` is never shown.
- **Every final report** moves the sliced file's keeping (`slicing.kept(slice, sliced_file_kept)`:
  the expiry counted afresh on the page's clock, or the expired message when it is `null`); a send
  accepted stops the count (`slicing.hold`), since the details' `expires_at` is `null` while a
  delivery job uses the file. It asks `GET /api/printer` at once and takes away the notification
  "Back where you were …" of a returning page.
- **The button** follows the followed delivery job's stage ("Sending…", "Preparing…", "Printing…",
  "Waiting for a person…"), off, and the plate-clear line is hidden while it is followed; after it
  ends, Send comes back for the same sliced plate as the printer's status allows, drawn as a
  secondary button while the card of the last print stands.
- **A delivery job the front server does not know** (`404` `front.delivery_unknown` to its stream,
  a cancel or a stop-following): `GET /api/printer/mine` is asked; `live` of the same slice job is
  followed unless it is that very delivery job (so two answers that disagree never make the page ask
  in a loop), else `last_print` of the same slice job is shown as it ended, else the card goes.

Tests: `tests/printing.test.js` (the track for every stage, the ticks of the stages seen, each
figure withheld left out with "not known yet" once for the time left, the estimate from the
sliced plate's print time counting down and replaced by the printer's, none while waiting or for
another plate, and kept figures that never fill one, the card at each stage
from the 202 to the end, waiting in the printer's own words, with the code and our words for a
fault with no sentence, and with our hint, each ending's
line in a time zone the test sets, Slice again with the sliced file gone, finished, Cancel sending
and each answer, the stream refused as unknown each way, a `202` without a delivery job, a change of
group, a restart with the last figures kept (from Printing, from Preparing, from a pause, and none
before the printer's first word), the wait after the upload and before it, the card of a print the
page does not follow (another user's, the user's own other plate, one started at the printer) with
its Cancel sending and Stop following, and this page's own print after its end; Stop print:
never both buttons and never neither at each stage with a connector that can stop, none without
`stop_offered`, the three questions, "Stopping…" while asked, given or sent, a lapsed and a
not-stopped print stop, "Stopping…" across a restart of the front server, another user's and one
started at the printer, each refusal and the rate limit) and
`tests_browser/test_print_card.py` in Chromium (the card at 320, 480, 520 and
680 px with no sideways scroll, its figures changed in place under the pointer, Cancel sending by
keyboard with the notification and Send back, a cancel too late, waiting in the printer's words and
a failure's line with its Details and Send back under the plate-clear line, a fault message holding
a tag shown as its characters, a stop at the printer's screen never "Sending cancelled", a restart
keeping the figures, the wait after the upload, the user's other plate's card, Unpair dropping
the last print, Stop print asked first with Keep printing changing nothing, a lapsed print stop
in amber, and another user's Stop print), and `tests_browser/test_keyboard.py` (Stop print by
keyboard, its question's Keep printing and Stop print). `make -C wizard look-print-card` writes the step after Send beside the
mockup's, and the screens it never drew, at the four widths, into
`docs/orchestration/printer/look/wizard-p3-after-send-quiet-last-print-whole/`.

### When Send is not offered

States, not failures, so the sentences are the wizard's, from `GET /api/printer`. A send that
printer delivery refuses all the same, because the printer became busy between the page's last
news and the press, is shown with printer delivery's sentence in the same place.

| The printer (`state`, `current`) | What the step shows | Mockup |
|---|---|---|
| Busy with another user's plate (`current.from_penguinslicer` true, not the user's) | Where the busy card stood (PR-10), the **print card** of that print, drawn from `current` at each status answer (`currentCard` in `printing.js`, drawn by `panel/print-card.js` into `#send-live`): its head and track as the sender's, "8 instances of Gusset Plate, sent by Alex Chen", the same figures ("not known yet" for one withheld), the wait in the printer's own words, the quiet line and Stop following once it has gone quiet, **Cancel sending** while `current.state` is `sending` (`POST /api/printer/deliveries/<current.delivery>/cancel`, then the status asked; its refusals as on the sender's card), and **Stop print** after, when `current.stop_offered` (PR-11, its question "Stop Alex Chen's print of …? This cannot be undone."); under it the line "Send comes back when the printer is free; nothing queues."; Send off; the sliced plate stays ready. When `current` becomes null the card goes and Send is offered; this user sees no line of how it ended | [decision 41](../docs/mockups/print-wizard/DECISIONS.md#send-step), departed from |
| Busy with the user's own other plate (`current.sender.you` true, its `delivery` never followed by this page once the opening has run) | The same print card, "…, sent by you"; the line; Send off | None: designed here (batch printer-fixes-wizard) |
| Busy with a print nobody sent from PenguinSlicer (`from_penguinslicer` false) | The same print card with no name: "Started at the printer, not from PenguinSlicer." in place of the plate's words, no sender, no Cancel sending, and Stop print once the connector names its watch (`current.print`), asking "Stop the print that was started at the printer? This cannot be undone."; the same line | None: designed in the guide |
| `offline` or `unreachable`, no print followed | The design's four lines in an amber message (`sendView`'s `case` and `message`: `what`, the case's first sentence; `todo`, "Send is off until the printer is connected." or, for `connector_offline`, "…until the printer connector is online again."; `openDetails`, "Open the printer details to see what to do.", a `.linkish` button that opens the printer details; `more`, "Your sliced plate is kept until 4:15 pm. You can download the file now.", the moment the sliced plate's `expiresAt`, or "You can download the file now." alone while no expiry is counted), with Download ([A printer that cannot be connected to](#a-printer-that-cannot-be-connected-to)) | [decision 42](../docs/mockups/print-wizard/DECISIONS.md#send-step), departed from: the steps are in the printer details, not here (the design of Mon 2026-12-07, "The Send step") |
| `not_understood`, no print followed | An amber message: "PenguinSlicer does not recognise the status Shop H2S is reporting, so you cannot send yet. Look at the printer's screen; your sliced plate stays ready. Or download the file.", with Download | None: designed in the guide |
| `not_heard_from` | Send off, with one line: "Waiting to hear from Shop H2S." (a few seconds after the front server restarts, a few seconds after pairing) | None: designed in the guide |
| `no_printer` | An amber message: "Sliced file cannot be sent directly to printer." and the one sentence "Follow these instructions to pair a printer with PenguinSlicer.", all of it a link to the documentation page `/docs/set-up-a-printer`, in a new tab; and Download. The step has no pairing form of its own, and nothing on it names a printer (phase 2 review, item 17) | [decision 42](../docs/mockups/print-wizard/DECISIONS.md#send-step), departed from |

**Nothing queues:** a send to a busy printer is refused rather than held, because a queued plate
would start by itself on a plate nobody has cleared.

### A print that has gone quiet

A print has **gone quiet** when its report is `stale` (no report for 40 seconds, as printer
delivery reckons it; `current.stale` in `GET /api/printer`). The print card keeps its last
figures, greyed, with an amber line: "No news from Shop H2S since 11:02 am. The print may still be
running; these figures are from then.", cleared by the next report. After two minutes without news
the printer's `state` is `offline` and the icon says Not connected. When both hold, the print's rows
win: the icon says Not connected, and the Send step and the printer details go on showing the print
card with its greyed figures, not the text of a printer that cannot be connected to.

Once a print that had started has gone quiet, **Stop following** appears for every user of the
group its `delivery` id is given to (PR-10: every user; before it, its sender only), on the print
card and in the printer details. It asks in a confirmation: "Stop following this print? PenguinSlicer will no
longer show its progress and cannot say how it ended. The print itself goes on." (PR-11: no longer
saying that a print is stopped only at the printer's screen) with **Stop following** and Keep
following. Going ahead sends
`POST /api/printer/deliveries/<delivery>/stop-following`:

| Answer | What the user sees |
|---|---|
| `200`, the final report `failed` with `delivery.outcome_unknown` | The card goes; a notification: "Stopped following your print on Shop H2S. How it ended is not known."; Send comes back once the connector answers again and the printer is free |
| `409` `delivery.still_reporting`, `delivery.start_not_shown_yet` or `delivery.not_started` | Stopping is refused; the card shows the fresh figures |
| `409` `delivery.already_finished` | The card shows how it ended |

The wizard withholds the link from other users; printer delivery checks that the request comes
from the sender. If the sender is away, the print holds the printer until the connector reports again
or the relay gives it up by its own rule after a day without word, which reaches the page as
`failed` with `delivery.outcome_unknown`. A plate the relay had not yet allowed to start needs none
of this: Cancel sending is still offered.

After a print is no longer followed, built on the guide's recommendation until the owner rules
([After a print is no longer followed](README.md#after-a-print-is-no-longer-followed)): never shown as
Failed. The icon shows the printer's `state`, which printer delivery never makes `failed` for such an
ending; the printer details carry one line from `last_ending` (`endingRows`), until the next
print, when its `ended` is `stopped_following` ("PenguinSlicer stopped following Alex Chen's
print at 11:40 am. PenguinSlicer does not know how it ended.", `STOPPED_FOLLOWING`) or
`given_up` ("PenguinSlicer stopped following Alex Chen's print after 24 hours without news.
PenguinSlicer does not know how it ended.", `GAVE_UP`), "your print" for the user's own, the time
from `ended_at` ([its example](../contracts/examples/wizard-front/printer-free-not-followed.json)).

Tests (fake clock; the fake front server standing in for the relay): a report `stale` greys the
card with the line and a fresh one clears it; `state` `offline` with a stale print keeps the card
while the icon says Not connected; Stop following appears only for a started print and only to the
sender; confirmed, the card goes with the notification; each refusal shows what the table says;
Cancel sending before the start; a cancel answered as too late shows printer delivery's sentence
and the card goes on.

**As built** (item 7 of [phase 5](#phase-5-the-real-printer)). On the card (`printing.js`,
`panel/print-card.js`): a report with `stale` true greys the big figure, the track, the bar and the
cells (`.print-card.stale`, designed here) and adds the amber line "No news from Shop H2S since
8:01 pm. The print may still be running; these figures are from then.", the time the report's
arrival less its `stale_age_s`, or, when the card shows figures kept through a restart of the
front server, the moment those figures are as of, so that "these figures are from then" stays
true; the next fresh report clears both. Stop following, a `.linkish`
button where Cancel sending stands, is offered while the report is `running` past the start (not
in a stage before it, where Cancel sending is) and `stale`. In the printer details it is a kept
link under the rows (`stopFollowingOf(printer)` in `printer-model.js`: `current.delivery` given,
`current.stale` true, `current.sender.you` true, the state not `sending`), so that the link and its
confirmation's anchor are not replaced at each answer of `GET /api/printer`. Both ask in the panel's
confirmation, Keep following first, and send `POST …/stop-following` (`printing.stopFollowing(id)`),
which also works for a delivery job the page does not follow (another tab's plate). `200`: the final
report taken; the card goes and the notification "Stopped following your print on Shop H2S." with
"How it ended is not known." (kind `info`). `409` `delivery.still_reporting`,
`delivery.start_not_shown_yet`, `delivery.not_started` (whose report then offers Cancel sending) and
`delivery.already_finished`: the delivery job's report asked and taken, nothing else said.
`front.delivery_unknown`: as for a cancel. `429`: as for a cancel; a press during the wait, from
the card or the printer details, sends nothing. For a delivery job the page does not follow, the
printer details' link takes the place of the card (`printing.stopState(id)`): the table's `409`s and
`front.delivery_unknown` ask `GET /api/printer` and say nothing else; `429` puts its sentence in red
under the link (`.pp-stop-error`, `role="alert"`, styled as the pairing form's `.pp-error`) and turns the link off for the `Retry-After` (or
`PAIRING_RATE_LIMIT_FALLBACK_S`); any other refusal puts its sentence there, the link on, until the
next answer. A final `failed` report with
`delivery.outcome_unknown` that the user did not ask for (the relay gave the print up) takes the card
away with a notification, kind `warn`, in the report's sentences; neither ending is ever shown as a
failed print or a finished one.

Tests: `tests/printing.test.js` (the line and the greying from a report, cleared by the next; Stop
following offered only past the start; confirmed; from the details for a delivery job not followed;
each refusal; the rate limit; given up; a print gone quiet at a printer that is offline keeping the
card while the icon says Not connected; `stopFollowingOf` for the sender only) and
`tests_browser/test_print_card.py` (the greyed card, the confirmation with Keep following and Stop
following, the notification; the details' link for the sender and not for another user).

## The printer, from phase 5

The page asks `GET /api/printer` when it opens, every `PRINTER_POLL_S` (10 s) after, and at once
after each pairing, unpairing and send, after a refusal of a send, and when a delivery job it
follows ends. A `429` `delivery.rate_limited` to it, to `GET /api/printer/mine` or to a delivery
job's report shows nothing: the page keeps what it last showed and asks again once the
`Retry-After` has passed ([Retrying](#retrying)). It shows what that answer says, the printer object of
[the contract](../contracts/wizard-front-server.md#the-printer-object), each of whose fields is
always present, `null` where it does not apply; a delivery job of the user's own is followed on
its progress stream as well. A delivery job's stream is followed as a slice job's
([Progress streams](#progress-streams)) with one difference the contract makes: **the first report
of every opened delivery job's stream, and every answer to asking, is taken as the current report,
whatever its `sequence`**, since after a restart of the front server a delivery job's sequence may
go on from a number lower than one the page saw; within one stream a report whose `sequence` is
not above the last is ignored, as for a slice job.

The examples the fake front server answers, one for each state the page must draw, are the
printer's files in [examples/wizard-front/](../contracts/examples/wizard-front/README.md).

**As built, the fake front servers' printer requests.** Both fakes answer every printer request
from those files and a small model of the relay: the Node fake's in `wizard/tests/fakes/printer.js`
(through `FakeFrontServer`'s `setPrinter`, `setMine`, `setDelivery`, `feedDelivery`, `refuse` and
`restart`), the Python fake's in `wizard/tests_browser/fake_printer.py` (the same methods in
`snake_case`, on with `FakeFrontServer(dist, printer=True)`; without it the Python fake is a front
server of phase 2, answering each printer request `404` `front.no_such_request`, which keeps the
phase 2 browser tests on the page they were written for). The model: `GET /api/printer` and
`GET /api/printer/mine` answer what the test set (by default `printer-no-printer.json` and
`printer-mine-nothing.json`); a pairing with the example's code (`B6MQ-DN77`, read as printer
delivery reads a code) sets the status to `printer-paired.json`, the same code again before the
status changes answers the same `201`, another code is `delivery.pairing_code_unknown` and a
paired group `delivery.already_paired`; an unpairing sets `printer-no-printer.json`, or is refused
while a known delivery job has not ended; a send is answered `202` with the same delivery job when
it repeats a live send, else refused with the first refusal of the contract's table that the
status's `state` shows (`not_heard_from` is `delivery.connector_never_reported` while `pairing` is
`awaiting_connector` or `connector` is `null`, nothing heard since the pairing or the front server's
start, else `delivery.no_printer_status`; `sending` and `starting` are `delivery.job_in_flight`, a
delivery job of the group in flight while the printer is not printing; `preparing` (and an older
front server's `heating`) and `printing` are `delivery.printer_busy`, but for `printing` of a delivery job of the group whose figures of
the print are all `null`, which is `delivery.job_in_flight`: the relay reads "printing" as the
printer's own report, and a print whose stage turned `printing` on the connector's word has none yet
([the seam of the wizard and the front server for the printer](../docs/orchestration/printer/seam-wizard-front-printer.md))), refused `delivery.job_in_flight` beside another live one, else
accepted as `printer-send-accepted.json` with the request's `slice`; a known delivery job's report, stream, cancel and stop-following follow
its latest report by the contract's rules (a stream sends the `version` and the latest report at
once, then each report fed, and ends after a final one); an unknown one is
`printer-delivery-unknown.json`. A test may offer more pairing codes (`offerCode`) and give a
delivery job the `sliced_file_kept` its final report names (`setDelivery(id, report, {slice,
kept})`). A request that names no configuration is `403`
`front.group_not_allowed`. `refuse(kind, code)` makes the next request of a kind any code of the
table, with its example file where the contract gives one (`wizard/tests/fakes/printer-codes.json`,
which both fakes read, holds each code's status, `retryable` and file). `restart` cuts every
stream and gives each delivery job's report the lower `sequence` the test names, its print's
figures left out. `wizard/tests/fakes/printer-cases.json` lists the cases, request by request, that
both `wizard/tests/printer-fakes.test.js` and `wizard/tests/python/test_fake_front_server_printer.py`
play against their fake, so that the two answer alike; the Node test also reads the contract's two
tables of codes and checks the shared table's statuses and `retryable` against them, and reads the
examples' README so that every error report it gives as an answer of a printer request is the
fakes' answer to that request, with its `Retry-After`. Every refusal of a send the fakes' model
gives, and its refusals of a cancel and a stop-following, are each answered with the example file.

**As built, the printer's status.** `createPrinterStatus` in `wizard/src/printer.js` asks
`GET /api/printer` once the page has opened (`main.js`), `PRINTER_POLL_S` after each answer, and at
once on `refresh()` (after a pairing, an unpairing, a send and a refusal of a send, and for item 6
a followed delivery job's end), never two at a time; `refresh()` resolves with `printerStatus`
once the answer asked for is shown (one asked after any ask under way), so that a pairing whose
answer was lost decides from it, and `show(printer)` puts the printer of a pairing's or an
unpairing's answer on the icon at once; a change of the configuration in use
forgets the printer shown and asks at once. `quickly()`, which `pairing.js` calls after a `201`
with the printer and after each lost-answer recovery that finds the group paired (the `201` whose
printer the page cannot read, and the wrong-code answer to a resend), asks every `PAIRED_POLL_S`
instead, bringing a regular ask that is waiting forward, until an answer's `state` is other than
`not_heard_from`, the configuration in use changes, or `PAIRED_POLL_FOR_S` have passed; an answer with no
printer the page can show does not end it, and a `429` is waited out as any other, shown nowhere.
An unpairing and a refused code never call it (`tests/pairing.test.js`). It keeps `printerStatus` in the store:
`{offered, printer, answeredAt}`, with `unpairedAt` once the page has seen the configuration in use with
no printer paired ([The user's last print](#the-users-last-print), "Unpairing"). `404` `front.no_such_request` (a front server of phase 2) is
`offered` false: the icon is hidden and the page does not ask again, since the front server's next
version reloads the page. Any other refusal, and a `200` whose `printer` is not an object with one
of the twelve states (`isPrinter` in `wizard/src/printer-model.js`), is `printer` null: the grey dot
and "…", as for a sign-in that could not be made; the asking goes on.

### The printer-status icon

On every step at the right of the header: a printer, a dot and a word
([decision 43](../docs/mockups/print-wizard/DECISIONS.md#the-printer-status-icon)). Its look is
`#pstat` and `#pstat-pop` in the mockup.

| The icon says | `state` |
|---|---|
| Free (green) | `free` (and an older front server's `failed`, read as `free` by `stateOf`). A printer is Free as soon as a print ends, whatever the last print did; there is no "Finished" and no "Failed". The badge of a last ending that is news sits on its glyph ([The last print's ending](#the-last-prints-ending)) |
| Sending 40% (blue, pulsing) | `sending` |
| Preparing, or Printing 61% (blue, pulsing) | `starting`, `preparing` (and an older front server's `heating`, read as `preparing` by `stateOf`), `printing` |
| Waiting (amber) | `waiting_for_person` |
| Not connected (grey, the class `s-offline`) | `offline`, `unreachable` (until the design of Mon 2026-12-07, "Offline") |
| A grey dot and "?" | `not_understood` |
| No printer (grey) | `no_printer` |
| A grey dot and "…" | `not_heard_from`; also while a sign-in could not be made |

A print card that was showing keeps its last figures through the seconds after a restart; a page
first opened then shows the grey dot and "…" and the Send step's line until the connector's next
report. The printer's name is the answer's `name`, the one the printer reports; nobody types it.

**The printer details**, a joined box that grows down from the icon
([decision 44](../docs/mockups/print-wizard/DECISIONS.md#the-printer-status-icon)): open after the
pointer rests on the icon for `DETAILS_OPEN_MS`, stay open while the pointer is over the icon or the
details, close `DETAILS_CLOSE_MS` after it leaves both; a click opens and pins them until a click
elsewhere, Escape, × or a second click on the icon; a click on details opened by the pointer pins
them; a tap or Enter is a click; opening them closes the change details. The icon has no tooltip; a
screen reader hears one sentence ("Shop H2S is free").

| State | The details say, under the printer's name |
|---|---|
| Free | "Nothing is printing.", a printer notice in amber (`printer_notice`), and the last ending's lines (`last_ending`, [The last print's ending](#the-last-prints-ending)); nothing of `last_print` |
| Sending | The plate's description, who sent it, percent sent (`current.sent_percent`) and a bar; time left and expected finish once the printer reports `remaining_min` |
| Printing or preparing | Who sent it ("(you)" for the user), percent done ("preparing" while `preparing`, `T.DONE_PREPARING`), time left and expected finish. A print started at the printer: "Started at the printer, not from PenguinSlicer.", then the same figures |
| Waiting for a person | Who sent it, percent done, and in amber the printer's own sentence for its fault quoted with its code (PR-9), then what to do at the printer |
| A print gone quiet | The last figures, "No news since 11:02 am.", with Stop following for every user of the group the delivery job is named to (PR-10); for as long as the print is followed, also after the icon turns to Not connected |
| `offline` or `unreachable`, no print followed | The case's text, "What to do", the two fields and the troubleshooting details ([A printer that cannot be connected to](#a-printer-that-cannot-be-connected-to)), then the last ending's lines |
| `not_understood`, no print followed | "PenguinSlicer does not recognise the status Shop H2S is reporting, so you cannot send yet. Look at the printer's screen." |
| Not heard from yet | "Waiting to hear from Shop H2S."; with `pairing` `awaiting_connector`, "Pairing is not finished. The printer connector has not connected yet. Check that it is still running." |
| No printer paired | "PenguinSlicer needs to be paired with a printer.", and the pairing form |

Under any row, until the next print, the line of a print no longer followed (`last_ending.ended`
`stopped_following` or `given_up`, [The last print's ending](#the-last-prints-ending)); and, when `connector.outdated` is true,
"The printer connector for Shop H2S is out of date." with the link "How to update it" to the
page on how to pair a printer (built on printer delivery's recommendation,
[Connector versions](../delivery/README.md#connector-versions)).

At the bottom, whenever a printer is paired, **Unpair this printer**. Users of one group see each
other's names and a one-line description of the plate printing; nobody outside the group sees
either.

Tests: each `state` gives its icon and details; the details open at 150 ms of rest and close 300 ms
after leaving, on the fake clock; a click pins them; `silent_at_least` gives "at least"; Stop
following shows only with `sender.you`; the last ending's tests are
[The last print's ending](#the-last-prints-ending)'s.

**As built.** `iconOf` and `detailsOf` in `wizard/src/printer-model.js` turn the printer object
into the icon's class, word and sentence and the details' rows; `wizard/src/panel/printer-icon.js`
(`createPrinterIcon`) draws them into the mockup's `#pstat` (its markup, printer glyph included, in
`index.html`) and `#pstat-pop`, with the mockup's classes; the sentences are in
`wizard/src/printer-sentences.js`. Settled while building (each *proposed*):

- **The icon's word for each state:** `starting` says Printing (with the percent when the printer
  gives one), as the table's "Preparing, or Printing 61%" row has it; `sending` says Sending with the
  share sent, `current.sent_percent` rounded down ("Sending 40%"), and Sending alone while it is
  `null` (before the upload begins); `not_understood` is the class `s-unknown` and `not_heard_from` and no status `s-pending`,
  both grey by the style sheet's default dot. The percent is rounded down.
- **What a screen reader hears** is the icon's accessible name (`aria-label`), one sentence: "Shop
  H2S is free", "Sending to Shop H2S", "Shop H2S is printing", "Shop H2S is getting ready to print",
  "Shop H2S is waiting for a person: Paused: the filament ran out", with a badge the ending's
  short sentence after the icon's ("Shop H2S is free. Alex Chen's print failed at 3:12 pm."), in
  the states `offline` and `unreachable` "PenguinSlicer is not connected to Shop H2S."
  and the case's first sentence ("PenguinSlicer is not connected to Shop H2S. The printer
  connector is offline."), "PenguinSlicer does
  not recognise the status Shop H2S is reporting", "No printer is
  paired", "Waiting to hear from Shop H2S", and with no status "The printer's status is not known
  yet". The icon has no `title`, so no tooltip.
- **The details' figures** are the mockup's labels (Sending, Sent by, Done, Time left, Expected
  finish, Stopped), a row left out when its figure is `null`, as the Send step's card does. While
  sending, Done is "sending 40%" and the bar is the share sent (`current.sent_percent`), never the
  printer's own percent; Time left and Expected finish, which the mockup shows while sending, are
  left out then, since nothing reports how long the rest of the upload or the print will take
  before the printer does. Time
  left is the mockup's "1 h 35 min"; Expected finish is the answer's moment plus `remaining_min`
  (for a print gone quiet, the moment of the last news, `stale_age_s` before the answer); times of
  day are the mockup's "11:25 am" in the browser's time zone (`timeOfDay`). "The printer connector has
  been offline for 7 minutes." counts on from the answer on the page's clock. Waiting for a person (PR-9) gives in
  amber the printer's sentence for `printer_fault` quoted with its code (or the code alone), then
  `at_the_printer`, each ending in a full stop; the icon's sentence is "Shop H2S is waiting for a
  person", never joined to a stage. A figure that is `null` (withheld until it is this print's) is
  left out of the details. Stop following is offered to every user of the group the delivery job
  is named to.
- **A print followed while the printer is not heard from** (`current` set beside `state`
  `not_heard_from`, after a restart) shows the print's rows with what is known and then "Waiting to
  hear from Shop H2S."; beside `offline`, `unreachable` or `not_understood` the print's rows win,
  with "No news since …" when the print has gone quiet.
- **The line of a print no longer followed** stands while `current` is `null`, "until the next
  print", from `last_ending` (a front server of before it gives none).
- **"How to pair a printer" and "How to update it"** lead to the documentation pages
  `/docs/set-up-a-printer` (`PAIRING_GUIDE`, read from `DOCS_LINKS.pairPrinter`) and
  `/docs/run-the-printer-connector#bringing-the-printer-connector-up-to-date` (`UPDATE_GUIDE`,
  from `DOCS_LINKS.connectorUpdate`), in a new tab (`tests/printer-status.test.js` holds both
  links; `tests/docs-links.test.js` each address's page and anchor).
- **Hover and click** follow the mockup's script: a touch pointer never opens the details by
  resting; a click on details the pointer opened pins them; the details are redrawn only when
  `printerStatus` or advanced settings changes; opening them closes the change details
  (`panel.closeChangeDetails`). In advanced settings the icon and its details move into `#adv-brand`,
  as the mockup's `placePrinterIcon` does. Escape closes the details unless it was meant for
  another box: pressed inside another dialog (`role` `dialog` or `alertdialog`), or stopped on its
  way by a box that takes it, as a confirmation does (the details listen in the bubbling phase).
- **An answer the page cannot show** (`isPrinter` false) is the grey dot and "…", with "Waiting to
  hear from the printer." in the details: a state outside the contract's twelve, or a field the
  icon or the details read that is not of the contract's type (a `last_print` without its sender
  or with an `ended_at` that is not a time, a figure of `current` or `silent_for_s` that is not a
  number, a `current.sent_percent` outside 0 to 100, `current` or `connector` not an object), so that
  nothing throws or shows "NaN" or "Sending 150%".
- **A change of the configuration in use while an ask is under way,** against a front server of
  before, whose printer's status is one configuration's, stops that ask and asks for the new
  configuration at once; an answer for the one before is never shown.

The pairing form and Unpair this printer (item 4) are built, as
[Pairing a printer](#pairing-a-printer) says, and so is Stop following (item 7), as
[A print that has gone quiet](#a-print-that-has-gone-quiet) says. Tests: `tests/printer-status.test.js` (the asking, every `state`'s icon,
every example's details and the lines under them, on the fake clock with times read in UTC) and
`tests_browser/test_printer_icon.py` in Chromium (every state drawn, the details of each example,
150 and 300 ms on the page's fake clock, a touch pointer's rest opening nothing, pinning and each
way of closing, an Escape meant for another box leaving them open, the details joined to the
icon and inside a 320 px panel, the asking every 10 s, advanced settings, a hostile name as text, and a
front server of phase 2). `make -C wizard look-printer` writes the icon and the details beside the
mockup's, in its eight printer states and the ten it never drew, at 320, 480, 520 and 680 px, with
the header's height, into `docs/orchestration/printer/look/wizard-p1-fake-following-icon/`.

**As built, several printers** (stage 2 of the plan before other Onshape groups, Thu 2026-12-17,
from [the printer-status icon](../docs/specs/2026-12-15-several-printers-design-details.md#the-printer-status-icon)).
`src/several-printers.js` (`supportedOf`, `severalIconOf`, `printerRowsOf`, `printerSubOf`) over
the printers list, drawn by `src/panel/printer-icon.js`; `printer-model.js` exports `stateIcon`,
each printer's word, dot and sentence as phase 5 built them. Only supported printers count; a
supported printer whose nozzle is not known counts and is never free, reading "Nozzle not known"
in grey where it would read Free.

- **The icon.** No supported printer: No printer. One: its own icon as phase 5 built it. Several,
  the first rule that holds: (1) a print of the user's own going on any printer shows its word and
  dot (the one waiting for a person, else the latest sent); (2) "2 of 3 free", green; (3) "None
  free", blue, or amber when a connected printer waits for a person; (4) "Not connected", grey. The
  badge is the first printer's whose last ending is news this user has not seen. A screen reader
  hears "2 of 3 printers are free.", one sentence for each printer that is not free, then the
  badge's news.
- **The printer details** with several printers: titled "Printers", one row a supported printer by
  name, its dot and word and one line (who sent the print going and the time left, else "Printer
  connector: Shop"), and its badge's kind. A row opens that printer's details as phase 5 built
  them, with "‹ Printers" to go back, headed by its second line, "Bambu Lab H2S with a 0.6 mm High
  Flow nozzle · Printer connector: Shop · Serial number ending 7Q2X" (the nozzle left out while not
  known), in place of the serial number's end and the address. These details hold no pairing form,
  Unpair, Stop following or connection fields: pairing, removing and the connection's values are
  the Printers section's.
- **No supported printer:** "How to pair a printer" opens the task Add a printer connector of the
  configuration area (`openConfig('printers', 'pair')`, which `main.js` gives as
  `configArea.open`), under "PenguinSlicer cannot send to your printers yet." when
  the user's printers are not supported.
- **Several configurations:** the icon counts the supported printers of all of them, and the details'
  rows stand under a heading for each (`byConfiguration`).
- **In the configuration area's band.** While `configOpen` is true the icon and its details sit in
  the area's brand row (`#config .adv-brand`), as they do over advanced settings.

The style of the busy dot, the details' list and the Send step's nozzle lines are the later
mockup's rules appended to `src/css/config.css` (`panel.css` stays the version 8 mockup byte for
byte). Tests: `tests/printer-icon-several.test.js`. The printer details for several printers have
no mockup picture; `look-printer-choice` draws them.

### The camera view

Built Wed 2026-12-23 against the fake front servers, and joined with the real front server, relay and
printer connector against the simulated printer. The shapes are
[the contract's](../contracts/wizard-front-server.md#a-camera-picture); the reasons are
[the design's](../docs/specs/2026-12-22-printer-camera-design.md).

- **`src/camera.js`.** `hasCamera(printer)`: the printer object's `camera` is an object; `can_ask`
  false still shows the button. `createCamera({api, clock, decoder, notShown})` gives
  `takePicture(printerId, {signal})`, which posts the ask, fetches until the answer is not `202`, asks
  once more after `delivery.picture_unknown`, and never throws: `{ok: true, id, url, takenAt, light}`
  or `{ok: false, report: {message, remedy}}`. `takenAt` is the page's clock less the answer's `age_s`,
  so the two clocks are never compared.
- **`src/picture-decoding.js`.** `createPictureDecoder({clock, env})`: `h264` through the browser's
  `VideoDecoder`, its codec name read from the stream (`codecOf`), one frame drawn on a canvas,
  `PICTURE_DECODE_S` (10) at most; `jpeg` as it is; any other format, `NOT_SHOWN.format`. Either address is
  given only after the browser's own `Image.decode()` took it (`PICTURE_DECODE_S` again), so an `id` and a
  `url` always belong to a picture an `<img>` shows as soon as it holds the `url`. A picture that
  cannot be shown gives no `id`.
- **`src/panel/camera-view.js`.** `createCameraView({takePicture, clock, offsetMin, changed})` gives
  `{node, show(printer), close()}`. `show` with the same printer keeps the picture and the focus, with
  another one closes it, with none hides the view. A picture asked for before a close is dropped when
  it arrives. `main.js` makes one for the printer details and one for the Send step (`#send-camera`,
  shown with the plate-clear line); a warning on the print card shows its own picture with the same `takePicture`.
- **Sentences** in `src/sentences/camera-sentences.js`, style in `src/css/camera.css`.
- **The printer details' height.** `printer-icon.js` `place()` bounds them to the window, and they
  scroll inside themselves.
- **The page's line `camera_picture_not_shown`** (`printer`, `picture`, `reason` `browser`, `format` or
  `damaged`): a note to the log, never to Sentry.

*Tests:* `tests/camera.test.js`, `tests/picture-decoding.test.js`, `tests/camera-view.test.js`;
`tests_browser/test_camera_view.py` (what only a browser shows); and the joined
`together/tests/test_browser_camera.py`.

### The last print's ending

Built Tue 2026-12-08 against the fake front servers (item 23 of [By phase](#by-phase)), from
[the design of Mon 2026-12-07](../docs/specs/2026-12-07-last-print-and-printer-state-design.md)
and the contract's section [The last print's ending and the printer's state](../contracts/wizard-front-server.md#the-last-prints-ending-and-the-printers-state);
joined with the real front server and relay against the simulated printer (the joined walk ends
on a finished print's badge and the printer details' sentence), not yet seen at the H2S. The guide's section is
[The last print's ending](README.md#the-last-prints-ending).

**The code.** `wizard/src/last-ending.js` reads `last_ending` (`lastEndingOf`: a malformed one, or
none from a front server of before, is `null` and shows nothing), places its times on the page's
clock (`whenOf`: `exact`, `span`, `bound`, or `unknown` for the printer's word alone), writes them
(`whenWords`, through `moment` of `outage-model.js`, the times of a printer that cannot be
connected to), decides news (`newsOf`), and gives each surface its part: `badgeOf` (the icon),
`endingRows` (the details), `sendLead` (the Send step) and `noticeOf` (a printer notice).
`printer-model.js`'s `iconOf` adds `badge` and the ending's sentence to what a screen reader hears;
`detailsOf` adds the rows `{ending}` (`.pp-ending`, ink) and `{amber}` (`.pp-amber`) and `shown`;
`sending.js`'s `sendView` adds `notice` (an amber `message` above the plate-clear line, class
`printer-notice`, Send on), `clearLine.lead` and `shown`. The user's own print has no
`clearLine.lead` only while `printing.cardTells(delivery)` says the card of the last print tells
that delivery job's ending (the option `cardTells` of `sendView` and `sendLead`, by default none);
with no such card the lead is the ending's sentence, "Your print failed at 3:12 pm.", so that the
step never reports as shown an ending it does not tell. `wizard/src/seen-endings.js` keeps "seen"
(`createSeenEndings`) and watches for it (`watchSeen`). The sentences are `printer-sentences.js`'s
`ENDING`, `ENDING_AT_PRINTER`, `PRINT_OF`, `CHECK_PLATE`, `NO_REASON`, `LAST_PRINT_ENDED`,
`STARTED_ON_SCREEN`, `PRINTER_WORD_FAILED`, `PRINTER_WORD_STOPPED`, `STOPPED_FOLLOWING`, `GAVE_UP`,
`NOTICE_FIRST` and `NOTICE_TODO`; `ICON.failed`, `HEARD.failed`, `FAILED_AT_PRINTER`,
`LAST_FINISHED`, `LAST_STOPPED` and `WHOSE` are gone. The badge is `.pbadge` in `#pstat`, after
the glyph, drawn by `panel/printer-icon.js`, styled in `css/wizard.css` (`b-failed`, `b-done`,
`b-stopped`).

**The figures.** `NEWS_WINDOW_H` (12, in `page-constants.js`, with `NEWS_WINDOW_MS`) replaces
`LAST_PRINT_NOTE_H`; every module that reads it (`createPrinting`, `createSending`,
`createPrinterIcon`, `detailsOf`, `iconOf`, `createSeenEndings`) takes it as the setting
`newsWindowMs`, which a test sets. `EXACT_WITHIN_S` (40) is the contract's limit of an exact time.

**Rules, as built** (each *proposed* where the design is silent):

- **The end on the page's clock** is the answer's moment less `ended_age_s`; `ended_after` the
  same distance before it as the front server's two times are apart. Exact when at most 40 s
  apart, a span when more, a bound when `ended_after` is `null`.
- **News**: `done`, `failed` or `stopped`, exact, less than the news window since the end, no
  `current` and no state of a print going. The badge also needs an `id` and not seen. A last
  ending that ended at or before `unpairedAt` belongs to an earlier pairing and is left out.
- **The ending's sentence** without the plate and the layer on the icon and the Send step ("Alex
  Chen's print failed at 3:12 pm.", as the design's plate-clear line and screen reader have it);
  with them in the details ("…of 8 instances of Gusset Plate failed at 3:12 pm, at layer 51 of
  74."). An exact time on another day than the reader's is "on Sat 3:12 pm" (`moment`'s `at`), and
  bare in the grey line ("Last print failed Sat 3:12 pm (Alex Chen).").
- **Stops** the design gives no sentence for are the plan's ("Someone stopped Alex Chen's print at
  3:12 pm.", "Sam Rivera stopped a print at 3:12 pm. Someone had started it on the printer's
  screen.", "Someone stopped a print on the printer's screen at 3:12 pm."), and this build's for a
  print started on the printer's screen and stopped by someone not named: "Someone stopped a print
  at 3:12 pm. Someone had started it on the printer's screen."; "You stopped your print…" and "Sam
  Rivera stopped your print…" for the user's own.
- **What failed** is amber under a sentence in the window and grey under the grey line or the
  printer's word alone; PenguinSlicer's note under it is grey. The printer's word alone of a finish
  shows nothing, as the design's rule 3 has no ending for `FINISH` alone.
- **A printer notice** only while `free` with no `current`: in the details "Nothing is printing."
  first, then its three lines in amber, then the last ending's lines; on the Send step the amber
  message above the plate-clear line.
- **The sender's card and note** (`printing.js`) take the time of the status's `last_ending` of
  the same delivery job (`latest.when`): its form on the note and the card's first cell ("between …
  and …" or "before …" under "finished" or "ended", `ENDED_CELL.finishedWhen` and `endedWhen`), no
  "took" for a span or a bound, and the window counted from `ended_after` of a span. Without a
  `last_ending` (a front server of before) they are as built before. `T.ENDED`'s sentences take the
  time with its preposition.
- **No flicker during a deploy** (`printer.js`, `steadyEnding`): an answer without the key
  `last_ending` keeps the last one given, its `ended_age_s` counted on by the seconds between the
  two answers, until two answers in a row lack it.

**Seen.** `watchSeen` listens for `click` and `keydown` on the document in the capture phase,
and for a change of `step` in the store, which sees what the step left showed; each only while
`document.visibilityState` is `visible`. What is on the screen (`onScreen` in `main.js`) is, in
order, the ending the open details show (`printerIcon.endingShown()`), the one the Send step tells
(`sendStep.endingShown()`: the plate-clear line's lead, or the user's own print while its card
tells it), and the user's own while the last-print note of that print shows. Opening the details sees the
ending they show at once (`seen.acted`). `createSeenEndings` keeps entries `{id, group, printer,
badge_ms, seen_ms}` (`printer` the printer object's `id`, else its `name`) in the storage record
`seen_endings` (`{format: 1, entries}`, [What the browser keeps](#what-the-browser-keeps)), read
again at each answer of the printer's status (`refresh`), merged with what another tab wrote before
each write, and pruned when older than the news window. No badge is drawn until the record has
been read once (`known()`), so a reloaded page never flashes the badge of an ending seen. With the
storage refused, seen holds in the tab's memory.

**The page's lines**: `reports.js`'s `endingLine` sends `last_ending_badge_shown` when this browser
first draws an ending's badge (an entry without `badge_ms` or `seen_ms`) and `last_ending_seen` when
it is seen, with `ending_id` and `ended`, once a page load for each, within `REPORTS_PER_MIN`, a
line over the limit held until the limit lets it go (never dropped, since the lines are the log's
count of badges shown and endings seen); any
answer that does not take one (a front server of before answers `400` `front.bad_request`, and a
report is sent once, so a refusal and a lost answer look alike) ends both for the page load.

**Tests.** `tests/printer-last-ending.test.js`: each case of the design's table on the icon, the
details and the Send step at once, from copies of the contract's examples not yet built
(`tests/fakes/last-ending/`, read in Pacific time), with a print going and Not connected; the icon
never reads Failed; Send stays on; every ending's sentence and stop; exact, span and bound; what
failed; the notice; a print no longer followed; an earlier pairing's ending; a malformed one.
`tests/printer-news.test.js`: news ends at 12 hours and at a window a test sets; a span or a bound
is never news; a newer print ends news; a wrong browser clock changes nothing; seen only when
visible and acted on, by a step change too; seen in one tab clears the badge in the others; for
this user and printer only, and pruned after the window; storage refused; storage cleared and a
second browser. `tests/reports.test.js`: the lines once an ending and none after a refusal.
`tests/printer-status.test.js`: a front server of before and an answer without `last_ending`
between two with one. `tests/printing.test.js`: the sender's card and note with a span, a bound,
another day and a window a test sets. In Chromium, `tests_browser/test_printer_icon.py`: the badge
at 320 px beside each word, and gone once seen, across a reload.

### A printer that cannot be connected to

Built against the fake front servers (items 17 to 22 of [By phase](#by-phase)) and joined with
the real front server and relay against the simulated printer, from
[the design of Mon 2026-12-07](../docs/specs/2026-12-07-printer-unreachable-design.md), its
[reference](../docs/specs/2026-12-07-printer-unreachable-reference.md) and the contract's shapes
under [A printer that cannot be connected to](../contracts/wizard-front-server.md#a-printer-that-cannot-be-connected-to).
Every sentence is the design's, word for word, in `wizard/src/outage-sentences.js`, walked by
`tests/user-words.test.js`; the tests copy the expected sentences from the design, never from that
file.

**Where it is.** `wizard/src/outage-model.js` turns the printer object into plain data:
`outageOf` (the case: `connector_needs_restart` whenever the outage's `case` says so, the tenth
case of several printers, which the relay sends with `offline` while the printer connector is
online; otherwise `connector_offline` whenever `state` is `offline`, the outage's `case` with
`unreachable`, `not_known` for a case it does not list or no `outage`); for a printer of the list
(one carrying `printer_connector`) every step and sentence that points to a field or to Unpair
this printer below the details is read with the place in the configuration's Printers section in
its stead (`O.listedText`, `O.LISTED_PLACES`), and no field opens
(`tests/printer-case-several.test.js`); `caseView(printer, {now,
answeredAt, offsetMin})` (`first`, `paragraphs`, `computer`, `steps` each `{text, link}`, `works`,
`open`, `trouble`); `headingLine`; `followedNotice`; `heardOf`, the icon's sentence; `sendLines`, the
Send step's four lines; `moment` and `dateText`, the forms of a time. `printer-model.js`'s `detailsOf`
returns `sub` (the heading's second line), the case's rows (`{note}`, `{heading}`, `{steps}`),
`case`, `trouble` (`{title, lines}`) and `open`; `iconOf` says "Not connected" (`O.NOT_CONNECTED`)
for `offline` and `unreachable`. `panel/printer-icon.js` draws the steps as `ol.pp-steps`, the second
line as the mockup's `.pp-sub`, the grey block `.pp-trouble` and the kept fields `.pp-change`, in
the order rows, fields, troubleshooting details, then Stop following, the pairing form and Unpair.
`connection-change.js` holds Save and the tab's memory; `time-words.js` holds `timeOfDay`, which both
models read.

**Rules settled while building** (each *proposed*):

- **The forms of a time** (the design of the last print and the printer's state, which owns them,
  is not in the repository): the day of the answer "2:15 pm" ("at 2:15 pm"); within
  six days either way "Sat 2:15 pm" ("on Sat 2:15 pm"); else "Nov 28, 2:15 pm" ("on Nov 28, 2:15
  pm"); a date alone "Dec 5"; the browser's time zone; the day decided in that zone.
- **An age is counted from the answer** (`answeredAt - age_s`), a time (`lost_at`, `asked_at`,
  `paired.at`) read as given. "PenguinSlicer last heard from it at …" is `answeredAt - silent_for_s`;
  "for at least 12 minutes" counts on from the answer on the page's clock.
- **A value that is missing.** Each troubleshooting line, and each sentence of a line (the tries'
  two, the ports' two), is left out when its value is not known; the computer's line without the
  same network says only its address ("Computer running the printer connector: 10.0.0.57."). A case
  whose first sentence needs an IP address that is not known (`other_device`,
  `printer_not_accepting`, `no_answer`) uses `not_known`'s first sentence and leaves out each step
  that names the IP address; `connector_computer_moved` without a last connection uses `not_known`'s
  first sentence; `other_device` without the other serial number, or without the paired one, is its
  second form. "That printer was last connected …" and "…last connected there …" are used only
  with the first last-connected sentence; otherwise the case's own last-connected sentence follows.
  A `public` address reads "a public IP address" everywhere, the heading's second line without "IP
  address" before it.
- **A public IP address in the steps**: with `address` `public`, the steps take the form they
  have without an IP address (no step compares the printer's screen with "a public IP
  address"); the paragraphs still name it so.
- **The search's line** only in the four cases that search and for a search of at least 1
  address, "The printer was not found." only
  when `found` is false; the timeout's seconds are `last_try_took_s` when it is above 0, else 5;
  `ping` `answered` without `ping_ms` leaves the line out; `no_route` on a port reads "no route to
  that address", the reason's words.
- **The line about the computer** for `connector_offline`, `connector_computer_moved` and
  `blocked_on_computer` only; the person by `paired.by.name`, "you" never put in its place.
- **The followed notice** is the details' first row, in any state, while `followed.age_s` counted
  on from the answer is under 24 hours (`FOLLOWED_NOTICE_S`).
- **The icon's sentence** is `heardOf`: "PenguinSlicer is not connected to <name>." and the case's
  first sentence (`view.first`), the one sentence of the case, never its last-connected sentence.
- **No flicker** (`printer.js`, `steady`): an answer in `offline` or `unreachable` without an
  `outage` object, after one with one in the same state, keeps the last `outage` and every field
  of this design it lacks but `connection_change`; a second such answer in a row is shown as it is.
- **The page's line** (`reports.js`, `caseShown`): `printer_case_shown` with `printer_case`, once a
  page load for each case, from the details when they are drawn with a case and from the Send step
  when it is shown with one; through the reports' limit of `REPORTS_PER_MIN`, dropped when over it.
- **Not built here:** the sister design's badge and last-print sentence under the troubleshooting
  details of the worked examples.

**Changing the access code or the IP address** (`connection-change.js`,
`createConnectionChange({api, clock, store, printerStatus, offsetMin})`):

- `model().offered` while the printer is paired and its object names an `id`: a front server of
  before gives none, and offers no field. Each field's `line` is `lineOf(key, …)`, its `busy` while
  Save waits, its `off` for a `429`'s `Retry-After` (`PAIRING_RATE_LIMIT_FALLBACK_S` without one).
- `save(key, text)` trims the text, sends `POST /api/printer/connection-change` `{printer: id,
  values: {key: value}}` (one value a Save), and on `202` shows the answer's printer at once
  (`printerStatus.show`) and asks every `PAIRED_POLL_S` for `PAIRED_POLL_FOR_S` at most until the
  change has left `sending` and `collected` (`printerStatus.quickly(until)`, `changeSettled`). The
  drawing empties the field on `{ok: true}`; a refusal keeps it. A refusal's two sentences are the
  line, red, with "How to restart the printer connector" for
  `delivery.connection_change_unavailable`; `delivery.printer_unknown` asks `GET /api/printer` at
  once.
- **The tab's memory**, `mine`: `{id, key, value, address, savedAt, printer, missing, resent,
  replacedBy}`, in the module's closure only; the browser's storage is never given to it. `value` is
  set to `null` (forgotten) at the change's first result for its key or an ended state, at
  `CONNECTION_CHANGE_KEEP_S` after Save, after a resend, at a replacement, a change of group, or a
  printer object with another `id`. `address`, the IP address the user entered, stays for the line.
- **Sent again**: two answers in a row whose `connection_change` is `null` or absent, while `value` is
  held, send `{printer, values, id, entered_age_s}` once, `entered_age_s` the whole seconds since
  Save, at most 600. A resend refused with `delivery.rate_limited`, `delivery.printer_unknown` or
  `delivery.connection_change_unavailable` puts that refusal under the field as Save's refusal
  does (Save off for a `429`); any other failure (a front server without the route, no answer)
  puts "The printer connector did not try this change. Enter it again." there, red. **Replaced**: an answer, or a resend's `202`, whose change has another `id`
  forgets `value` and sets `replacedBy`; the line is then "Alex Chen entered a new access code at
  2:20 pm, after yours. Yours was not sent." until that change has a final result for any value, and
  that change's own line after.
- **The line under a field** (`lineOf`), from the change held (`printer.connection_change`) for the
  field's key: a result first (`applied`, `rejected`, `pending`, `address_silent`,
  `address_other_serial`, `not_this_printer`), else the state (`sending` with `state` `offline` the
  line of a printer connector offline, else "Sending…"; `collected` "Sending…"; `not_collected`,
  `forgotten`, `too_old`). `forgotten` for an IP address, which the design gives no line, is "The
  printer connector did not try this change. Enter it again." A change whose `by.you` is false
  starts with "Alex Chen entered a new access code at 2:20 pm."; its `rejected` is "The printer
  rejected it."; a sentence that names the IP address entered is left out unless this tab entered
  it (`mine.id` equal to the change's).
- **The fields' drawing**: a `.linkish` toggle each ("Change the access code", "Change the IP
  address"); open when the user opened it, else when the case asks (`open`, the access code's for
  `access_code_rejected`); closing the details forgets what the user opened. The form has the
  pairing form's look under its own classes (`.pp-change-form`, `.pp-change-row`), so that the
  pairing form's selectors meet only it; the field a text field with no autocomplete, the place on
  the screen under it, the line under the form, `aria-live` polite, red for a refusal
  (`.pp-change-refused`).

Tests: `tests/printer-cases.test.js` (every case's text and steps, each value present and absent,
the three worked examples and the incident line for line, the followed notice, a front server of
before, a connector of before, no flicker), `tests/printer-connection-change.test.js` (every state
and result under each field, this user's and another's, Save and each refusal, the quicker asking,
sent again after a deploy, replaced, ten minutes, the access code in nothing the page keeps or
sends but the change), `tests/sending.test.js` ("Send is off in every case, with the four lines"),
`tests/reports.test.js` ("printer_case_shown once a case"), `tests/printer-status.test.js` (a front
server of before, and "a printer object with fields it does not know": a page of before meeting
the new fields), `tests_browser/test_printer_icon.py` (`test_not_connected_fits_at_320_px_beside_the_badge`,
and a case drawn at 320 px with its list, grey block and form) and `tests_browser/test_send_printer.py`
(the four lines drawn, the link opening the details). The Node fake answers the route
(`tests/fakes/printer.js`, `connectionChange`, `refuseChange`) from the contract's examples, with
each code of `printer-codes.json` on demand (`refuse('connection_change', code)`); the Python fake
answers only those refusals, a body without a printer and a printer it does not know, and
otherwise the `202` with the printer as it stands, since no browser test sends a change. The
joined suite's `tests/test_browser_printer_unreachable.py` shows a case and a change through the
real front server, relay and printer connector.

**As built, several printers** (stage 2 of the plan before other Onshape groups, Thu 2026-12-17).
Against a front server of now:

- **The printer and the printer connector by name.** The sentence functions that name a printer or
  a printer connector take `names` (`{printer, connector}`) as their last argument, and
  `namesOf(printer)` (`src/outage-sentences.js`) gives them for a printer of `GET /api/printers`,
  which carries `printer_connector`: the printer's and the printer connector's names in place of
  "the printer" and "the printer connector", never in quotation marks. A printer of `GET /api/printer` (a front server of
  before) keeps "the printer" (`NO_NAMES`).
- **No IP address outside a printer's own screen.** The printers list carries no address, so the
  outage's sentences take the forms they have without one; the list read from a front server of
  before leaves every address out (`withoutAddresses`, [The printers list](#the-printers-list)).
- **Where the change is made.** The printer details of several printers hold no connection fields:
  a change of the access code or the IP address is made on the printer's screen of the Printers
  section, one Save with the printer's other changes ([The Printers section](#the-printers-section)),
  with the same `lineOf` and the same keeping of the typed value. With one printer from a front
  server of before, the details keep phase 5's fields. The joined
  `test_browser_printer_unreachable.py` makes its change on that screen.
- The case lines, the Send step's four lines and the followed notice read the chosen printer, since
  the printer's status follows the printers list for the plate's target.

**As built, a Prusa** (Tue 2026-12-29, [the contract's "Prusa printers"](../contracts/wizard-front-server.md),
and the joined suite's `test_browser_prusa.py`). `src/printer-kind.js` holds what differs by kind: `kindOf(printer)` (no
`kind` is `bambu`), `VALUE_KEYS`, `asSent` (a password is not trimmed), `PRUSA_MODELS` (the models a person chooses
from), `modelOfPrusa(model)` (its name in that menu, without "Prusa"), `hasRaspberryPi(model)` (the MK3S+ alone, whose texts name it), `addsPrusa(connector, model)` (the
word of `adds`, an unknown one `not_known`, null from a front server of before) and
`lacksPrusa(texts, connector, word, model)`, the sentence with its link for each word but `yes`, from
`CANNOT_ADD_PRUSA` or `CANNOT_USE_PRUSA`.

- **Add a printer** (`add-printer-task.js`): `setKind` (`bambu` or `prusa`, the menu Kind of printer),
  `setPrusa` (a model of Prusa, the menu Model, drawn for a Prusa only), `setConnector`, and the task's
  `kinds`, `prusa` (null until a model is chosen, when `canAdd` is false), `keys` and `lacks`. With no model
  chosen `lacks` is told only when the printer connector can add none of `PRUSA_MODELS`, by the word of
  `adds.prusa`, and its `others` are those that can add every one. The task reads the printers list as it changes, so a printer connector that
  can add one brings the fields. `kind` is sent for a Prusa only, and `model` for
  any but the MK3S+. A fitted nozzle that does not tell its flow is the listed one of its size (`defaultNozzle`,
  `nozzleField`).
- **The printer's screen** (`printer-form.js`): `KEYS` by kind; `409 delivery.connector_lacks_kind`
  from the three values is the state `lacks_kind`, and the values are asked for again once the list
  says `yes`. PrusaLink refuses the username and the password together: the line is shown once.
  `stated_model` is one of its amber lines.
- **The cases** (`outage-model.js`, `prusaView`, sentences in `src/outage-prusa-sentences.js`):
  `connector_lacks_kind` comes with `offline` and `prusalink_without_printer` with `unreachable`.
  `printer.js` puts the word of `adds` on each Prusa of the list as `connector_adds`, from which
  the first is told. A Prusa has no troubleshooting details.
- **Download** asks `file?as=printer` for every printer; when the summary's `printer_file` is
  `gcode` the name loses `.3mf` and the notification gives no size.
- **The print card** (`printing.js`, `trackSteps`): no Preparing on a Prusa's track.
- Tests: `tests/printer-prusa.test.js`, `tests_browser/test_prusa_printer.py`.

### Pairing a printer

Someone starts the connector on its computer, which shows a pairing
code of eight letters and digits ("B6MQ-DN77"); any signed-in user of the group types it into
PenguinSlicer, from any computer. The code is good for fifteen minutes and one use. The **pairing
form** is in the printer details only: one field, "Pairing code", taking capitals or small letters
with or without the hyphen; a **Pair** button; a link, "How to pair a printer", to the
documentation page `/docs/set-up-a-printer` (`PAIRING_GUIDE`, from `DOCS_LINKS`; fake 22), in a
new tab. The Send step's message with no printer paired links to the same page
and opens nothing in the panel ([When Send is not offered](#when-send-is-not-offered)). Pair sends
`POST /api/printer/pairing` with `{"code": …}`.

| Answer | What the user sees |
|---|---|
| `201` with the printer, `state` `not_heard_from` | The form goes; a notification: "Paired with Shop H2S. Everyone in 6238 (Popcorn Penguins) can now send to it."; the icon shows the grey dot and "…" until the connector first reports, within a few seconds; meanwhile this tab asks `GET /api/printer` every `PAIRED_POLL_S`, for `PAIRED_POLL_FOR_S` at most ([The printer, from phase 5](#the-printer-from-phase-5), "As built, the printer's status") |
| `404` `delivery.pairing_code_unknown`, printer delivery's one report for every wrong code | At once, in red under the field, its sentence: "No printer connector is showing that code right now. Check the code and try again in a moment." |
| `409` `delivery.already_paired` | In red under the field, its sentence: "The configuration already has a printer paired, Shop H2S. Unpair Shop H2S in the printer details first, then type the new code."; the page asks `GET /api/printer`, which shows the printer paired by the other page |
| `429` `delivery.rate_limited`, with `Retry-After` | The field and the button off for the `Retry-After` seconds, with printer delivery's sentence: "Too many wrong codes. Wait a minute, then try again." |
| A wrong-code answer to a pairing the page had sent before | The page asks `GET /api/printer`; if the group now has a printer paired, it shows the success |

**Unpairing.** **Unpair this printer**, at the bottom of the printer details and nowhere else,
asks in a confirmation: "Unpair Shop H2S? Nobody in 6238 (Popcorn Penguins) can send to it until it
is paired again." with **Unpair** and Keep, and sends `DELETE /api/printer/pairing`; after it the
icon says No printer. While a print PenguinSlicer is following is going on the link is off, with the
line "Shop H2S is printing; unpair it when the print has ended." Any user of the group may pair and
unpair. An unpairing refused all the same, `409` `delivery.unpair_while_printing` (a second page,
or a print that started a moment before), shows its sentence under the link, which stays off, and
the page asks `GET /api/printer`.

Built meanwhile, each on printer delivery's recommendation as the contract fixes it: ten wrong
codes a minute for each user, the sentence shown as it is
([The limit on wrong pairing codes](README.md#the-limit-on-wrong-pairing-codes)); the relay's
refusal of an unpairing during a print, the refusal of a second code while paired, and a pairing
whose connector never finishes, which reads `not_heard_from` with `pairing` `awaiting_connector` for
fifteen minutes and then `no_printer`, the pairing form coming back
([Open items of the other guides](README.md#open-items-of-the-other-guides-that-would-change-the-panel)).
Open, for the how-to page only: what the printer's required mode costs a group
([The printer's required mode](../delivery/README.md#the-printers-required-mode)); the page states
the requirement as printer delivery's guide does.

Tests: each answer of the table; the field accepts "b6mq dn77" and "B6MQ-DN77"; a lost answer
followed by a wrong-code answer shows the success when the printer is paired; Unpair asks, is off
during a followed print with its line, and leaves No printer.

**As built.** `wizard/src/pairing.js` (`createPairing`) makes the requests and keeps what the form
and the link show; `panel/printer-icon.js` draws them below the details' rows, the form with no
printer paired and Unpair this printer with any other state, both built once and kept (the rows
above them are drawn afresh in a `.pp-main` that adds nothing to the layout), so that a code being
typed, and the focus in its field, outlive each answer of `GET /api/printer`. Settled while
building (each *proposed*):

- **The form** (designed here: the mockup never drew it) is the label "Pairing code", then the
  field (`#pp-code`, no autocomplete, capitals offered on a touch keyboard) and Pair (a small blue
  button) on one line, then a red line under them (`.pp-error`, `role="alert"`, the field's
  `aria-describedby`). It stands under the details' line "PenguinSlicer needs to be paired with a
  printer. How to pair a printer", which keeps the mockup's link where item 3 put it. Pair is off
  while the field holds no letter or digit; Enter in the field is Pair. The code is sent as typed,
  trimmed, since the front server and the relay read it as printer delivery does.
- **Each answer:** `201` puts the answer's printer on the icon at once (`printerStatus.show`),
  notifies "Paired with Shop H2S. Everyone in 6238 (Popcorn Penguins) can now send to it." and asks
  the status at once (`refresh`); the form goes with the `no_printer` state, its field emptied. A
  `201` whose `printer` the page cannot read (`isPrinter`) waits for the next status answer
  instead: a printer there is the success, named as the status names it; none is
  `wizard.bad_answer`'s line under the field, with no notification. A
  refusal is its `message` and `remedy` as one line under the field; typing takes it away, except
  a rate limit's. `409` `delivery.already_paired` also asks the status. `429`
  `delivery.rate_limited` turns the field and Pair off for its `Retry-After` (`retryAfterS`, from
  the module that makes every request, or `PAIRING_RATE_LIMIT_FALLBACK_S`), then takes the line
  away. While Pair waits for its answer it is off and busy and the field keeps its focus and text.
- **The recovery after a lost answer:** the module that makes every request sends a pairing again
  when its answer is lost (`onAttempt` counts the attempts); a `404`
  `delivery.pairing_code_unknown` to a pairing sent more than once waits for the next answer of
  `GET /api/printer` (`refresh()`, which resolves with it) and shows the success when its `state`
  is not `no_printer`, else the wrong-code line.
- **Unpair this printer** is a `.linkish` button under a hairline at the bottom of the details. It
  asks in the panel's confirmation ("Unpair Shop H2S? Nobody in 6238 (Popcorn Penguins) can send to
  it until it is paired again.", Keep and Unpair); a click in the confirmation does not close the
  details, and Escape in it keeps. `200` puts the answer's printer (No printer) on the icon at once
  and asks the status. It is off while `current.from_penguinslicer` is true, with the line "Shop
  H2S is printing; unpair it when the print has ended." (a print started at the printer does not
  hold it); a refusal (`delivery.unpair_while_printing`, which also asks the status, a rate limit,
  any other) is its line under the link, in red, the link off, until the details close; a rate
  limit's stays, and the link off, until its `Retry-After` (or `PAIRING_RATE_LIMIT_FALLBACK_S`)
  has passed, the details closed or not.
- A change of the configuration in use takes away the form's line and an unpairing's refusal; a rate
  limit's wait, the user's own, stays, on the form and on Unpair. An answer to a pairing or an
  unpairing that arrives after the configuration in use changed is about the other configuration's printer: the
  page takes nothing of it (no notification, nothing put on the icon, no line) and asks the status of the
  configuration in use; a rate limit's answer is the exception, its wait kept as the user's.

Tests: `tests/pairing.test.js` (each answer, the code as typed, the busy form, the recovery after a
lost answer both ways and a resend answered `201`, the rate limit's wait on the fake clock with and
without a `Retry-After`, the group's name, Unpair's answers and when it is off, a change of group,
and an answer arriving after one)
and `tests_browser/test_pairing.py` in Chromium (the form at each width, pairing in small letters
and in capitals, a wrong code with the focus kept, already paired, the rate limit's wait, a code
and its focus outliving a status answer, the field found empty with Pair off when the form comes
back after a pairing and an unpairing in the same page, the Send step's link opening the details on the field,
Unpair's confirmation with Keep and Escape, Unpair confirmed, off during a followed print, and its
refusal).

**From stage 2** of the plan before other Onshape groups, a front server of now answers the
pairing routes `404`, and pairing is Add a printer connector then Add a printer in the Printers
section ([The Printers section](#the-printers-section)); the printer details of several printers
hold no pairing form and no Unpair. This section's form and Unpair serve only a front server of
stage 1 or before, which is how their tests run (`printers_before=True`, and in the fake front
servers `pairingRetired` / `pairing_retired` off).

## When a user comes back

A page that has lost what it had in memory (a refresh, a closed and reopened panel, a laptop opened
after lunch) reads its plate from the browser's storage
([Which plate a tab shows](#which-plate-a-tab-shows)), asks `GET /api/slices/<slice>` about the
plate's slice job when it has one and, from phase 5, `GET /api/printer/mine`, and opens where the
user will want to be. The rows are tried in order; the first that applies decides.

| What the page finds | Where it opens, and what it says | Mockup |
|---|---|---|
| The plate's slice job has a delivery job in `/api/printer/mine` (`live`, or `last_print`), running or ended, and its sliced file is still kept (phase 5) | The Send step. While it runs, a notification: "Back where you were. You had sent your plate to Shop H2S before you left; its progress is below.", which goes when the print ends. After it finished: the last-print note. After it failed: the failure on the print card. Send is enabled again for the same sliced plate while its sliced file is kept | [decision 46](../docs/mockups/print-wizard/DECISIONS.md#coming-back-to-running-work), departed from |
| Parts, and no slice job | The stored step (Parts, Settings or Layout), with the plate as it was. Nothing is said | [decision 47](../docs/mockups/print-wizard/DECISIONS.md#coming-back-to-running-work), departed from |
| `queued` or `running` | The Preview step with its progress; a notification: "Back where you were. Your plate was still slicing when you left; see below." | [decision 46](../docs/mockups/print-wizard/DECISIONS.md#coming-back-to-running-work) |
| `done`, with `sliced_file` | The Preview step with the result; a notification: "Back where you were. Your plate was sliced and ready to send when you left." | [decision 46](../docs/mockups/print-wizard/DECISIONS.md#coming-back-to-running-work) |
| `failed`, with an error other than `front.sliced_file_expired` | The Preview step with the failure's message, as if the page had stayed open | |
| `cancelled` `replaced` | Follows the later slice job of the same plate, whose id the stored plate already holds | |
| `cancelled` `shutdown`, or `404` `front.slice_unknown` for a slice job submitted less than `SLICED_FILE_KEEP_S` ago (the slice service restarted) | The Preview step. The page uploads the parts again and submits the plate again by itself with a new `submission_id`, and the slicing card starts from the beginning | None: designed in the guide |
| `failed` with `front.sliced_file_expired`, or `404` `front.slice_unknown` for a slice job submitted more than `SLICED_FILE_KEEP_S` ago | The stored step, with the parts, the layout and the settings as they were. If that step is the Preview or the Send step, the expired message stands in place of the result, with **Slice again**, and the page does not slice again by itself. From an earlier step, entering the Preview step slices | [decision 48](../docs/mockups/print-wizard/DECISIONS.md#coming-back-to-running-work), departed from |

- The page tells the two "unknown" rows apart by the time it kept when it submitted, not by
  anything the front server says.
- A plate with a print is held by the first row longer than two hours from its slice, since a
  print keeps its sliced file until two hours after the print ends.
- A stored plate outlives its sliced file: the sliced file lasts two hours, the stored plate 12
  hours from its last use. A returning page never empties the plate.
- A page that reloads itself for a new version is a returning page that says nothing
  ([Reloading for a new version](#reloading-for-a-new-version)), and so is a page brought back
  by its own sign-in trip ([Signing in and signing out](#signing-in-and-signing-out)).
- Work does not follow a user to another computer or browser, nor between Onshape's panel and a
  tab: there the wizard opens empty.

### The user's last print

When the user's own print ends, the **card of the last print** stands at the top of the Send
step, above the Send of the same plate or of a new one (the owner's testing of Sat 2026-12-05,
departing from decision 60's line there), and, when the user comes back on another step, the
**last-print note**, "Your print finished at 11:25 am.", one line on whichever step opens, until the
user leaves that step. Both go when the user sends another plate or `NEWS_WINDOW_H` (12 hours,
the news window) after the print ended, whichever comes first
([decision 60](../docs/mockups/print-wizard/DECISIONS.md#the-users-last-print-version-7)); the
finish time is `last_print.ended_at`, or, once the status gives the same delivery job's
`last_ending`, its honest time, with the window counted from `ended_after` of a span
([The last print's ending](#the-last-prints-ending)). From PR-10 every ending of the user's print is the card and
the line (a print that failed, stopped or ended while the printer waited, below); the
returning page opens on the Send step for it while its sliced file is kept. The first row applies only to a print
`GET /api/printer/mine` names, which is never one sent under an earlier pairing nor any while no
printer is paired ([the contract](../contracts/wizard-front-server.md), `last_print`): `find()`
then finds nothing and the rows below decide.

Tests: every row of the table reached on purpose with the fake front server, the rows' order
checked (a plate with an ended print and an unknown slice job submitted three hours ago opens on the
Send step); the "unknown" rows split at exactly two hours on the fake clock; an expired plate on the
Preview step shows the message with Slice again and keeps parts, layout and settings; the last-print
note goes at 12 hours and on the next send.

**As built, the last-print note** (item 8 of [phase 5](#phase-5-the-real-printer)). The note is the
mockup's `#last-print` line (`index.html`, at the top of the panel's body above the notifications,
its green tick the style sheet's), drawn by `panel/print-card.js` from `printing.model()`'s `note`
and `noteShown`. Settled while building (each *proposed*):

- **Which print.** The user's latest delivery job known to have ended, from three sources: the final
  report of the delivery job the page follows (its end the moment the report arrived), `last_print`
  of `GET /api/printer` when its `sender.you` is true (its `delivery` and `ended_at`, which replace the
  page's moment for the same delivery job; the ending read from the final report, which carries the
  stages seen, is kept over `last_print`'s), and `last_print` of the opening's
  `GET /api/printer/mine`. Another user's `last_print` says nothing of the user's own.
- **One line for how it ended** (PR-10, `endedLine` in `printing.js`; `T.ENDED`), in the browser's
  time: "Your print finished at 8:42 pm." (`done`, the note as before, its tick, no Details);
  "Stopped by you at 8:50 pm.", "Stopped by Alex Chen at 8:50 pm." and "Stopped at the printer at
  8:50 pm." (`cancelled` with `stopped_by`, or `last_print.ended` `stopped`, never "Sending
  cancelled"); "The print failed at 8:50 pm." (`delivery.print_failed`) and "The print ended at
  8:50 pm while the printer waited." (`delivery.print_ended_while_waiting`), each followed by the
  printer's sentence of `printer_fault` quoted with its code; any other failure (before the print)
  its error report's own message and remedy. Every line but a finish is the ink colour with no
  tick (`.last-print.ended`, `css/wizard.css`), with the layer reached, the stages seen (their
  stable names, words split at the underscores: `T.STAGE_WORDS`, *proposed*) and the fault's code
  under folded Details, and Slice again when the error's `action` is `slice_again`. A real cancel
  and a print no longer followed or given up have no line and take an earlier one away. The line
  is the sender's only: a user who did not send the print sees the card go and Send come back.
- **When it goes.** The news window (`newsWindowMs`) after it ended, on the fake clock, at the moment itself;
  when the page's send is accepted (the delivery job is then never shown again); and, hidden, while a
  print of the user's own goes on (the followed delivery job, the status's `current.sender.you`, or a
  `live` named by the opening's `GET /api/printer/mine` until the status first answers).
- **Where it shows.** The line on the step the page opened on, but the Send step
  (`printing.start()`, once coming back has decided where the page opens), until the user leaves
  that step, as the mockup's `lastNoteOn` does, the page's own reload included (`noteShown`). On
  the Send step, the card of the last print instead (below).
- **The card of the last print** (the owner's testing of Sat 2026-12-05; `endedCard` in
  `printing.js`, `printing.model().outcome`, drawn by `print-card.js` into `#send-ended`). The same
  print as the line, shown and gone with it: `{kind, head, what, bar, cells, fault, todo, details,
  sliceAgain, samePlate}`. Its head (`T.ENDED_HEAD`, from `endedLine`'s `head`): "Print finished",
  "Print failed", "Print ended while the printer waited", "Stopped by you", "Stopped by Alex Chen",
  "Stopped at the printer", "Print stopped", or for a failure before the print "Print not started"
  (`T.ENDED_HEAD.notStarted`, its error report's message and remedy as `todo`, no "took",
  `printed` false), with a
  round mark (`.pc-mark`: ✓ on `--ok`, ✕ on `--danger`, ■ on `--muted`) and a pale green or pale red
  edge (`.print-card.ended.done`, `.failed`). `what`: the status's `last_print.description`, else
  the delivery job's instance count (`T.PLATE_ON`), on the printer's name (`T.PRINTED_ON`). A full
  green bar for a finish only. Cells (`T.ENDED_CELL`): when it ended ("finished at" or "ended at"),
  how long from `sent_at` to the end ("took", when at least a minute), the layer reached of a print
  that did not finish, and "sent at". The printer's sentence in an amber message, the remedy of a
  failure before the print (`.pc-todo`), Details with the stages and the code (the layer being a
  cell), Slice again. What each source knows is kept for the same delivery job (`ended`'s `about`:
  `sentAt`, `slice`, `instances` from the followed job or `GET /api/printer/mine`, `description`
  from the status), so the card is whole across a reload. `samePlate` (its slice the plate on the
  step) gives the heading over sending again: "Print it again" ("Send it again" when the print
  never started), else "Next print" (`T.PRINT_AGAIN`, `T.SEND_AGAIN`, `T.NEXT_PRINT`,
  `#send-again`). "Took" is the time from `sent_at` to the end, so it holds the upload and the
  printer's preparation.
- **Unpairing** (*proposed*, batch printer-fixes-wizard). A status whose `state` is `no_printer`
  drops the latest print, and `printer.js` keeps `unpairedAt` in `printerStatus` (the answer's
  moment, renewed by each such answer, kept by the answers after it, forgotten with the group).
  A print that ended at or before it is never the note, and `detailsOf(printer, {unpairedAt})`
  and `iconOf` leave out every line and the badge of a `last_ending` that ended at or before it
  (`newsOf`): the ending's sentence, the grey line "Last print failed…" and the line of a print no
  longer followed. A page opened only after a new pairing never sees the earlier print:
  the contract's `last_print`, in `GET /api/printer` and `GET /api/printer/mine`, names only a
  delivery job sent under the pairing that holds now (batch printer-closing-leftovers).

Tests: `tests/printing.test.js` (finished, its time replaced by the status's, at 12 hours and at the
next send, from the status and never another user's, hidden during a print of the user's own, at the
opening on the step that opened and gone once it is left, hidden by a `live` at the opening; the
card of the last print from the followed delivery job, for each ending, and across a reload from
`GET /api/printer/mine` and the status, with another plate on the step) and
`tests_browser/test_print_card.py` (the card at the top of the Send step, on no other step, gone
12 hours after).

**As built, phase 2.** `comeBack` in `wizard/src/slicing.js`, started once the page has opened on a
stored plate (`createSlicing`'s `back`, which `main.js` resolves from the opening, `{quiet}` true for
the page's own reload and for a load its own sign-in trip brought back, `signIn.cameBack()`) and before the first entering of the Preview step is worked out, so that
entering the step never submits what coming back has decided. A stored slice counts only when it is
of the plate as it stands (its fingerprint the plate's now); otherwise the plate has no slice job
(the second row), and a plate stored on the Send step with none opens the Preview step, which
slices it. With one, the page asks `GET /api/slices/<slice>` once (retried like any request) and
opens: on `queued` or `running` the Preview step, the slicing card from that report and its
progress stream, and the notification `BACK_SLICING`; on `done` the Preview step with the result
and `BACK_SLICED` (the mockup's words, `wizard/src/slicing-sentences.js`, kind `info`); on `failed`
the Preview step with the failure, nothing said and nothing submitted on entering the step; on
`cancelled` `shutdown` the plate submitted again by itself, the card saying the slice began again
when the report's `elapsed_s` is above 0 (a slice still waiting had never begun); on
`front.sliced_file_expired` (as a `failed` report or a refusal) and on `404` `front.slice_unknown`
from two hours after submitting, the expired message on the Preview and Send steps with Slice
again, and on an earlier step nothing until entering the Preview step slices; `front.slice_unknown`
before the two hours, the Preview step and the plate submitted again by itself; any other refusal,
or an answer that is not a progress report of this slice job, the Preview step with that error
report or the wizard's `wizard.bad_answer`. Two choices the table leaves open: a `cancelled`
`replaced` answer, which can reach a returning page only when the acceptance of the later slice
job was lost to the refresh, submits the plate as it stands again (the stored plate names no later
slice job to follow), with no line about a restart; and the parts are uploaded again, when the
slice service restarted, through `slice.part_missing` as for any submission
([Submitting a plate](#submitting-a-plate)), never ahead of it, so that a slice service that kept
its part store is sent nothing twice. The page's own reload or sign-in trip (`quiet`) says nothing and stays on the
step it was on, whatever the row of a slice job; the slice is followed, shown or found expired there
as above. The Send step with no slice of the plate as it stands opens the Preview step, the page's
own reload included, since the Send step has nothing to send. An answer is a progress report of
this slice job only when it holds the contract's required `job`, `state`, `elapsed_s` and
`sequence`, and its `job` is the stored slice's id: a report of another slice job is never shown
as this plate's. A progress report of this slice job whose `state` is none of the contract's five
is an answer the wizard cannot use: the Preview step with `wizard.bad_answer`. The answer is used
only when it is still the page's latest decision and the plate still stands as it was asked about:
a slice decided meanwhile keeps the newer slice, and a plate changed meanwhile (a retried asking
takes seconds, during which the user may drag an instance) counts as one with no slice job, so a
late `done` never shows a changed plate as sliced.

Tests: `tests/coming-back.test.js`, a first page submitting the plate and a second opening on the
same stored plate as a refresh does, reaches each row of phase 2: still running and waiting behind
others, finished (from the Parts and from the Send step), failed, expired from an earlier step (and
entering the Preview step slicing) and on the Preview and Send steps (from the Send step, moving to
the Preview step slicing nothing by itself), unknown at 1 ms under two
hours and at exactly two hours, asked to stop, replaced, another refusal, an answer that is not a
progress report, a progress report of another slice job, one without `job` or `elapsed_s`, one of
this slice job in a state the contract does not name, no slice
job on each of the first three steps, a plate changed since its slice, the Send step without a
slice (also on the page's own reload), the page's own reload on the Layout, Send and Preview steps,
the asking retried quietly, a plate changed and a slice decided while the asking is answered, and an opening that throws leaving no rejected promise of coming back's
own (the opening's failure is reported once, by `endOpening`). Mutating the first entering's check (the Preview step submitting what
coming back left) fails six of them. `tests_browser/test_coming_back.py` refreshes a sliced tab in
Chromium and sees the Preview step with "Back where you were". The printer's row and the last-print
note are phase 5's, below.

**As built, phase 5** (item 8 of [phase 5](#phase-5-the-real-printer)). `comeBack` asks
`GET /api/slices/<slice>` and, beside it, the printer's row through `createSlicing`'s `printer`
(`printing.find(slice)` and `printing.resume(found, {quiet})`, which `main.js` joins): `find` reads
`GET /api/printer/mine` once for the opening, after the printer's status has first answered and
never against a front server without the printer's requests, and finds `live` when its `slice` is
the plate's slice job, else `last_print` when its `slice` is and its final report's
`sliced_file_kept` names a moment still to come. Found, the row decides whatever the slice job's own
answer (done, failed, expired or unknown): the sliced plate is shown as sliced, its details from a
`done` answer or else asked of `GET /api/slices/<slice>/summary`, a refusal of which changes nothing;
the page opens the Send step (the page's own reload, `quiet`, stays on its step and says nothing);
`live` is followed on the print card with the notification "Back where you were. You had sent your
plate to Shop H2S before you left; its progress is below." (kind `info`), which goes when the print
ends; a `last_print` that finished gives the last-print note, one that failed the failure on the
print card, and one cancelled or no longer followed nothing more, each moving the sliced file's
keeping by its `sliced_file_kept`. Not found, the rows of phase 2 decide as before. `comeBack` waits
for both answers before it decides, so the phase 2 rows wait for the printer's first status answer
and `GET /api/printer/mine` as well as for `GET /api/slices/<slice>`: a slow or retried
`GET /api/printer` delays the returning page's step by as long (not measured; the printer's row must
be known before a phase 2 row may show, since it wins over all of them).

Tests: `tests/coming-back.test.js` (the printer's row from each of the four steps, its order before an
unknown slice job submitted three hours ago, before an expired one and a failed one, the summary
refused as expired, unknown or a bad request with the Send step kept, the page's own reload, none
found) and `tests/printing.test.js` (`find` each way, against a front server without the
printer's requests, and `resume` of a running print, quietly, and of one that finished or failed);
`tests_browser/test_print_card.py` refreshes a tab whose plate is printing, left on the Layout step,
and sees the Send step with the card and "Back where you were".

## Reloading for a new version

Every answer carries `X-PenguinSlicer-Version`, and a progress stream its `version` event. Versions
are compared by the part before the hyphen. A page that sees a version newer than its own reloads
itself, and never refreshes under a person who is looking at it or touching it. It reloads at only
two moments:

- when the user moves between steps of the wizard, where the panel is redrawn anyway; or
- when at least `RELOAD_IDLE_S` (120 s) have passed since the user last interacted with the page (a
  pointer movement, a key or a scroll).

In either case it waits while a request of its own is pending; an open progress stream does not
count, since the reloaded page reconnects and is told the latest report at once. A page that sees an
older version does nothing. Until it reloads, the older page goes on working against the newer
front server, which the contract requires of every change; the page fetches every file of its own
code when it loads and nothing later by name.

**Never when the reload would lose work.** The page does not reload while the tab's plate holds a
part whose bytes the browser refused to store (`saved: false`, kept only in the page's memory; the
next load's `storage.begin` drops it), while the browser's storage is refused altogether, or while
the plate's last write was refused. It stays on its version and asks again at the next moment (the
next move between steps, or 120 s after the next input), and reloads at the first one at which the
work is stored: the unsaved part removed, or Remove all parts confirmed. The check is made after every write
asked for so far is done, so a write refused at the last moment counts. Nothing is said: the part's
amber line already says a refresh will lose it.

**What the user sees:** nothing. No message and no "Back where you were", because before reloading
the page notes in the tab's own storage that the reload is its own (`penguinslicer.self_reload` in
the tab's `sessionStorage`, through the tab seam: in the tab and not in the shared records, so that
another tab opening at that moment never takes it as its own), and the next load clears it. The page reopens on the step it was on (but for the Send step with no slice of the plate as it stands, which opens the Preview step, as for any load), in advanced settings if advanced
settings was open, with the parts, the layout, every change, a running slice's progress and a print's
progress. What starts afresh is only what lived in memory: advanced settings' sections and setting
groups all open again, the 3D views at their starting camera, the Layout step's selection cleared,
the layer bar at the top layer, open joined boxes and notifications closed. Keep that list short.

Tests (fake clock; the fake front server announcing a newer version): no reload while a request is
pending, and a reload once it is answered; with no input, a reload at exactly 120 s and not at
119.9 s; a step change reloads at once; an open progress stream does not hold the reload; an older
version does nothing; no reload while a part is unsaved or the storage refused, and a reload at the
first moment after; the mark waits for a write still being made; after the reload, the stored step
and advanced settings reopen and no notification shows; a page loaded from the previous release's code runs against the new fake front server (from
the second release on: item 19 of [By phase](#by-phase)).

**As built.** `createReloader` in `wizard/src/reloading.js`, joined in `main.js` to every answer's
version through the module that makes every request (`onVersion`, and `heard` for a stream's
`version` event), to the user's pointer movements, presses, keys, wheel and scrolls on the window,
to the store's step, and to `onSettled`, which the module that makes every request tells each time
its last pending request ends (a request waiting between attempts or for Try again is pending; a
progress stream is pending only until its headers arrive). `isNewer` compares the part before the
hyphen of two versions of the contract's form, and a version of any other form, the page's own
included, is never newer, so a page that does not know its own version never reloads.
`RELOAD_IDLE_S` is in `wizard/src/page-constants.js`. A move between steps made while a request is
pending reloads when the last request ends, unless the user has interacted since the move (then the
next moment does: 120 s without input, or the next move). The reload waits until every listener of
the move has run, so that the step moved to is among the writes `markSelfReload` (the storage
module) waits for. Once every write asked for is done, `markSelfReload` reads `reloadKeepsWork()`
(the storage open, the plate's last write stored, no part kept only in memory): when it holds, it
sets the tab's mark and resolves to `true`, and the location seam (`reloadPage` in
`wizard/src/seams/location.js`) reloads; otherwise it sets nothing and resolves to `false`, and the
reloader makes no reload and waits for the next moment. A `markSelfReload` that rejects leaves it
unknown whether the work is stored, and is treated as `false`: no reload, and the next moment asks
again. The next load's
`storage.begin` reads and clears the mark, and the opening passes it to coming back as `quiet`.
The preview's worker is started when the page loads and kept until a sliced plate is shown, each
worker taken starting the next (`warmPreviewWorker` in `wizard/src/seams/preview-worker.js`), so that
its code is fetched while this release's files are served: without it, a page loaded before a
deploy could not draw its first preview, the new front server answering `404` for the old file.
Tests: `tests/reloading.test.js` (the moments of the tests above, a request retried past the
120 s, a step change answered after the user moves again, a stream's `version` event, the reload made
once, the order of the writes, a reload held while it would lose work, made at the next moment
after, and one held while the check of the work fails, made at a later moment whose check passes), `tests/storage.test.js` (the mark told to that tab's next load alone, once; the mark waiting
for a write held open; `reloadKeepsWork` with a part refused and removed, a part refused and Remove all parts
confirmed, the plate's write refused and stored again, and the storage refused; no mark while the work would be lost, read after the
writes), `tests/coming-back.test.js` (the quiet reopening on the stored step, the Send step with no
slice included), `tests/settings.test.js` (advanced settings reopening on any load of a plate stored on
the Settings step with it open, the page's own reload included), and `tests_browser/test_coming_back.py` in Chromium: a newer version reloads the page at
a move between steps, on the step it moved to, with nothing said; and a page whose files the front
server no longer serves still draws the layer preview.

## What the browser keeps

The browser's storage is the record of a user's parts and plate; nothing on a server is. It is
IndexedDB, since a page's simple key-value storage holds only a few megabytes: the database
`penguinslicer`, one object store `records` keyed by strings, reached only through the storage seam
(`openIndexedDb` in `wizard/src/seams/browser-storage.js`). Every read and write goes through one
module, the storage module (`createStorage` in `wizard/src/storage.js`), so that a refusal is handled
in one place. Each change is written at once, in the order asked, so a refresh at any moment loses
nothing and the last change is the one kept.

**A plate for each tab.** Each tab works with its own stored plate, keyed by its `plate_id`; a part
added in one tab never appears in another, and one tab never writes over another's work.

| Record | What it holds | Kept until |
|---|---|---|
| `plates/<plate_id>` | `format` (1); the user's `user.id` and `group`, the configuration the plate's target is of; the parts (each part's `sha256`, `units`, `name`, `quantity`, part `record`, null until its upload is answered, whether its bytes are `saved`, and, while it has any, its own `changes` and `raft_sets` in the form of the plate's, which no screen sets yet: only Claude does); the layout (`instances`: each instance's part, rotation and position); the `settings` (`filament` and `profile` by name, `config_filament_id` and `config_profile_id`, the configuration's ids of the two or null where it names none, every change in `changes`, and in `raft_sets`, while there are any, the names of the changes [Raft](#bed-adhesion) gives their value); the `slice` (the slice job's id, `submission_id`, fingerprint and the time submitted); the `step`, and whether `advanced` mode is open; `last_used_ms`; from stage 2, once set, the plate's `target` (`{printer, name, model}` or `{printer_type: {printer, nozzle_flow}}`), the nozzle chosen `nozzle` (`{diameter_mm, flow}`), `nozzle_preselected` (true while that nozzle is the one chosen by default and not the user's pick; absent on a plate written before it was kept, read as false), `build_plate` (a word; null on a new plate, absent on one written before it was kept, read as `textured_plate`) and `slices` (`{"<printer>|<nozzle_flow>": <slice id>}`, `sliceKey`), which the storage module offers (`setPlateSlice`) and nothing writes yet | The plate is dropped |
| `lastPrinter/<group>` | The printer id of the user's last accepted send in that configuration, written by a page of before and only read (`lastPrinter`), while the front server names no last printer ([Which printer a plate is for](#which-printer-a-plate-is-for)) | Cleared with the user's work |
| `part-bytes/<plate_id>/<sha256>.<units>` | One part's bytes, exactly as they arrived | The part is removed, or its plate dropped |
| `uploadUnits` | How STL files are read | The user changes it; cleared with the user's work |
| `currentGroup` | Written by a page of before; never read | The same |
| `build_plates` | The build plate the user last picked for each printer, `{"printer/<id>" or "model/<model>": <word>}`; cleared when a different user signs in | Textured PEI |
| `seen_endings` | `{format: 1, entries}`: for each last ending of the printer's whose badge this browser drew or which the user saw, `{id, group, printer, badge_ms, seen_ms}` ([The last print's ending](#the-last-prints-ending)) | The news window after its newest moment, pruned at each write; cleared with the user's work |
| `owner` | The `user.id` the stored work belongs to, written at the first opening | A different user signs in |
| `signInTrip` (`penguinslicer.sign_in_trip` in the tab's `sessionStorage`) | That a sign-in trip is the page's own, and its moment | The front server's next answer to a signed-in request, or the tab's closing |

The two ids in `settings` came with stage 1 and leave the plate's `format` at 1: the storage
module keeps the settings object whole, and a plate stored before them has names only, which
`settleChoice` and the plate configuration find by name; the ids arrive at its next read of the
configuration, and that is no change of filament or profile
([The Settings step](#the-settings-step), "As built"). The plate keeps its own choice of filament
and profile through a refresh and a closed tab taken up again, and Remove all parts carries it to
the next plate; no record for the whole browser holds a last choice.

A stored printer target keeps its `model` beside the spec's `{printer, name}`, so a stored plate
knows what it is sliced for before the printers list is read, and its instances are never moved
by a provisional printer type. The field is in the browser's storage only and passes between no
components. The three fields of stage 2 also leave the plate's `format` at 1; a plate without them
has no target yet and takes the rule's.

A part's bytes are a record of their own so that a change to the layout or the settings rewrites a
few kilobytes and never the plate's parts, which may reach 190 MB. A plate whose `format` the page
does not know, which a later release's page wrote, is left alone: never taken up, never dropped.

A refreshed tab finds its own plate through its `sessionStorage` (the tab seam, `sessionTab`), whose
`penguinslicer.plate_id` names it; it survives a refresh and the page's own reload and dies with the
tab. The same storage holds `penguinslicer.self_reload` from the page's own reload to the next load
([Reloading for a new version](#reloading-for-a-new-version)), and `penguinslicer.sign_in_trip`
from the page's sign-in trip to the front server's next answer
([Signing in and signing out](#signing-in-and-signing-out)). A part whose bytes were not saved (below) is gone from the plate after a refresh.

### Which plate a tab shows

A newly opened tab, or a panel opened again, takes up the user's most recently used stored plate, of
whichever configuration, if it was used less than `PLATE_UNUSED_H` (12 hours) ago and no other open tab
holds it; otherwise it starts an empty plate with a new `plate_id`. So a user who closes the panel
and opens it again finds their plate, and a second tab beside the first gets a new plate. The tabs
know which plates are held through a lock the browser releases when a tab closes or crashes (the Web
Locks API, through the locks seam `webLocks` in `wizard/src/seams/locks.js`: one lock,
`penguinslicer-plate/<plate_id>`, held for as long as the tab has the plate, asked for without
waiting), so a dead tab never holds a plate for ever. Its own plate comes first to a refreshed tab,
unless another tab holds it, as the original of a duplicated tab does (Chrome copies the
`sessionStorage` of a tab it duplicates): the copy then begins a plate of its own. A page served
where the browser gives no Web Locks (plain HTTP from another machine) keeps its own plate through a
refresh and never takes up another, since it cannot tell which are held.

**When a plate is dropped.** A stored plate that no tab holds and that has not been used for 12 hours
is dropped, checked when any page opens; a plate an open tab holds is never dropped under it. A stored
plate of the page's own format whose shape the page cannot use (its `user` or `group` not a string;
its parts not a list, or a part not an object with a string `sha256` and `units`; its instances not a
list; its settings missing, their `changes` not an object, or their `filament` or `profile` neither
a name nor null; its `step` not one of the five steps; its `last_used_ms` missing or not a finite
number; its `plate_id` not its key's) is never taken up and is dropped, unless a tab holds it, with
one `page_failed` report for the opening; a plate of a format the page does not know, which a later
release's page wrote, is left alone. A plate
is also dropped when the user confirms Remove all parts in its tab (its records
deleted while the tab still holds its lock, which is let go only then, so no tab opening meanwhile
takes up a plate half deleted), and every
stored plate, with `uploadUnits`, `currentGroup` and `seen_endings`, is cleared when `/api/me` names a different user
from `owner`: the plates other open tabs hold are cleared too, since they are the previous user's
work, which a page for the new user never shows.

**When storage fails.** The storage must hold 25 parts of up to 7.5 MB, about 190 MB, for each tab's
plate. When the browser refuses to store a part, because the site's allowance is full, the part is
still added and can be sliced, with an amber line on its row: "This part could not be saved in this
browser, so a refresh will lose it." (`PART_NOT_SAVED` in `wizard/src/sentences.js`), and one
`storage_refused` report naming the part by its hash; its bytes are kept in the page's memory. A
refused write of the plate itself gives one `storage_refused` report for the page, however many
fail. A browser that will not open the storage at all gives one `storage_refused` report, and the
page works from its memory. When the browser has cleared the
storage, the wizard opens with an empty plate and sends a `storage_cleared` report, known by an
`owner` record gone while the tab's `sessionStorage` still names a plate and says, by
`penguinslicer.owner_stored`, that an earlier load of the tab found `owner` stored; so a storage the
browser would not open on one load and opens on the next is not taken for a cleared one. Open: how often either happens
([Whether the browser's storage reliably holds a full plate](README.md#whether-the-browsers-storage-reliably-holds-a-full-plate));
if refusals are common, the 12 hours or the number of plates kept may come down.

The page never stores a sliced file and never sends one; it fetches the sliced file through the
front server each time it needs it. Each part is sent once, when it is added, and is named by its hash
from then on; on the Preview step the page sends only the plate configuration, so slicing again
uploads nothing. The part store's copy is a cache the page refills on `slice.part_missing`.

Tests: several pages on one fake storage: each keeps its own plate; a new tab takes up a plate only
when no other holds it and it was used less than 12 hours ago (11 h 59 min yes, 12 h no, on the fake
clock); a closed tab's lock is released and its plate can be taken up; a plate no tab holds is dropped
at 12 hours and one an open tab holds is not; a different user's sign-in clears every plate; a full
plate of 25 parts of 7.5 MB stored, the page reloaded, everything back; a refused write, caused on
purpose by a fake storage, gives the amber line and one report; a cleared storage opens empty with one
report; a stored plate the page cannot read is dropped with one report and never taken up; Remove all parts
deletes the old plate's records while still holding its lock. In Chromium, a duplicated tab (a second
page whose `sessionStorage` names the open first page's plate) opens at once with a plate of its own,
the first plate untouched, which proves the lock is asked for without waiting.

As built, `tests/storage.test.js` runs several pages on one fake storage (`FakeRecords`), each tab
with its own fake `sessionStorage` (`FakeTab`) and all with one fake of the browser's locks
(`FakeLocks`, whose `closeTab` is a tab closing or crashing), in `tests/fakes/storage.js`; it reaches
each of the tests above; the amber line on the part's row is reached in Chromium by
`tests_browser/test_parts_step.py`, with the browser's write of a part's bytes refused on purpose. It also reaches
a duplicated tab, a refused write of the plate, a storage that will not open (and one that opens on
the next load, not reported as cleared), a page without locks, each way a plate can be unreadable on
its own and all of them at once, a different user's sign-in clearing a plate an open tab holds,
a plate of a later format, Remove all parts (`newPlate`, which drops the plate, bytes and all, and keeps
the settings when asked) and a part removed with its bytes. `tests_browser/test_storage.py` runs the
same in Chromium with the real IndexedDB, `sessionStorage` and Web Locks: several tabs of one
browser, a refresh, a closed tab's plate taken up, `owner` stored from the start, a storage cleared
by the browser reported once, and the full plate of 25 parts stored and read back after a refresh,
each the largest binary STL allowed (157,284 triangles, 7,864,284 bytes; the times below were
measured at 150,000 triangles, 7,500,084 bytes, and not again for the 4.9 percent more) (1.35 s for
the test in headless Chromium on the machine without a graphics card,
none refused; since the Parts step, each stored with its record,
which the page opening again takes up as 25 rows with their pictures and uploads nothing, 1.76 s and
1.86 s for the test in two runs on an aarch64 Linux machine of 8 processors shared with other
work, and 3.4 s once while that machine was busier). The 12 hours are the fast suite's alone, on its fake clock. That the locks seam never
waits for a held lock is proved on an event by `tests/locks.test.js`, over a fake of
`navigator.locks` that queues a request without `ifAvailable` as the standard does and says so; the
duplicated tab in Chromium shows the same with the real locks. The page's entry point (`main.js`)
joining the worker's failure and the opening's failure to the reports is reached in Chromium by
`tests_browser/test_worker.py` (a worker script that cannot run, one `layout_failed` report) and
`tests_browser/test_page.py` (an opening that throws, one `page_failed` report and the page marked
failed).

## Inside Onshape's panel and in a tab

The wizard is one body of code with two homes: a page opened directly in a tab, from phase 2, and
the same page in Onshape's right panel, from phase 4, told apart by `in=onshape` on its address.

| | In a tab | In Onshape's panel |
|---|---|---|
| Parts come from | Uploaded STL files | A click on a part in Onshape, through the Onshape integration, as a part set |
| A part's units | The switch beside the upload area | The units of the Part Studio or Assembly |
| Where to mend a broken part | "your CAD program" | "Onshape" |
| Sign-in | Thirty days from its last use; the page's own trip to Onshape when it is missing; a Sign out link | Connect the first time in a browser, with a small window that closes itself; after that as long as the user is signed in to Onshape; no Sign out link |
| The configuration in use | That of the printer chosen | The same: the document the user has open chooses nothing |
| The browser's storage | Shared by every tab at the same address, each with its own plate in it | Kept apart by Chrome from the tabs', although the address is the same; each Onshape tab with its own plate in it |
| Width | Whatever the window gives | Whatever the user drags the panel to, from 320 px |

Open: what only real Onshape can settle in phase 4: whether Onshape tells a panel the user and the
company; whether the trip can be invisible inside the panel; how wide and narrow the panel can be
dragged; whether the page stays open across a document's tabs; whether full screen works from inside
it; how Onshape's trackpad gestures sit beside the Layout step's; and whether Chrome keeps allowing an
embedded page its cookie and storage
([What only real Onshape can settle](README.md#what-only-real-onshape-can-settle),
[The cookie inside Onshape's panel](../front/README.md#the-cookie-inside-onshapes-panel)).

## Browsers

Chrome, the current stable version on a desktop or laptop, is supported; every measurement is made
in it. Edge is tested, which costs a second run of the checks that need a real browser. Safari,
Firefox and Brave are expected to work from their documentation and are untried
([Browsers other than Chrome](README.md#browsers-other-than-chrome); the findings with their
sources are in [the research](../docs/research/2026-12-23-other-browsers.md)). What the page does
for them, none of it by a browser's name:

- `src/browser-check.js`, a plain script of the page in the JavaScript of 2009, runs before the
  modules. Without modules, WebGL 2, `DecompressionStream('deflate-raw')`, a regular expression's
  look-behind or container queries it hides `#wizard` and shows one sentence.
- `src/pinch.js` (`pinchAsWheel(canvas)`) makes Safari's trackpad gesture events a wheel with Ctrl,
  which is how every other browser tells a page of a pinch, for the Layout step's view and the layer
  preview's.
- `reloadWhenBroughtBack` (`src/seams/location.js`) loads the page again when Back brings it whole
  from the browser's memory.
- `src/seams/locks.js` takes a browser's `SecurityError` for a lock as a plate held for nobody, so
  that a browser that refuses the page its storage still opens it.
- `src/environment.js` names Brave in the page's reports.

Tests: `tests/other-browsers.test.js`, `tests/locks.test.js`, `tests/environment.test.js`, and
`tests_browser/test_panel_cookies_blocked.py`, which runs Chromium with cookies from other sites
blocked.

## Accessibility

The wizard's accessibility is the mockup's, and no more is a goal of this version.

- The step circles, advanced settings, the printer-status icon and the Send button's menu can be reached
  and worked by keyboard, with focus visible; focus in advanced settings as
  [Advanced settings](#advanced-settings) says.
- A tooltip appears at once on keyboard focus of an icon or a step circle; nothing a user needs is
  said by a tooltip alone.
- The printer-status icon gives a screen reader one sentence ("Shop H2S is free"); the layer bar moves
  with the arrow keys and reports its layer.
- The Send button's menu: Enter on the caret opens it, arrow keys move, Escape closes.
- Colour never carries a meaning alone: a message has its sentence, the icon its word, a changed
  setting its dot and bar; the layer preview's four colours were checked for the three common kinds
  of colour blindness.
- Text at 14 px or larger, the pointer line at 11 px the one exception; amber darkened to `#9a6700`.

Not designed: keyboard support on the Layout step beyond F, Ctrl+1, Ctrl+A and Escape (its buttons
are ordinary buttons, parts arrive laid their best way and Arrange places them, so a plate can be
taken from Parts to Send by keyboard). Without a pointer an instance is laid down by Auto-orient,
the toolbar's or a too-tall message's, with the pointer's choice of feedback item 30: Enter or
Space lays every instance of the part, Alt with Enter or Space only the selected instance or the
one the message names, taken from the key itself (`keydown` on the button), since Alt with Enter
on a button in Chromium did not reach the click with its Alt (the test of a message's button
failed until the key was taken itself) (tests:
`test_auto_orient_lays_every_instance_of_the_selected_part_and_with_alt_only_the_selected_by_pointer_and_keyboard`,
`test_the_auto_orient_button_of_a_message_with_alt_from_the_keyboard_lays_only_the_instance_it_names`);
anything a screen reader is told of the plate or of the layer
preview beyond the layer bar; conformance to a published standard.

Tests: the step circles, advanced settings, the icon and the Send menu reached and worked by keyboard
with visible focus; the icon's sentence and the layer bar's layer in the accessibility tree; a plate
taken from Parts to Send by keyboard alone. As built: a tab worked by Enter in
`tests_browser/test_panel.py`, advanced settings' focus in `test_settings_step.py`, the layer bar's
keys and `aria-valuetext` in `test_layer_preview.py`, and the walk in `test_keyboard.py`: a file
added through the chooser the upload area opens on Enter, then only Tab, Shift+Tab, Enter and
Space (and typing the quantity) through the Parts, Settings, Layout and Preview steps to Download
the sliced file and back to the Parts step's circle, every element the focus reaches on the way
checked to match `:focus-visible` with an outline, its `::before`'s outline or the layer bar's
ring. It found nothing to change. The icon and the Send menu are phase 5's.

## Security

- **The browser holds no secret.** No key, token or pairing code in the page's code or in the
  browser's storage; the pairing code is typed once and is dead after use. The cookie is set by the
  front server, `HttpOnly`, and the page's code neither reads nor writes it.
- **The page never says who the user is.** No request names a user; the front server takes the user
  from the cookie. The page names the current group, which the front server accepts only if the cookie
  lists it.
- **The wizard's mark** on every changing request, from phase 2
  ([The wizard's mark and the origin](../contracts/wizard-front-server.md#the-wizards-mark-and-the-origin)).
- **What the page trusts:** only the front server, at its own address. It loads no code, font or
  picture from any other site and makes no request to one; its fonts and pictures are served under
  `/assets/`. The content security policy the front server sends on every page answer makes that
  a rule of the browser; its whole value, and what it allows the wizard (no inline script, no
  `style` attribute or element in markup, workers from its own files or `blob:`, no WebAssembly
  until a drawing method needs it), are in
  [The wizard's built files](../contracts/wizard-front-server.md#the-wizards-built-files).
- **What it treats as hostile:** a part's name, another user's name, a plate's description, a group's,
  profile's, filament's or printer's name, the table of settings' words, and an error report's
  sentences, all shown as text and never as markup; an uploaded file, whose reading is bounded by the
  size limit and ends, if malformed, in a notification and never in a frozen panel. A message from the
  sign-in window is accepted only from the front server's own address.
- **What a flaw would expose:** code run in the page could read the stored parts and start a print on
  the group's printer; it could not read the cookie or any server secret.
- **One user's work is never shown to another:** the stored work carries its `owner` and is cleared
  when a different user signs in; outside Onshape a user can sign out.
- **The reports about itself hold no user's work:** never a part's bytes or geometry, never a part's
  name in a drawing summary, never the storage's contents; a failure report names a part by its hash.
- **Accepted risks:** the parts sit unencrypted in the browser's storage until their plate is dropped,
  12 hours after its last use for a plate nobody opens again; users of one group see each other's
  names and what is printing; any user of a group can send a print or unpair from anywhere.

Tests: hostile names and sentences (markup, scripts) render as text; no request leaves for another
origin (the fake front server and the content security policy); nothing secret is in the browser's
storage after pairing; every `POST`, `PUT` and `DELETE` carries the mark; a reply from the sign-in
window from another origin is ignored.

## What the wizard reports about itself

The page tells the front server two kinds of thing about itself, which the front server writes to the
log ([The page's reports about itself](../contracts/wizard-front-server.md#the-pages-reports-about-itself)).
Both go through one module (`createReports` in `wizard/src/reports.js`) that holds the page to
`REPORTS_PER_MIN` in any 60 seconds, sends each report once (one attempt, the module that makes every
request's `once`), and drops a report that cannot be sent or is refused (`429`
`front.too_many_reports`), never retrying it. Each carries `page`, a random id the page makes when it
loads (a version 4 UUID, `randomId` in `wizard/src/environment.js`). A page that is not signed in
drops its reports: the module takes a `signedIn()`, which `main.js` leaves at its default, since
in phase 2 the development identity is always signed in and a report sent without a sign-in is
refused `401` and dropped like any refused report; phase 3, with Sign out, joins it to the sign-in.
As built, the failure reports carry `browser` and `browser_version` from the browser's brands or
its user agent and `software_3d` from whether a WebGL context asked to fail on a major performance
caveat is refused (`browserEnvironment`), asked once when the first report needs it. They are sent
by: the storage's two failures; a stored plate the page cannot read and an opening that throws
(`endOpening` in `wizard/src/opening.js`, which then marks the document `data-opened="failed"`), as
`page_failed`; a worker that fails as a whole, as `layout_failed`; a worker's failed answer, by the
worker's client (`wizard/src/geometry-client.js`), as the answer's `fault` says (the worker's
`handle` in `wizard/src/geometry/messages.js` sets it: `part` for a part the geometry cannot read or
lay out, which the Parts step reports as `part_not_drawable`; `page` for a question the page asked
wrongly, sent as `page_failed`; `layout` for an error the geometry's code did not foresee, sent as
`layout_failed`), naming the part by its hash when the question was about one; a part the page
cannot draw, a lost drawing context and a preview that cannot be prepared, from their modules; and
every uncaught error and rejected promise nobody handled (`watchUncaught` in
`wizard/src/reports.js`, on the window), as `page_failed` with the error's name, message and
where it arose (`uncaught: TypeError: … at /assets/layout.0123456789ab.js:212:9`, or `unhandled
rejection: …` with the first lines of its stack). The limit holds a storm of uncaught errors to
`REPORTS_PER_MIN`, and a report that fails is never itself reported.

**Failures in the browser,** `POST /api/reports/failure`: `what` one of `part_not_drawable`,
`storage_refused`, `storage_cleared`, `drawing_context_lost`, `layout_failed` (the layout code failing
on a part) or `page_failed` (the page's own code failing, caught by a handler for uncaught errors and
rejected promises). A `wizard.layout_failed` answer from the worker is reported as `layout_failed`
only when the geometry's code failed on a part; when the page asked for something wrong (a message
the worker does not know, a part never read, a malformed instance), it is reported as `page_failed`,
and the worker tells the two apart by the `fault` its failed answer carries beside the error report; `step` (`parts`, `settings`, `advanced`, `layout`, `preview`, `send` or `none`);
`browser`, `browser_version`; `software_3d`; `part_sha256` when a part is concerned; `detail`, the
error's message and where it arose, at most 1,000 characters, never a part's name, bytes or geometry,
or anything from the storage. Two lines go the same way, with `ending_id` and `ended` and no
`detail`: `last_ending_badge_shown` and `last_ending_seen` (`reports.endingLine`,
[The last print's ending](#the-last-prints-ending)). One more goes the same way, with
`preselected`, `picked` and `slice` and no `detail`: `source_chosen` (`reports.sourceChosen`,
the nozzle and Print from under [The Send step](#the-send-step)).

**The page lines of several printers** (stage 2, `reports.pageLine(what, fields)`): `printer_chosen`
(`where`, `from`, `to`, `nozzle`, `fitted`, `outcome`, `slice`), `catalog_lost_shown` (`lost`) and
`printer_type_none` (`printer`, `model`, `diameter_mm`, `flow`, `reason`), each with exactly the
contract's fields of its `what` (`PAGE_LINES`) and nothing else: none carries a printer's serial
number, IP address or access code, or a part's name. They do not go through `reports.failure`,
which throws on a `what` phase 2's list does not hold and drops every field. As `source_chosen`
does, they keep within the reports a minute (a line over it waits for the limit) and, once one is
refused, none is sent again this page load. When each is written: [Filament, Printer and
Nozzle](#filament-printer-and-nozzle) and [The printer choice](#the-printer-choice). Tests:
`tests/reports.test.js` (two tests against the contract's examples).

**The import's page line**, `slicer_presets_read`, through `reports.pageLine` under the same rules,
once for each choice of files read ([Import from Bambu Studio or Orca Slicer](#import-from-bambu-studio-or-orca-slicer)).

**The page line of stage 3**, `config_file_chosen` (`chooser`, `file_bytes`, `file_read`), also
through `reports.pageLine`, written once a press of Put back from a file ends
([The History](#the-history)). A refusal ends that line alone for the page load, never the lines
of several printers: a front server of before stage 3 answers it `400` during a deploy's overlap.
Test: `tests/reports-config-file.test.js`, against the contract's example.

**The help lines** (the user documentation, Mon 2026-12-21; contract:
[the page's help lines](../contracts/wizard-front-server.md#the-pages-help-lines)),
`screen_help_opened` (`help`, `in_onshape`) and `screen_help_link_followed` (`help`, `docs_page`),
written by the help overlay through `reports.screenHelpLine(what, fields)`, each at most once per
help id in a page load. A line whose `help` is not `^[a-z0-9-]{1,40}$`, whose `docs_page` is not
`^[a-z0-9-]{1,64}$` or whose `in_onshape` is not a boolean is never sent, so a page bug cannot get
the family refused. They have a budget of their own, `SCREEN_HELP_LINES_PER_MIN` (4), apart from
`REPORTS_PER_MIN` and `take()`, a line over it dropped, and their own family `'screen help'` in
`groupOf`: a refused or lost line (the page cannot tell the two apart) ends the help lines alone for
the page load, never the failure reports or the printer lines. The page of the contents link
would be `index`; no help text links there today. Tests in `tests/reports.test.js` (9): their
fields, their forms, a failure report taken after four help lines and a help line after four
failures, the budget dropping, a refusal and a lost answer at the changeover each ending only the
help lines with `printer_chosen` still sent, a failure and an ending line still sent, a refused
printer line not ending the help lines, not signed in; against the contract's examples.

**How it draws,** `POST /api/reports/drawing`: one summary for each use of the Layout view and of the
Preview step, sent when the user leaves the view, never frame by frame: `view`; `fps_typical`,
`fps_worst`; `first_layer_ms` (preview); `longest_hold_ms`; `instances`; `sliced_file_bytes`,
`sliced_file_lines` (preview); `browser`, `browser_version`, `os`; `drawing` (`graphics_card` or
`software`) and `graphics_card` as the browser gives it; `processors`, `memory_gb` as the browser
reports them; `panel_width_px`, `pixel_ratio`; `in_onshape`. No part names and no geometry.

The figures come from the same measuring the tests use, so a test and the log speak of the same
frame rates and the same longest hold.

**Where the reports reach Sentry** (the front server's, built Wed 2026-12-16; the page's code is
unchanged by it). The page loads no Sentry library and talks to no outside service:
`front/tests/test_sentry_imports.py` fails when any file under `wizard/src/` (or `onshape/src/`)
names Sentry in an import, a script source or an address. Each `failure_report` the front server
writes, component `wizard`, is routed by its `what`'s kind (`reports.WHAT_KINDS` in
`front/src/penguin_front/reports.py`; the rows in
[the front server's details](../front/README-details.md#the-sender-to-sentry)), Sentry's
`component` being `page` and its `subject` the report's `step`:

| `what` | Kind | Sentry |
|---|---|---|
| `part_not_drawable`, `storage_refused`, `storage_cleared`, `drawing_context_lost` | Can act on | Log line `user_failure`, warning |
| `layout_failed`, `page_failed` | The service's | Error `Page failed: <what> on the <step> step (page)`, fingerprint `[page, <what>, <step>]` |
| `loop_guard_tripped` | Its own row | Error `Loop guard tripped: <step> (page)`, fingerprint `[page, loop_guard_tripped, <step>]` |
| `printer_case_shown`, `last_ending_badge_shown`, `last_ending_seen`, `source_chosen`, `camera_picture_not_shown`, from stage 2 `printer_chosen`, `catalog_lost_shown`, `printer_type_none`, from stage 3 `config_file_chosen`, from the import `slicer_presets_read`, and from the user documentation `screen_help_opened` and `screen_help_link_followed` | A note | Nothing |

A `drawing_report` sends nothing, nor do the page's lines in Onshape's panel
(`POST /api/onshape/lines`). An error carries the report's fields after the front server's gate:
`part_sha256` is a never field and is dropped, and `detail`, the error's message and where it
arose, goes after the gate's replacement, cut at 8,192 characters, so a part's name quoted in it
can reach Sentry (the design's known limit). A new `what` needs its kind in `WHAT_KINDS`, and an
error code of the wizard's (`SERVICE_CODES` in `wizard/src/slicing.js`) keeps the kind
[Every code and its kind](../contracts/error-report.md#every-code-and-its-kind) gives it, which
`contracts/scripts/check_user_words.py` holds both ways.

**As built, the drawing summaries.** `reports.drawing(summary)` takes the view's own figures and adds
the machine's from `browserEnvironment`: `os` from the browser's platform or its user agent,
`drawing` from `software_3d`, `graphics_card` from a WebGL context's renderer (the unmasked one
where the browser gives it), `processors` and `memory_gb` from `navigator.hardwareConcurrency` and
`navigator.deviceMemory` when the browser gives them, `pixel_ratio` from `devicePixelRatio`,
`panel_width_px` from the panel's width now, and `in_onshape` from `in=onshape` on the page's
address. It sends only the contract's fields, in its order, the frame rates to a tenth and the
milliseconds whole, so a part's name never reaches it; the Layout view's leaves out the three that
go with the Preview step. A use whose figures the contract requires are missing (no frame drawn
while the view moved, so no frame rate; no first layer drawn) sends nothing, since the front server
refuses a summary without them and the contract has no way to say "not measured". The Layout view
(`beginUse` and `endUse` of `createLayoutView`) measures each use from showing the step to leaving
it: the frames it draws while moving (a drag, a turn, the camera turning), by the layer preview's
own frame measure (`createFrameStats` in `wizard/src/preview/frame-stats.js`), and the main thread's
longest hold by the heartbeat (`createHoldMeter`); the Layout step sends the summary when the user
leaves it. The Preview step sends the layer preview's `summary()` when the user leaves the step
with the view drawn, and then ends the use (`endUse`), which stops the view's heartbeat as the
Layout view's `endUse` does, so that no heartbeat beats while the view is out of sight; coming back
to a view already drawn begins a new use of it (`beginUse`), its frame rates and longest hold
measured afresh and its first layer timed from that opening to the next frame that draws toolpaths.
A summary is not sent when the tab closes.

Tests: each `what` produced on purpose sends one report with exactly the contract's fields; a drawing
summary holds no part name; at `REPORTS_PER_MIN` the next report in that minute is dropped, on the
fake clock; a refused or failed report is not sent again. As built: `tests/reports.test.js` (the
failure reports; a drawing summary of each view with exactly the contract's fields in its order,
the example's for the Preview step; no part name whatever the caller gives; a use without its
figures not sent; the machine's strings cut; both kinds under the one limit; a summary that cannot
be sent dropped; the page that is not signed in sending nothing; an uncaught error, a rejected
promise and a storm of them), `tests/environment.test.js` (the operating system, the graphics card,
the machine's figures), `tests/geometry-client.test.js` (a question asked wrongly as `page_failed`
with the part's hash, the geometry's own error as `layout_failed` with the worker still answering,
an unreadable part not reported by the client), `tests/drawing-summaries.test.js` (the Layout step
and the Preview step on a fake document, `tests/fakes/dom.js`, with a fake view: one summary for
each use, sent on leaving the step, the step beginning each use of the view again and passing the
layer preview the moment the Preview step opened, and nothing sent on a move between two other
steps), and `tests_browser/test_coming_back.py` in Chromium, on the real views
(an uncaught error and an unhandled rejection each sent as `page_failed`; leaving the Layout step
after a drag, and the Preview step after the layer preview drew, each sending one summary with no
part name; the layer preview's second use, a minute after the first on the fake clock, timed from
its own opening and measured afresh, the first use's jump of the clock in the middle of its drive
absent from the second's worst frame rate and longest hold; the layer preview's longest hold
unchanged by a jump of the clock after the step was left; the Layout view's second use measured
afresh, the first use's held pause absent from the second's worst frame rate and the first use's
one-second long task, made on purpose, from its longest hold).

## What the other components must still provide

Every ask of phase 2 is in the contracts and built by the component it was asked of: the moment of
expiry, the page's reports, the development identity's sign-in trip, the default served in place of an invalid configuration, no request to cancel a slice, no limit of
one slice job for each user, `cancel_reason`, the `plate_id` and `submission_id`, `slice.stopping`,
`ahead`, units for each part, parts uploaded alone and named by hash, the general rotation of an
instance, the table of settings with Orca's words and every setting it accepts as a change,
`orca_sentence`, a slice ended when its file would be over 50 MB, the shared plates of the two
placement checks and "print the rest later" in the slice service's sentences. What is still to be built in
the other components, by phase or as known future work:

| Needed | From | For |
|---|---|---|
| Signing in with Onshape outside Onshape; Connect and the sign-in that follows Onshape's inside the panel | The front server, phases 3 and 4 | [Signing in and signing out](#signing-in-and-signing-out) |
| `POST /api/signout` and `GET /signed-out`: signing out, outside Onshape | The front server, phase 3 | [Sign-out](#sign-out) |
| The groups read again from Onshape: at every sign-in with Onshape, and again after 30 days | The front server | [The configuration in use](#the-configuration-in-use) |
| Sentences that say "your CAD program" or "in CAD" and never a role word or "the print server" (the slice service's do since phase 2) | Printer delivery, as known work, by phase 5 | [Who writes the sentences of a failure](#who-writes-the-sentences-of-a-failure) |
| The printer's name sent by the connector; Stop following, a cancel and a print stop accepted from any user of the group; who sent a print, its description, the last print and its layer; the user's own live and last delivery job; the time a connector went silent across a restart; a print started at the printer reported with no sender | Printer delivery, phase 5 | The printer-status icon, the printer details, the print card of a print the user did not send, coming back |
| An ending of a print no longer followed told apart from a fault at the printer: `last_print.ended` `stopped_following` or `given_up`, and `state` never `failed` for it (built on the recommendation, the owner may rule otherwise) | Printer delivery, phase 5 | [A print that has gone quiet](#a-print-that-has-gone-quiet) |
| Whether Onshape tells a panel the user and the company | The Onshape integration, phase 4 | [Inside Onshape's panel](#inside-onshapes-panel-phase-4) |

## Performance targets

| Requirement | Figure | Status | Checked by |
|---|---|---|---|
| Narrowest panel | 320 px, no sideways scroll, nothing cut off | The plan | Every screen at 320 px, looked at |
| Tooltip delay; printer details close | 150 ms; 300 ms | The mockup | Fake clock |
| Quiet retrying; retrying in all | 20 s; 300 s, waits growing 1.414 times from 1 s to 60 s; at most 12 attempts of one request in any 60 s | The guide; the policy of Sun 2026-12-06 | Fake clock |
| A progress stream counted as failed | 20 s failing to reopen, 45 s open and silent | The guide | Fake clock, fake front server |
| The main thread held | Never over 250 ms, any step, any plate up to the limits, on the machine without a graphics card | Set; measured for reading a part and drawing its picture: at most 12 ms in Chromium on that machine, `hub-150k.stl` included; for a malformed file of the largest size, under 250 ms; while dragging at 150 instances (missed), 0.28 to 0.29 s for the real mix, 0.21 to 0.23 s for 150 spacers and 0.07 to 0.09 s for 150 of `hub-150k.stl` drawn coarse (`make -C wizard measure-layout`, three runs on Sat 2026-11-28 with coarse copies at rest from 250,000 triangles, the machine's load average 1.5 to 4.4; the hold is the two frames at rest a press draws back to back, before the drag moves; with coarse copies at rest from 500,000 it was 0.39 to 0.49 s); in six runs on Wed 2026-12-02 on a machine shared with other builders, load average 2.3 to 5.3: 0.27 to 0.46 s for the real mix, 0.22 to 0.27 s for the spacers, 0.22 to 0.26 s for 150 L's nested by hand, 0.09 to 0.10 s for `hub-150k.stl`; the layer preview on `blocks-12-supports` (`make -C wizard measure-preview`, five runs on Sat 2026-11-28), the longest hold by the heartbeat over loading, turning and dragging the bar was 205, 251 (loading), 340 (turning), 235 (loading) and 155 ms (loading), so missed in two runs of five | Measured by the page in tests and real use |
| A part's row says it is slow | 4 s | The mockup | Fake clock |
| One part; different parts; instances | 7.5 MB (7,864,320 bytes) and 157,284 triangles; 25; 150 | The slice service's | One over each |
| Storage in the browser | 25 parts of 7.5 MB for each tab's plate | Met for one tab in headless Chromium on the machine without a graphics card: stored and read back after a refresh, none refused; several tabs' full plates, and Chrome on the Mac, unmeasured | A full plate stored and reloaded |
| A stored plate | Dropped after 12 hours unused, once no tab holds it | Set | Fake clock |
| Faces found | Patches within 100 ms of selecting | Met: at most 1.1 ms for `hub-150k.stl` in the worker in Chromium on the machine without a graphics card, the faces having been found on arrival; found from nothing, 241 ms for it and at most 92 ms for a real part (the trial run again on Sat 2026-11-28 with step 5 of finding the faces, which adds up to about 17 ms on Node for a real part) | The second trial, `make -C wizard trials-geometry` |
| Auto-orient | Best way within 1 s of arriving | Met: at most 236 ms for `hub-150k.stl` from the file to its best way, faces included, in the second trial; measured again from the STL's bytes on Sat 2026-11-28 on a machine shared with other builders, 156 to 434 ms on Node over three sessions (24 runs) and 153 to 669 ms in Chromium 159 in a module worker over six runs (the slowest runs taken as spikes of the shared machine, since the hub drops no face); at most 170 ms for a real part. A part as large on which step 5 drops faces costs more, since step 5 reads the whole part once for each face it drops. On Node, from the mesh to its best way, on a machine shared with other builders (Sat 2026-11-28): a twelve-pointed star prism (radii 50 and 30 mm, 100 mm long) with its sides cut into 3,000 strips along its length (144,048 triangles, 12 faces dropped) 311 to 390 ms, into 600 strips (28,848) 59 to 113 ms; the L of `first-layer.test.js` 100 mm long cut into 12,000 strips (144,008, one face dropped) 204 to 299 ms; `hub-150k.stl` 248 to 330 ms. Measured again from the STL's bytes to the best way, on the same day: on Node (the star and the L over three sessions, 22 runs each; the saw over two, eleven runs) the star 275 to 494 ms, the L 149 to 258 ms and a saw bar of 20 pointed teeth cut into 1,700 strips (146,282 triangles, one face dropped) 252 to 333 ms; in Chromium 159, in a module worker, the star 244 to 372 ms, the L 171 to 940 ms (one run of twelve at 940 ms; the others under 230 ms) and the saw 214 to 550 ms | The same; the L cut into 600 strips in `first-layer.test.js` bounds the work of step 5's even-odd search |
| Arrange | Under 2 s for 150 instances | Met: at most 30 ms for 150 of `hex-spacer.stl` (all placed) and 44 ms for a mix of 150 real parts (104 placed, the rest beside the plate) | The same |
| The placement check | Keeps up with a drag at 150 instances | Met, the spacing between shadows: on Node, after a part's shadow is first worked out, each check of 150 instances 0.1 to 2 ms (the real mix, the spacers, `hub-150k.stl` arranged) and about 1 ms on 150 small L's nested in rows of three (100 nested pairs measured on shadows); in Chromium, from the question to the answer during a drag (`measure-layout`, three runs on Wed 2026-12-02), a median of 6.5 to 6.6 ms on the nested L's, 9 to 17 ms on the spacers and `hub-150k.stl`, 42 ms on the real mix, against one frame of 100 ms at 10 frames a second. The first answer after a pair of a part not yet measured comes near is slower, by the part's shadow worked out once for that lie: on Node 194 ms for `hub-150k.stl`, 43 to 131 ms for the robot's larger real parts, under 15 ms for the smaller; in Chromium up to 243 ms for `hub-150k.stl`; on made-up parts at the triangle limit 1.0 to 1.9 s ([Arrange and the placement check](#arrange-and-the-placement-check)) | `measure-layout`; `tests/geometry/shadow.test.js` for the answers |
| The Layout view | 30 frames a second with a graphics card, 10 without, while dragging or turning, at 150 instances of parts up to 157,284 triangles (measured at 150,000) | Met without a graphics card, with the coarse copies while moving: 150 instances of the real mix dragged at 16 to 21 (17 to 21 in the six runs of Wed 2026-12-02; 150 L's nested by hand at 52 to 54) (a turn's frames a second are not a measure of it, since the view draws a turn only at each whole degree: [The placement rules, and what each problem says](#the-placement-rules-and-what-each-problem-says), on `measure-layout`), 150 of `hub-150k.stl` dragged at 14 to 42, 150 of `hex-spacer.stl` at 34 to 47, over seven runs on a shared machine (19 to 20, 41 to 42 and 46 to 47 in the three runs of Sat 2026-11-28); the main thread held 0.28 to 0.29 s at the start of a drag on the real mix, 0.21 to 0.23 s on the spacers and 0.07 to 0.09 s on `hub-150k.stl` (missed on the real mix; The main thread held, above). With a graphics card, unmeasured: the owner found the Layout step "very good" in Chrome on a MacBook Air in first testing on Wed 2026-12-02, with no figure, so the 30 frames a second at 150 instances is still unmeasured | `make -C wizard measure-layout`, in Chromium; on the Mac, Chrome; reported in real use |
| The layer preview | 30 with a graphics card, 10 without, while turning or dragging the layer bar, on a 14.1 MB sliced file and at 150 instances; a simpler look while moving | Without a graphics card, method C of the first trial: 10 to 20 typical on the three plates (10.0 turning at `blocks-12-supports`); the view as built, in the page (`make -C wizard measure-preview`): 15 to 20 typical turning and dragging the bar on the three plates, 8.6 to 12 worst, the main thread held at most 205 ms (heartbeat) and 197 ms (longest task) in the first run, and on `blocks-12-supports` up to 340 ms by the heartbeat over five runs (The main thread held, above); with one, unmeasured | Timed in Chrome on both machines; reported in real use; test renders |
| The first layer drawn | Within 5 s, print time and filament at once | The first trial, method C: 1.5 to 2.7 s from fetching the sliced file to the first frame with toolpaths (the look while moving; the full look 2.4 to 8.5 s); the view as built: 0.8 to 1.7 s (the full look 1.5 to 6.5 s), both timed from the fetch by `make -C wizard measure-preview`, which shows the view alone; from the opening of the Preview step with the result around the view, unmeasured, as are the frame rates and the memory in the step | The same |
| The page's memory | Under 1 GB at the largest plate with the preview of a 14.1 MB sliced file | The first trial, method C: 839 MB at that plate (the page's and the graphics process's peaks, `VmHWM` in kB divided by 1,024); the view as built, in the wizard's page: 992 to 1,016 MB over five runs on Sat 2026-11-28, under `PAGE_MEMORY_MB`'s 1,024 MB by 8 to 32 MB, so met with almost no margin, and accepted as built by the owner on Wed 2026-12-02, to be looked at again only if users report a problem; in megabytes of 1,000,000 bytes the same runs are 1,040 to 1,065, over a gigabyte of 1,000,000,000 bytes | Measured in Chrome at that plate |
| Before a self-reload | 120 s since the user last interacted, or a step change | Met | Fake clock (`tests/reloading.test.js`) |
| Reports about itself | A few a minute from one page | Met: 4 in any 60 s, failures and drawing summaries together; the front server holds a page to 6 | Fake clock (`tests/reports.test.js`) |
| A sliced file | At most 50 MB; 0.08 to 14.1 MB on the plates measured ([the architecture](../docs/architecture.md#the-sliced-file)) | The slice service's and the front server's | A slice whose file would be larger ends with the slice service's sentence |

The **machine without a graphics card** is the container the project's agents work in, an aarch64
Linux machine on which Chrome draws 3D in software; the **machine with a graphics card** is the
owner's Mac, in Chrome.

## The project and its tools

The wizard is plain JavaScript in the browser, as [the plan](../docs/plans/penguin-slicer-plan.md#the-repository)
says: ES modules loaded by the browser as they are, with no bundler, no framework and no
package from npm at run time or in its tests. Its build and its browser tests are Python, as
the other components are: `wizard/` is a `uv` project of its own, with its own
`pyproject.toml`, holding only the tools that build and test the page.

| Folder | What it holds |
|---|---|
| `wizard/src/` | The page: `index.html`, its modules, the workers' modules, the style sheets taken over from the mockup's `css/panel.css`, fonts and pictures. As built, `index.html` (the panel's markup), `favicon.svg`, `css/panel.css` and `css/wizard.css`, `main.js` (reads the version from the page's `<meta>`, joins the seams to `api.js`, the storage module, the worker and the panel, exports the running wizard, marks the document started, opens the wizard and marks it opened), `api.js`, `retry.js`, `sentences.js`, `state.js`, `page-constants.js`, `opening.js` and `configuration.js` ([The configuration in use](#the-configuration-in-use)), `storage.js` ([What the browser keeps](#what-the-browser-keeps)), `reports.js` and `environment.js` ([What the wizard reports about itself](#what-the-wizard-reports-about-itself)), `geometry-client.js`, `part-picture.js` and `hold-meter.js`, `parts.js` ([The Parts step](#the-parts-step)), `layout.js` and `layout-sentences.js` ([The Layout step](#the-layout-step)), `orbit.js`, shared by the two 3D views ([The orbit centre](#the-orbit-centre)), `following.js` ([Progress streams](#progress-streams)), `plate-configuration.js`, `slicing.js` and `slicing-sentences.js` ([Submitting, following and failing, as built](#submitting-following-and-failing-as-built)), `result.js` and `result-sentences.js` ([The result](#the-result), [The Send step](#the-send-step)), the printer's of phase 5, `printer.js`, `printer-model.js`, `printer-sentences.js`, `pairing.js`, `sending.js` and `printing.js` ([The printer, from phase 5](#the-printer-from-phase-5), [After Send](#after-send)), the seams in `seams/` (the download seam `seams/download.js` among them), the panel in `panel/` ([The panel as a whole](#the-panel-as-a-whole), with each step's drawing, the layer preview's view `panel/layer-preview.js` among them), the worker `geometry.worker.js` with the geometry in `geometry/` ([The geometry, in a worker](#the-geometry-in-a-worker)), and the layer preview's worker `preview.worker.js` with its reading and drawing in `preview/` ([The layer preview](#the-layer-preview)). The build puts every file flat in `assets/`, so no two files may share a name and an extension |
| `wizard/src/seams/` | The seams: the only modules that may read the time or reach the network, or touch what a test replaces with a fake. `clock.js` (`now`, `after`, `cancel`), `transport.js` (`send`), `browser-storage.js` (IndexedDB's records and the tab's `sessionStorage`), `locks.js` (the Web Locks), `worker.js` (the worker's port), `preview-worker.js` (a layer preview worker of its own for each sliced file) and `frames.js` (animation frames, for the 3D views) |
| `wizard/vendor/` | Third-party code kept as files, each with its release, licence and SHA-256 in [wizard/vendor/README.md](vendor/README.md) |
| `wizard/tests/` | The tests without a browser window on Node's runner (`*.test.js`), with their fakes in `wizard/tests/fakes/`: `clock.js`, the fake clock (`advance(ms)` fires each timer at its moment and lets the page's promises settle between); `front_server.js`, the fake front server (each request answered, held, dropped or answered without the version, in the order the test sets; its default answers the contract's examples, whole, which `tests/fake_front_server.test.js` checks); `storage.js`, the fakes of the browser's storage, a tab's `sessionStorage` and the browser's locks; and `worker.js`, the worker run in the test's own thread |
| `wizard/tests/python/` | The tools' tests, on pytest: the build, Node's version check, the trials' server and made parts, the first trial's plates, slicing client and verdicts, the vendored files' hashes and the real parts' hashes. Not `tests/tools/`: the repository's `.gitignore` ignores every folder named `tools/` |
| `wizard/tests_browser/` | The tests that drive Chromium, with the fake front server in Python (`fake_front_server.py`, its default answers the contract's examples, which `tests/python/test_fake_front_server.py` checks in the fast suite), and `look.py`, the pictures of the panel beside the mockup's (`make -C wizard look`) |
| `wizard/scripts/check_node.py` | Node's version check |
| `wizard/scripts/quiet-reporter.mjs` | The fast suite's reporter on Node: one line for a passing run, each failed test whole |
| `wizard/trials/` | The two opening trials of phase 2, their pages, scripts, plates and results ([wizard/trials/README.md](trials/README.md)) |
| `wizard/build.py` | The build ([The wizard's built files](../contracts/wizard-front-server.md#the-wizards-built-files)) |
| `wizard/dist/` | The built files; not committed |

**Tests without a browser window** run on Node's own test runner (`node --test`), Node 24
or later, with no npm package, in a random order (`--test-randomize`; the runner prints the
seed, and `--test-random-seed=<seed>` repeats an order), each test bounded at 60 seconds;
`make -C wizard test NODE_TEST_FLAGS=--test-concurrency=2` passes more flags to the runner, such
as a bound on the files run at once on a machine shared with other builders. A passing run
prints one line, Node's summary with the seed, the counts and the time
(`scripts/quiet-reporter.mjs`, Node's reporter for the run); a failing run prints each failed
test whole (its name, its file and line, the error with its diff and stack, and what its file
wrote) before that line; `NODE_TEST_REPORTER=spec` prints a line for every test. They
cover the geometry (faces, auto-orient, Arrange, the
placement check against the shared plates), the plate configuration the page makes, the
storage, retrying, progress streams, the slicing card's states and every row of this file's
tables that needs no drawing. The page's modules reach the world through a few seams, each
replaced in these tests by a fake written in the project: the clock (every timer and every
reading of the time goes through it, and a test moves it); the front server (the module that
makes every request takes a transport, which the fake front server replaces, answering in
the contract's shapes and checked against the contract's examples); the browser's storage
(the storage module sits on a small interface over IndexedDB, which a fake in memory
implements); the browser's locks (`navigator.locks`, faked with the same interface); and the
worker (run in the same thread by the tests, through the same messages). A page module that
reads the time or reaches the network directly fails the suite: `tests/seams.test.js`
searches every `.js` and `.mjs` file under `wizard/src/` outside `wizard/src/seams/` for
`setTimeout`, `setInterval`, `Date.now`, `new Date()` and `new Date` without a figure,
`Date()`, `performance.now`, `requestAnimationFrame`, `requestIdleCallback`, `fetch`,
`XMLHttpRequest`, `EventSource`, `WebSocket` and `sendBeacon`, reached directly or through the
global object (`globalThis.fetch`, `self['fetch']`, `Date['now']`), skipping comments but not
strings or regular expression literals, and names each file and line. A date made from a
figure (`new Date(ms)`, `Date.parse`, `Date.UTC`) reads no clock and is allowed. It does not
see a name built from pieces (`'set' + 'Timeout'`, `Date[n]`); review catches that. The frame
clock is the frames seam; a progress stream is read through the transport seam's `chunks`. So the suite needs
no network and never waits. `tests/page.test.js` holds `index.html` to the contract's rules
(one version placeholder, no inline script, no `style` element or attribute, nothing loaded
from another site) and the page's ids to the mockup's; `tests/type-scale.test.js` holds every
style sheet to the type scale ([Type and spacing](#type-and-spacing)). The tools' tests in
`wizard/tests/python/` run in the same target, on pytest in a random order (pytest-randomly
prints the seed in pytest's header, `Using --randomly-seed=<seed>`, and passing that
option repeats an order; the target runs pytest without `-q`, which would
hide the header, and a test checks the seed is printed). No test has a limit of time:
`scripts/run_page_tests.py` runs Node's runner and ends one that never ends, as
`test_support/slow_and_stuck.py` does on pytest.

**Tests in a browser** use Playwright for Python in the project's `uv` environment, driving
the Chromium build Playwright installs (`playwright install chromium`), headless, with a
small fake front server in Python that serves the built files and answers in the contract's
shapes, on a port the system chooses. They cover what needs drawing or the real browser: the
3D views coarsely, as [The layer preview](#the-layer-preview) says; the widths; focus and
keyboard; the real IndexedDB and locks across several tabs; a reload. On a machine without a
graphics card Chromium draws 3D in software. Like the other suite, they wait on events, never
on a duration. As built, the fake front server serves `GET /app` with the version filled in and
the contract's exact content security policy, and `GET /assets/<file>`; the tests check the
page runs with no error under that policy, that an inline script would be reported, that the
page reads its version, and that it asks only for itself, its assets and the three reads it opens
with (`/api/me`, `/api/configuration`, `/api/settings-table`); a test starts once the page is marked
`data-opened`, and the requests the opening made are counted apart (`opening_requests`). The fake
front server keeps each request's body, and serves `files` that a test's own code fetches (a part's
STL file, which in use comes from the user's disk). A test that measures the main thread's hold
leaves the page on the real clock (`Wizard(..., fake_clock=False)`) and waits on the worker's answer,
an event. It also answers
every request of phase 2 with the contract's examples (a test may set the next answers to a
path), and marks each answer with the version and `Cache-Control` as the contract says. Time in
the page is Playwright's fake clock (`page.clock`), installed before the page loads and paused
once it has, so a test moves it; the spread of the retry waits is held at its middle, so the
waits are exact; and a test that waits for the page to reach a state asks the page again,
each ask a round trip, never a wait of a number of seconds. Playwright's browsers
go where `PLAYWRIGHT_BROWSERS_PATH` says, unless that folder cannot be written (the agents'
machine has a read-only `/opt/ms-playwright` holding an older revision); then into
`~/.cache/ms-playwright`, shared by every checkout.

**Third-party code.** Only code under a licence that MIT code may include (MIT, BSD or
Apache 2.0), never Orca's or any other AGPL or GPL code, kept in `wizard/vendor/` and served
from `/assets/` with the rest: nothing is loaded from another site. It is three.js 0.170.0
(release 170), taken in place of the mockup's release 128 because it is published as ES
modules with a one-file core: the core and the example files the trials are likely to need
(orbit controls, buffer utilities, convex hull, wide lines), byte for byte at the package's
own paths, as [wizard/vendor/README.md](vendor/README.md) lists with each file's SHA-256,
which the fast suite checks. The example files import the core by the bare name `three`: a
trial's page maps it with an import map; the wizard's page, which may have no inline script,
gets the name rewritten by the build. A drawing method of the first trial
that needs other code is held to the same rule.

**The build, as built.** `build.py` writes `wizard/dist/index.html` and puts every other file
of `wizard/src/`, and every module (`.js`) of `wizard/vendor/` (not its `README.md`,
`.gitignore` or `LICENSE`; three.js's core keeps its own licence line), flat in
`wizard/dist/assets/` as `<name>.<first 12 hexadecimal characters of its SHA-256>.<extension>`.
It rewrites each `src` and `href` of `index.html` that names a file of `wizard/src/`, its value
in double quotes, single quotes or none, to `/assets/<that name>`, keeping its quotes; a link
within the page (`href="#..."`) is left as it is. Inside a module it rewrites each static
`import` and `export ... from` (one line or several), each `import('...')` and each
`new URL('...', import.meta.url)`, the way a page starts a worker, found outside comments and
strings; the bare name `three` is the vendored core, `vendor/three/build/three.module.min.js`,
and a page module names a vendored file by its path from itself
(`'../vendor/three/examples/jsm/controls/OrbitControls.js'`), which also works where
`wizard/src/` and `wizard/vendor/` are served side by side, as `make -C wizard trials-serve`
does. Inside a style sheet it rewrites each `@import` and `url(...)` outside comments, leaving
`data:` addresses. A file's hash is taken of its bytes after its names are rewritten, so a change to a
module changes the name of every module that imports it and a browser that keeps an asset
for a year never mixes an old importer with a new import; a file with nothing to rewrite keeps
its bytes. It refuses, with a sentence that says why: no `index.html`; no version
placeholder, or more than one; a reference to another site; a reference to a file not in
`wizard/src/` (or, from a module, `wizard/vendor/`); an absolute address; a bare module name
other than `three`; a dynamic import whose name is not one quoted string (a template literal
or an expression, which the build cannot rewrite), or that has a second argument
(`import('./a.js', { with: ... })`, which the page has no use for); modules that import each other in a circle (no name could carry the hash
of what it imports); two files that would get the same built name. Only `src` and `href` are
read in `index.html`: an address in another attribute (`srcset`, `poster`, `data`) is neither
rewritten nor refused, and the content security policy is what stops it loading.

**The third source, as built (phase 4).** `build.py --onshape` (by default `onshape/src/` beside
the wizard) is taken as a third source
([What the wizard's build adds](../contracts/onshape-front-server.md#what-the-wizards-build-adds)):
every file of it is built as one of the page's, flat in `wizard/dist/assets/` under its hashed
name, so a page module imports the Onshape integration by its path from itself
(`'../../onshape/src/onshape-panel.js'`), and a file there named as one of the wizard's is
refused as two files of one built name. Every file of `onshape/src/open/` is also written to
`wizard/dist/open/` under its own name, unhashed and byte for byte, the folder emptied first;
a module there importing anything but another file of that folder by a name starting `./` is
refused. Nothing else of `onshape/` is read: not `onshape/fake/`, not its tests
(`tests/python/test_build.py`, the phase 4 tests at its end).

**Make targets,** each run as `make -C wizard <target>`:

| Target | What it does |
|---|---|
| `install` | The `uv` environment and Playwright's Chromium; fails naming the version when Node is older than 24 ("Node 22.3.0 is older than 24: the wizard's tests need Node 24 or later.") |
| `test` | The tests without a browser window: the fast suite (Node's check, then `test-page`, the page's tests on Node, then `test-tools`, the tools' tests on pytest) |
| `test-browser` | The tests in Chromium, after `build`: side by side, in random order, each worker with a Chromium of its own, `WORKERS` of them (`auto`, the default: half of the processors the container may use; `WORKERS=0` for one test at a time), the ten slowest named at the end; `PYTEST_FLAGS` goes to pytest (`PYTEST_FLAGS=--randomly-seed=<seed>` runs one order again) |
| `build` | `wizard/dist/` from `wizard/src/`, `wizard/vendor/` and, from phase 4, `onshape/src/` (its `open/` folder also to `wizard/dist/open/`) |
| `docs-pictures [CHECK=1] [ONLY="<name> …"]` | After `build`: the documentation's pictures of `docs/user/pictures.json`, each taken against the fake front server with the scene in front of it, its text checked, into `front/src/penguin_front/docs_pages/assets/pictures/` with `manifest.json`, writing only the pictures that show something else (`same_picture`); `CHECK=1` into a scratch folder it names, listing those pictures and writing nothing in the checkout; with `DISPLAY=:99` in the agent container, 41 pictures in about a minute with the build (`tests_browser/docs_pictures.py`, [The help icon and the help overlay](#the-help-icon-and-the-help-overlay)) |
| `look` | After `build`: pictures of the panel as a whole beside the mockup's, at 320, 480, 520 and 680 px, into `docs/orchestration/phase-2/look/wizard-2/` with an `index.html` showing the pairs |
| `look-parts` | After `build`: the picture of each kept part as its row will show it, at 88 pixels, drawn by the page's own worker in Chromium, into `docs/orchestration/phase-2/look/wizard-3/` (`wizard/tests_browser/look_parts.py`), printing the main thread's longest hold for each part |
| `look-parts-step` | After `build`: the mockup's Parts step beside the built one, the whole panel, at 320, 480, 520 and 680 px, in each state the mockup shows and in the screens it never drew, into `docs/orchestration/phase-2/look/wizard-4/` with an `index.html` of the pairs (`wizard/tests_browser/look_parts_step.py`) |
| `look-layout-step` | After `build`: the mockup's Layout step beside the built one at 320, 480, 520 and 680 px, in each state the mockup shows, into `docs/orchestration/phase-2/look/wizard-5b/` with an `index.html` of the pairs (`wizard/tests_browser/look_layout_step.py`) |
| `measure-preview` | After `build`: the layer preview measured in the page, in Chromium on this machine, on the first trial's three plates (their sliced files in `wizard/trials/sliced/`) and on `wizard/tests/sliced/pair-supports.gcode.3mf` (frames a second typical and worst while turning and dragging the bar, the main thread's longest hold by the page's heartbeat and by the browser's long tasks, the first layer, the full look, memory, the coarse checks of the look), with its test renders at the fixed angles, into `docs/orchestration/phase-2/look/wizard-7/` with an `index.html` (`wizard/tests_browser/measure_preview.py`) |
| `measure-layout` | After `build`: the Layout view's frame rate while dragging and turning at 150 instances, in Chromium on this machine, into `docs/orchestration/phase-2/look/wizard-5b/frame-rate.json` (`wizard/tests_browser/measure_layout.py`) |
| `look-preview-step` | After `build`: the mockup's slicing card and failures beside the built ones, the whole panel, at 320, 480, 520 and 680 px, in each state the mockup shows and in those it never drew (waiting behind others, the slicer restarting, the slicer restarted, no room to wait, resting on an edge), into `docs/orchestration/phase-2/look/wizard-6/` with an `index.html` of the pairs (`wizard/tests_browser/look_preview_step.py`) |
| `look-result-send` | After `build`: the mockup's result and Send step beside the built ones, the whole panel, at 320, 480, 520 and 680 px: the result with the layer preview at rest, the colour key open, the "?" open, the Send step (beside the mockup's with a printer paired and with none), after Download, and in states the mockup never drew (the expired message on both steps, warnings, a file the preview cannot read), the built page drawing the committed `pair-supports` sliced file of the same two real parts, into `docs/orchestration/phase-2/look/wizard-8/` with an `index.html` of the pairs (`wizard/tests_browser/look_result_send.py`) |
| `look-printer` | After `build`: the printer-status icon and the printer details beside the mockup's, the header alone and with the details open, at 320, 480, 520 and 680 px, in the mockup's eight printer states (its Printer menu) and in eighteen it never drew (eight of them the last print's ending: the green tick and the grey square, a print started on the printer's screen, an ending past the news window, a span, the printer's word alone, a print no longer followed, and a printer notice), each shown as if alone, the built page given the same states through the fake front server's printer requests with the mockup's names and figures, with the header's height of each in `header.json`, into `docs/orchestration/printer/look/wizard-p1-fake-following-icon/` with an `index.html` of the pairs (`wizard/tests_browser/look_printer.py`) |
| `look-pairing-send` | After `build`: the Send step with a printer and pairing and unpairing beside the mockup's, at 320, 480, 520 and 680 px, into `docs/orchestration/printer/look/wizard-p2-pairing-send/` with an `index.html` of the pairs (`wizard/tests_browser/look_pairing_send.py`) |
| `look-print-card` | After `build`: the Send step after Send beside the mockup's (the print card sending, starting, heating, printing, waiting for a person, failed, and the last-print note after a finished print, the mockup's own print run on its fake clock with its armed errors), and the screens it never drew (the file halfway uploaded, a print gone quiet with Stop following and its confirmation, Stop print's question, "Stopping…" and a print stop that lapsed, a cancel too late, Stop following in the printer details, a returning page's print, another user's print's card and a print stopped at the printer's screen), the built page's delivery job fed report by report through the Python fake, at 320, 480, 520 and 680 px, into `docs/orchestration/printer/look/wizard-p3-after-send-quiet-last-print-whole/` with an `index.html` of the pairs (`wizard/tests_browser/look_print_card.py`) |
| `look-final-fixes` | After `build`: the screens the final review's fixes changed beside the mockup's nearest (the wait after the upload, the card just after a restart of the front server, the Send step while the user's other plate prints, after Unpair, and a new pairing with a long printer name, with its details), at 320 and 680 px, into `docs/orchestration/printer/look/final-fixes/` with an `index.html` of the pairs (`wizard/tests_browser/look_final_fixes.py`) |
| `look-settings-step` | After `build`: the mockup's Settings step and advanced settings beside the built ones, the whole panel, at 320, 480, 520 and 680 px, in each state the mockup shows, the built page given a configuration and table of settings made from the mockup's own sample, into `docs/orchestration/phase-2/look/wizard-5a/` with an `index.html` of the pairs (`wizard/tests_browser/look_settings_step.py`) |
| `offered-faces` | Writes the pose of every face offered on the real parts into `contracts/examples/placement/offered-faces/real-parts.json` ([The faces offered, against the real Orca](#the-faces-offered-against-the-real-orca)) |
| `trials` | Both opening trials' measurements, as [How the trials and measurements are run](#how-the-trials-and-measurements-are-run) says: runs `trials-preview` and `trials-geometry`, the second even when the first fails, and fails when either does |
| `trials-preview` | The first trial: `wizard/trials/preview/run.py` (needs the three sliced files in `wizard/trials/sliced/`, made by `wizard/trials/make_sliced_files.py`) |
| `trials-geometry` | The second trial: `wizard/trials/geometry/run.py` |
| `trials-parts` | Writes the trials' made parts again into `wizard/trials/parts/` |
| `trials-serve` | Serves `wizard/trials/` at `/`, with `wizard/vendor/` at `/vendor/` and `contracts/examples/parts/real/` at `/parts/real/`, on `127.0.0.1:8610`, for the owner's timing on the Mac; `HOST=0.0.0.0` (or `PORT=`) to change the address |

Each trial's entry point is its own file in its own folder, so the two trials are built at
the same time without touching one file. Both are built; the first trial's exits 1 when no
method reaches the builder's part of passing on all three plates, after writing its figures,
renders and report. A trial's script starts the trials' server itself with
`trials/serve.py`'s `make_server("127.0.0.1", 0)`, on a port the system chooses.

## How it is tested

- **No test waits.** Every timer reads the fake clock, which the test moves: the 150 ms of a tooltip,
  the 4, 20 and 300 seconds of retrying, the 20 and 45 seconds of a progress stream, the 120 seconds
  before a self-reload, the two hours of a sliced file and the 12 hours of a stored plate and of a
  last-print note are each tested in an instant. A test waits on an event, never on a duration.
- **The front server is the fake front server.** Everything that depends on the order of events over
  the network is put in an exact order by it: an answer lost and the request repeated, a progress
  stream closed mid-slice or open and silent, a slice job replaced by the same plate's later one or
  ended because the slice service was asked to stop, a part the part store has forgotten, a newer
  version announced while a request is pending. It answers in the contract's shapes, checked against
  the contract's examples.
- **Several tabs are several pages on one storage,** with a fake of the browser's locks.
- **Every row is a test.** Each row of each table in this file that describes a state or a message
  has a test that reaches it on purpose and checks what the user sees. Every failure the page can meet
  is an error report from the fake front server, or the page's own, produced on purpose.
- **Another component's sentences are shown unchanged**
  ([Who writes the sentences of a failure](#who-writes-the-sentences-of-a-failure)).
- **The geometry is tested on real parts,** without a browser window, against written-down
  expectations; the placement check on the shared plates.
- **The 3D views are tested coarsely,** by Playwright in Chrome's engine on real sliced files, as
  [The layer preview](#the-layer-preview) says; whether they look right is a person's judgement of the
  test renders.
- **A browser test draws in 3D only where the test is of the drawing.** Chromium here draws in software,
  and the first drawing of each page costs about two seconds of a processor. The `page` fixture
  therefore makes WebGL's draw calls do nothing (`DRAWS_NOTHING`, `tests_browser/conftest.py`): the
  views still open, lay out, pick and count their frames. A test that reads the picture is marked
  `@pytest.mark.draws` and draws for real; without the mark it sees an empty picture and fails.
- **A screen looked at in several widths or states is loaded once,** and resized or given its next
  state within one test, which names the width or state in what it says when it fails: the page's
  load, about two hundred requests, is most of a short test's cost.
- **The page measures itself in the tests as in real use.**
- **No test passes or fails by how long it took.** A figure of the page's speed measured on the
  real clock in a browser test, the main thread's longest hold against `MAIN_THREAD_HOLD_MS`, is
  reported, never asserted: the `over_target` fixture of `tests_browser/conftest.py` names each
  figure at or over its target in one line at the end of the run, as a finding to confirm on a
  quiet machine (`make -C wizard test-browser` with nothing else running); if it holds there, the
  slowness is a defect to fix. A test over 5 s is named the same way (`SLOW: …`). No wait has a
  limit: the wait for the page to reach a state (`Wizard.until`) and each of Playwright's end when
  the event comes, and a test in which nothing can move any more is ended by
  `test_support/slow_and_stuck.py`, which says what was waited for.
- **The page's time moves only when a test moves it,** from before the page loads. A test of what
  the page draws or measures by itself leaves the page on the browser's clock, without its timers of
  2 s or more (`NO_LONG_TIMERS`): each is a limit or a message's time on the screen, which a slow
  machine would let run out in the middle of the test.
- **The previous release's page runs against the new fake front server,** from the second release
  on (item 19 of [By phase](#by-phase)); until then, a page whose files the front server no longer
  serves is shown to draw its layer preview (`tests_browser/test_coming_back.py`).
- The suites use no real front server, no real network and no fixed ports, and pass in any order, any
  number of times.

What such tests cannot prove: that the views look right (a person and the test renders); that they
are fast enough (timing in Chrome on the two machines, then the reports from real use); sign-in,
storage and the mouse inside Onshape's panel (real Onshape, phase 4); what the printer reports (the
real printer, phase 5); that progress passes the hosts unheld (the hosted service, phase 3).

## How the trials and measurements are run

**The inputs, kept in the repository.** The wizard reads no other component's folder, so the
eight real parts of the Popcorn Penguins' robot are copied, byte for byte, from
`slice/tests/fixtures/frc-parts/` to `contracts/examples/parts/real/` (Clamp Plate
Inner, Elevator Block Bottom Inner, Elevator Block Carriage, Elevator Block Top, Elevator Top Inner,
Inner Spacer, Outer Clamp, Pulley v3; 2,908 to 39,054 triangles, each exported once), with
[a README](../contracts/examples/parts/real/README.md) listing each file's SHA-256, which the
wizard's fast suite checks. Parts that are not real are made by `wizard/trials/make_parts.py`
(`make -C wizard trials-parts`), deterministic, into `wizard/trials/parts/`, committed, and the
fast suite checks the committed files equal its output: `hub-150k.stl`, a closed hub (a
surface of revolution, bore and all) of exactly 150,000 triangles (7,500,084 bytes, the largest
part the plate configuration allowed when it was made, 4.9 percent under the 157,284 of the slice service as built), the shape the slice service's
measurements used (a ring 40 mm across and 20 mm tall, a 12 mm bore, 3 mm fillets on its four
edges, in near-square facets: 300 around by 250 along the cross-section, its flat base on
z = 0), written in the wizard's own code; and `hex-spacer.stl`, the slice service's
reference spacer (a spacer for a 3/8 inch hex shaft, 1/8 inch thick, round outside and 5/8 inch
across, 216 triangles: 48 sides outside, each rim segment fanned to the nearer hexagon corner),
likewise written anew. Both are closed and wound outwards, and each coordinate is rounded to a
millionth of a millimetre before it is stored, so the bytes do not hang on the last bit of a
machine's sine and cosine. The round parts exported from Onshape at its coarse
and fine settings, which the second trial would be better for, can only come from the owner; until
they are in `contracts/examples/parts/real/`, the trial's round parts are `pulley-v3.stl` and
`inner-spacer.stl`, and its result says so.

**The machines.** The **machine without a graphics card** is the one the project's agents work on,
an aarch64 Linux machine on which Chromium draws 3D in software; every figure the builder records is
taken there, in the Chromium of `make -C wizard install`, and the result names the machine's
processors and memory. The **machine with a graphics card** is the owner's Mac, in Chrome; only the
owner can take figures there.

**The layer preview's speed without a graphics card** (the first trial of phase 2). Three real sliced
files, made by `wizard/trials/make_sliced_files.py`, which has a slice service started by hand on
the same machine slice each plate through its phase 2 HTTP interface
([contracts/slice-http-interface.md](../contracts/slice-http-interface.md)): each part uploaded by
itself with `POST /parts?units=mm`, then the plate configuration in its phase 2 form as JSON with
`POST /slices` (its parts named by `sha256` and `units`, the plate's fixed `plate_id` and a new
`submission_id` for each slice), every request under the user key `wizard-trials`; it saves the
sliced file and its summary:

| Plate | What it is | Sliced file | What making it needs |
|---|---|---|---|
| `four-each-b-supports` | The plate `four-each-b` of `slice/tests/frc_parts.py`, written out as a plate configuration in `wizard/trials/plates/`: 16 instances, 2 of each real part, supports on | 8.82 MB | The default memory ceiling |
| `blocks-12-supports` | Twelve Elevator Block Bottom Inners, 3 by 4, 12.5 mm apart, supports on | 14.1 MB | The slice service started with `PENGUIN_SLICE_MAX_PEAK_MB=3000`, which this plate needs (it peaks at 2,307 MB); at least 4 GB of free memory |
| `spacers-150` | 150 of `hex-spacer.stl`, 13 by 12 less 6, 22 mm apart, supports off | 2.72 MB | The default memory ceiling |

The sliced files go to `wizard/trials/sliced/`, which is not committed (25.6 MB); the script makes
them again. Write two or three candidate methods of drawing, each as a page of its own in
`wizard/trials/preview/` that loads one sliced file and draws it with the required look. On the
machine without a graphics card, in Chromium driven by Playwright (`make -C wizard trials`), turn the
view and drag the layer bar along a fixed path, and record the frames a second (typical and worst),
the longest main-thread hold, the time to the first layer and the page's memory, by the same
measuring the wizard's reports use; and make test renders at fixed angles, edge-on and zoomed in
included. The figures (one JSON file for each method and plate) and the renders (PNG) are committed
in `wizard/trials/preview/results/`, with `wizard/trials/preview/report.html`, a page that shows them
side by side.

Passing has two parts. **The builder's part,** which lets the phase go on: a method reaches 10 frames
a second typical, and never a hold of the main thread over 250 ms, on all three plates on the
machine without a graphics card, and passes the coarse checks of the look that
[The layer preview](#the-layer-preview)'s tests name (it draws, fills roughly the expected part of
the view, shows the four colours and changes with the layer bar); the builder builds the Preview step on the fastest
such method. **The owner's part,** which the builder does not wait for: the owner opens
`report.html` to look at the renders, and runs the method's pages in Chrome on the Mac
(`make -C wizard trials-serve` serves `wizard/trials/` on `127.0.0.1:8610`) for the 30 frames a second.
If no method reaches the builder's part, the item comes back to the owner with its figures
([The risks to try first in phase 2](README.md#the-risks-to-try-first-in-phase-2)).

**Laying on a face, auto-orient and Arrange on real exported parts** (the second trial). For each of
the eight real parts and each round part: record the hull faces and patches found and the
orientation auto-orient chooses, as figures in `wizard/trials/geometry/results/` and as one picture
of the part in its chosen orientation with its patches drawn, in `wizard/trials/geometry/pictures/`;
write them down as the expected answers of the geometry's tests. Time each step in the worker, in
Chromium, on the machine without a graphics card: the patches of `hub-150k.stl` within `PATCHES_MS`
(100 ms) of selecting it, its auto-orient within `AUTO_ORIENT_MS` (1 s), Arrange of 150 instances of
`hex-spacer.stl` and of a mix of the real parts within `ARRANGE_MS` (2 s), and each placement check of
a drag at 150 instances within 100 ms, one frame of the Layout view at its 10 frames a second.

Passing: the builder's part is the four times met on that machine and every real part given hull
patches on its flat faces; the builder then goes on with the rest of the phase on the rules as
written. The owner's part is to look at the pictures and accept each part's orientation and
patches, or name the ones a person would not choose. Tuning the angles from that needs no decision;
if no rule sorts real round sides well, the Layout step offering fewer patches comes back for a
decision.

As built, `make -C wizard trials-geometry` runs `wizard/trials/geometry/run.py`, which serves
`wizard/src/` beside the trials (at `/src/`) so that `wizard/trials/geometry/index.html` drives
the wizard's own worker in Playwright's Chromium, headless, and writes one JSON file for each part
and for each arranged plate, `summary.json` (the machine's processors and memory as its cgroup gives
them, the four times against their targets, each real part's flat faces without a hull patch, and
the main thread's longest gap between beats of a 10 ms heartbeat during the timed steps), one
picture of each part (as modelled and as laid, with its patches) and one of each arranged plate.
It exits 1, naming each, when a time is missed or a flat face of a real part has no hull patch. The
mix of real parts is 140 of Pulley v3 and one or two of each other real part. The round parts
exported from Onshape at its coarse and fine settings have not arrived, so the round parts are
`pulley-v3.stl` and `inner-spacer.stl`, and the summary says so. The builder's part passed on Fri
2026-11-27: the four times met with a wide margin and every flat face of a real part given a hull
patch, after three of the rules were tuned on the real parts ([Finding the faces a part can lie
on](#finding-the-faces-a-part-can-lie-on)); what was found is in
[wizard/trials/geometry/README.md](trials/geometry/README.md).

**Whether the browser's storage holds a full plate.** In Chrome, on a tab and from phase 4 in
Onshape's panel, store a full plate of 25 parts of 7.5 MB in each of several tabs and record when the
browser refuses; after that, the `storage_refused` and `storage_cleared` reports from real use count
how often.

**Whether progress reaches the page unheld when hosted** (phase 3). With one slice on the hosted
service, compare the moment each report reaches the page by its stream with the moment asking
(`GET /api/slices/<slice>`, a short request no host holds) first sees it; a lag of more than a second
on any report means the stream is held and the page asks instead. Built as a command, run by hand
against the hosted address and never by a suite:
`PENGUINSLICER_COOKIE=<the browser's __Host-penguinslicer cookie> make -C wizard measure-progress-hosted BASE=https://penguinslicer.popcornpenguins.com`
(`scripts/measure_progress_hosted.py`, standard library only; `--poll-s`, `--held-after-s`,
`--part`, `--group`, `--limit-s`). It reads `/api/me` and the current group's configuration,
uploads `contracts/examples/parts/spacer.stl`, submits one instance of it with the group's first
profile, then follows the slice job by its stream and by asking every 0.25 s at once, printing for
each report the seconds from the submission at which each way first saw it, on this machine's own
steady clock (no two clocks compared). It exits 0 for unheld, 1 for held, 2 when the run cannot be
made (the cookie not read, a refusal), and never prints the cookie, which it sends under the front server's name for it,
`__Host-penguinslicer` to an `https` address and `penguinslicer` otherwise. Comparing with the front
server's log is not needed. Tests: `tests/python/test_measure_progress_hosted.py`, against a fake
front server on loopback that sends its stream chunked and closes it once early.

## By phase

What each phase builds, in an order a builder can follow. Each item names the guide's section and the
contract's request or shape it implements, and this file's section that specifies it.

### Phase 2, one machine

The page opened directly in a browser, with the development identity and no sign-in.

1. **The two trials,** before the rest, because a failure in either trial
   changes the design. Their project and inputs are built
   ([The project and its tools](#the-project-and-its-tools), and the inputs of
   [How the trials and measurements are run](#how-the-trials-and-measurements-are-run)), and so
   are both trials: the first, [the layer preview's speed](README.md#the-risks-to-try-first-in-phase-2)
   ([wizard/trials/preview/README.md](trials/preview/README.md)), and the second,
   [the geometry on real parts](README.md#the-risks-to-try-first-in-phase-2), with the geometry it
   tried ([The geometry, in a worker](#the-geometry-in-a-worker)).
2. **The skeleton.** Built: the build and the seams
   ([The project and its tools](#the-project-and-its-tools)), the page, the fake clock and the
   fake front server, and the module that makes every request
   ([Every request](#every-request-headers-answers-and-retrying)).
3. **Retrying and the panel line.** Built ([Retrying](#retrying)), with a part's row saying it
   is slow.
4. **The panel as a whole.** Built ([The panel as a whole](#the-panel-as-a-whole)); advanced
   settings' sections across 480 px were built with advanced settings in item 9
   ([Advanced settings](#advanced-settings)).
5. **Who the user is and the configuration.** Built ([The configuration in use](#the-configuration-in-use),
   [The configuration and the table of settings](#the-configuration-and-the-table-of-settings)).
6. **The browser's storage.** Built ([What the browser keeps](#what-the-browser-keeps)), with a
   refused part's amber line on its row.
7. **The worker,** reading a binary STL and drawing a part's picture. Built
   ([The geometry, in a worker](#the-geometry-in-a-worker)), with the notification of a part the
   page cannot draw.
8. **The Parts step:** the upload area and its switch, part sets, one part one row, the page's own
   limits, `POST /api/parts` and each refusal and warning, a part the page cannot draw, Remove all parts.
   Built ([The Parts step](#the-parts-step); [Parts](../contracts/wizard-front-server.md#parts),
   [the part set](../contracts/part-set.md)), a part's instances laid down and joining the
   plate with the Layout step, item 10.
9. **The Settings step and advanced settings,** drawn from the table of settings, with the quick
   changes' values of [The Settings step](#the-settings-step). Built
   ([The Settings step](#the-settings-step), [Advanced settings](#advanced-settings);
   [The Settings step](README.md#the-settings-step); [the table of settings](../contracts/settings-table.md)),
   a value off a quick change's list as the open item's recommendation.
10. **The Layout step:** the view and its gestures, the rotation handle, laying on a face, auto-orient,
    Arrange, the placement check and its messages, against the shared plates. Built
    ([The Layout step](#the-layout-step), on the geometry of
    [The geometry, in a worker](#the-geometry-in-a-worker))
    ([The Layout step](README.md#the-layout-step);
    [Coordinates](../contracts/plate-configuration.md#coordinates),
    [An instance in phase 2](../contracts/plate-configuration.md#an-instance-in-phase-2),
    [Shared plates for the placement checks](../contracts/plate-configuration.md#shared-plates-for-the-placement-checks)).
11. **Submitting and following:** the plate configuration with `plate_id` and `submission_id`,
    `POST /api/slices` and each answer, parts missing, the slicing card and its states, the stopping
    answer, no room to wait, the progress streams with their 20 and 45 seconds and the asking behind
    the same interface. Built ([Submitting, following and failing, as built](#submitting-following-and-failing-as-built),
    [Progress streams](#progress-streams); [Slicing](README.md#slicing);
    [Slice jobs](../contracts/wizard-front-server.md#slice-jobs),
    [the plate configuration](../contracts/plate-configuration.md#the-plate-and-the-submission),
    [the progress report](../contracts/progress-report.md)).
12. **Every slice failure,** with Orca's sentence under Details. Built
    ([When a slice fails](#when-a-slice-fails); [When a slice fails](README.md#when-a-slice-fails);
    [the error report](../contracts/error-report.md)), `slice.rests_on_an_edge` among them.
13. **The result and the layer preview,** by the method the first trial chose
    ([The result](README.md#the-result);
    [The sliced file](../contracts/wizard-front-server.md#the-sliced-file)). Built: the layer
    preview's view, its drawing and its reading of the sliced file on method C, with the layer bar
    ([The layer preview](#the-layer-preview), "As built, the view"), and the result around it, the
    print time and filament, the quiet line, the warnings, the readout with its two buttons, Reset
    view, the "?" and the colour key, the view placed in the step and its sliced file fetched for it
    ([The result](#the-result), "As built").
14. **A sliced plate that expires**
    ([A sliced plate that expires](README.md#a-sliced-plate-that-expires);
    [The sliced file's details](../contracts/wizard-front-server.md#the-sliced-files-details)).
    Built ([A sliced plate that expires](#a-sliced-plate-that-expires), "As built"); a page that
    comes back to an expired slice is item 16, built.
15. **The Send step with Download as its one button** ([The Send step](README.md#the-send-step)).
    Built ([The Send step](#the-send-step), "As built, phase 2").
16. **Coming back:** every row of the returning page's table that phase 2 can meet
    ([Coming back to running work](README.md#coming-back-to-running-work);
    [Asking about a slice job](../contracts/wizard-front-server.md#asking-about-a-slice-job)).
    Built ([When a user comes back](#when-a-user-comes-back), "As built, phase 2"); the printer's row
    and the last-print note are phase 5's.
17. **Reloading for a new version**
    ([The page reloading itself](README.md#the-page-reloading-itself-for-a-new-version);
    [The version on every answer](../contracts/wizard-front-server.md#the-version-on-every-answer)).
    Built ([Reloading for a new version](#reloading-for-a-new-version), "As built"), with the preview's
    worker started when the page loads.
18. **The reports about itself,** failures and drawing summaries
    ([What the wizard reports about itself](README.md#what-the-wizard-reports-about-itself);
    [The page's reports about itself](../contracts/wizard-front-server.md#the-pages-reports-about-itself)).
    Built ([What the wizard reports about itself](#what-the-wizard-reports-about-itself)): every
    failure the contract lists, the handler for uncaught errors and rejected promises, and the
    drawing summaries of the Layout view and the layer preview.
19. **The previous release's page against the new front server,** in the tests from the second
    release on. Not built: there is no previous release yet.

### Phase 3, hosted

Signing in with Onshape by the page's own trip, and a trip that fails; Sign out and the signed-out
page; the front server's check of the
mark, which the page has sent since phase 2; the measurement of progress through the hosts
([Signing in](#signing-in-and-signing-out), [The configuration in use](#the-configuration-in-use);
[Signing in and signing out](../contracts/wizard-front-server.md#signing-in-and-signing-out)).

Built on Sat 2026-12-05, against the fake front servers, each as its "As built, phase 3" paragraph
says: the page's home with its trip and Sign out as replaceable pieces; the quiet
moment counting what is open over the panel; the failed trip's message in place of the step
([Signing in and signing out](#signing-in-and-signing-out)); Sign out
([Sign-out](#sign-out)). The mark:
checked against the contract (every `POST`, `PUT` and `DELETE` carries `X-PenguinSlicer-Wizard: 1`,
no `GET` does), and both fake front servers now refuse a changing request without it with
`front.not_from_wizard`, so every test through them shows the page sends it. The measurement of
progress through the hosts is a command run by hand
([How the trials and measurements are run](#how-the-trials-and-measurements-are-run)); its result
waits for the hosted service. The joined walk with the real front server's sign-in is the
orchestrator's, once the front server's phase 3 is merged.

### Phase 4, inside Onshape

The page in Onshape's panel: parts picked in Onshape as part sets, with their units; its storage kept
apart from a tab's; Connect with its small window and the sign-in that follows Onshape's; the panel's headers
([Inside Onshape's panel](#inside-onshapes-panel-phase-4);
[Inside Onshape's panel](../contracts/wizard-front-server.md#inside-onshapes-panel)).

Built Sun 2026-12-06, against the fake front servers and the fake Onshape's page, as "As built,
phase 4" under [Inside Onshape's panel](#inside-onshapes-panel-phase-4) says: the home beside the
tab's, the trip by Connect with the blocked window, no Sign out, the loop guard, the panel's headers, the page id as the reports' `page`, the three new
quiet retries, the Parts step's prompt with no upload area, the arriving row in memory only and
counted as arriving, merging with a flash, a failed pick's notification, a page opened without a
document, the page's lines, and the build taking `onshape/src/`. The tab's page is unchanged; its
tests pass as before. Its record:
[the record of unit BROWSER](../docs/orchestration/phase-4/records/browser.md).

After the first use in real Onshape
([the design of Sun 2026-12-06](../docs/specs/2026-12-06-phase-4-after-first-use-design.md)),
built Sun 2026-12-06 against the fake front servers and the fake Onshape's page: the one policy
for retrying in the page ([Retrying](#retrying): the waits, the one wake, the window of 12
attempts, three tries for a call to Onshape, Try now and Stop), the same waits for sending a
plate again while the slice service stops and for opening a progress stream again; and, as
"After the first use" under [Inside Onshape's panel](#inside-onshapes-panel-phase-4) says, the
sign-in checked at opening, Connect centred in place of a step, a repeat click that costs
nothing, and an arriving row that says it is waiting. The tab's page is unchanged but for the
new waits and the two links. Its record:
[the record of unit PAGE](../docs/orchestration/phase-4/records/after-first-use-page.md).

### Phase 5, the real printer

Built against the fake front server answering the printer's example files of
[the contract](../contracts/wizard-front-server.md#the-printer-from-phase-5), since the front
server's printer requests are built at the same time; then joined. In this order, each item with
its tests and, where it draws something, its pictures beside the mockup's at each width:

1. **The fake front server's printer requests**: each request of the contract answering its
   example files, a delivery job's stream the test feeds report by report, every code of
   [The codes of the printer requests](../contracts/wizard-front-server.md#the-codes-of-the-printer-requests)
   on demand, and a restart that closes every stream and lowers a delivery job's `sequence`.
   Built, in both fakes, checked alike by one list of cases
   ([The printer, from phase 5](#the-printer-from-phase-5), "As built, the fake front servers'
   printer requests").
2. **Following a delivery job**: `followJob` for a delivery job, the first report of every opened
   stream taken as current, asking every `POLL_S` on `front.too_many_streams`, and a `429`
   `delivery.rate_limited` to a status request or a delivery job's report asked again after its
   `Retry-After` with nothing shown and no panel line
   ([Progress streams](#progress-streams), [The printer, from phase 5](#the-printer-from-phase-5)).
   Built ([Progress streams](#progress-streams), "As built"; [Retrying](#retrying)); the print card
   (item 6) and coming back (item 8) follow a delivery job through it.
3. **The printer-status icon and the printer details**: every `state` of the contract, the
   lines of a print no longer followed and of an old connector, `PRINTER_POLL_S`
   ([The printer-status icon](#the-printer-status-icon)). Built
   ([The printer-status icon](#the-printer-status-icon), "As built"); what the details hold of
   items 4 and 7 came with them.
4. **Pairing and unpairing**: the form in the details, each answer, the recovery after a lost
   answer, Unpair with its confirmation and its refusal ([Pairing a printer](#pairing-a-printer)).
   Built ([Pairing a printer](#pairing-a-printer), "As built").
5. **The Send step with a printer**: the plate-clear line, Send with its caret and Download, every
   state of When Send is not offered and every refusal ([The Send step](#the-send-step),
   [When Send is not offered](#when-send-is-not-offered)). Built ([The Send step](#the-send-step),
   "As built, phase 5").
6. **After Send**: the print card on its track, Cancel sending and its refusals, waiting for a
   person, failed and finished, Send again while the sliced file is kept ([After Send](#after-send)).
   Built ([After Send](#after-send), "As built").
7. **A print that has gone quiet** and Stop following ([A print that has gone quiet](#a-print-that-has-gone-quiet)).
   Built ([A print that has gone quiet](#a-print-that-has-gone-quiet), "As built").
8. **The last-print note** and **coming back to the Send step** through `GET /api/printer/mine`
   ([When a user comes back](#when-a-user-comes-back), [The user's last print](#the-users-last-print)).
   Built ([The user's last print](#the-users-last-print), "As built, phase 5"). With it the
   keyboard-only walk goes on from Parts through Send to a print's end against the fake
   (`tests_browser/test_keyboard.py`).
9. **The joined walk** in `together/`: the real wizard over the real front server and the real
   relay, a connector and the simulated printer on one machine, from pairing to a finished print.
   Built (batch printer-join-2-wizard-browser), against the simulated printer only:
   `together/tests/test_browser_printer.py` drives the wizard in Chromium from a page with no
   printer paired (the icon says No printer), pairing in the printer details with the code the
   connector offers, parts added, laid out and sliced, Send, the print card and the icon following
   the delivery job through every stage (the share sent on both while the file uploads) to the
   last-print note; and a restart of the front server during a print. The page asks the
   printer's status every second there (the front server's `PENGUIN_PRINTER_POLL_S`, read from
   `<meta name="penguinslicer-printer-poll-s">`). Every other case of the printer's page (a busy
   printer, Cancel sending, a refresh, a print gone quiet, a failed print, unpairing) is held by
   this component's own suites against the fake front server. `together/tests_orca/test_real_orca_printer.py` makes the walk with the real Orca.
   What the joining found is [the seam of the wizard and the front server for the printer](../docs/orchestration/printer/seam-wizard-front-printer.md).
10. **The paired printer's name on the Layout step**: the figures line starts with the paired
    printer's `name` from `GET /api/printer` when a printer is paired, and with the
    configuration's `printer` otherwise ([The Layout step](#the-layout-step)). Not built:
    `layout.js` gives the plate's `name` as `state.configuration?.printer`, and nothing gives the
    printer's status to the Layout step. Its test: a page whose printer's status names a paired
    printer shows that name on the figures line, and the profile's name once it is unpaired.
    Replaced in stage 2 of the plan before other Onshape groups (item 25): the figures line gives
    the sizes only and the summary's third line names the plate's target, so this item will not
    be built.

**After the first prints at the H2S**
([the design](../docs/specs/2026-12-03-printer-after-first-prints-design.md),
[its implementation plan](../docs/plans/2026-12-04-printer-after-first-prints-plan.md)). Built:
the words, every sentence the wizard and the page "How to pair a printer" show saying "the
printer connector" and "the computer running the printer connector", never the connector's
names of before its rename (PR-2, `tests/user-words.test.js`). Their shapes are fixed in
[the contract](../contracts/wizard-front-server.md), with their examples, and every item below
is built, the fakes reading the contract's examples as built:

11. **The page asks every second after a pairing** until the printer's status says the pairing
    is done (PR-4, T4.8). Built: `quickly()` in `wizard/src/printer.js`, called by `pairing.js`
    ("As built, the printer's status"), against the fake front servers.
12. **The print card's ticks, "not known yet" and the wait**: the stages the printer was seen
    in, a figure shown only once it is this print's, and a print waiting for a person in the
    printer's own words (PR-9, T9.6). Built ([After Send](#after-send), "As built": the track's
    ticks, the figures and waiting for a person), against the fake front servers fed the
    contract's shapes to be built, before the relay's side was joined.
13. **The card for a user who did not send the print**, and **one line for how the print
    ended**, the printer's fault in its own words and who stopped it (PR-10, T10.4, T10.5). Built
    ([When Send is not offered](#when-send-is-not-offered), [The user's last print](#the-users-last-print),
    "As built, the last-print note"), against the fake front servers fed the contract's shapes to
    be built.
14. **Stop print** on the print card, with its confirmation and its refusals (PR-11, T11.6).
    Built ([After Send](#after-send), "As built": Stop print), against the fake front servers fed
    the contract's shapes to be built.
15. **The nozzle turns Send off**: a plate sliced for another nozzle than the printer's, said on
    the Send step (PR-13, T13.5). Built ([The Send step](#the-send-step), "As built, the nozzle
    and Print from"), against the fake front servers fed the contract's examples, and the real
    front server and relay hold the same examples.
16. **"Print from"** on the Send step: the filament sources the printer reports, the one
    preselected, its warning, and a send refused for a source gone, empty or unnamable (PR-14,
    T14.4). Built (the same paragraph), as item 15.

**A printer that cannot be connected to**
([the design](../docs/specs/2026-12-07-printer-unreachable-design.md),
[its reference](../docs/specs/2026-12-07-printer-unreachable-reference.md),
[its build plan](../docs/plans/2026-12-08-printer-unreachable-plan.md), unit C). Built against the
fake front servers fed the contract's shapes to be built, before the front server's side is joined
([A printer that cannot be connected to](#a-printer-that-cannot-be-connected-to)):

17. **Each case's text** in the printer details: the heading's second line, the case's first
    sentence and the last-connected sentence, the line about the computer, "What to do" with its
    steps and their links to the documentation page, the line of how the user knows it worked, and the
    troubleshooting details, each with each value present and absent. Built.
18. **The icon's word**, "Not connected", and its sentence for a screen reader; it fits the header
    at 320 px. Built.
19. **The Send step's four lines** in each case. Built.
20. **The followed printer's notice** for 24 hours. Built.
21. **Changing the access code or the IP address**: the two fields, Save, each answer, the line
    for each state and result, the tab's memory, sent again after a deploy and forgotten when
    another user's change replaces it. Built.
22. **The page's line** when it first shows a case, and no flicker during a deploy. Built.

**The last print's ending**
([the design of Mon 2026-12-07](../docs/specs/2026-12-07-last-print-and-printer-state-design.md),
[its build plan](../docs/plans/2026-12-08-last-print-ending-plan.md), unit B). Built Tue
2026-12-08 against the fake front servers fed the contract's shapes, and joined with the real
front server and relay against the simulated printer ([The last print's ending](#the-last-prints-ending)):

23. **The icon without Failed and the badge**, the printer details' lines of the last ending, the
    plate-clear line led by a fresh ending, the printer notice with Send on, news on the page's
    clock for the news window, seen across the tabs of one browser, the honest time forms on
    every surface and on the sender's card and note, the page's two lines, a front server of
    before and no flicker of the badge during a deploy. Built.

**The final review's fixes** (batch printer-fixes-wizard, after items 1 to 9): the print card
keeps its last figures through a restart of the front server ([After Send](#after-send), "As
built"); the wait after the upload keeps the bar full; the Send step of a plate while the user's
other plate prints shows the busy card in the user's own words
([When Send is not offered](#when-send-is-not-offered)); the last print goes with the pairing
([The user's last print](#the-users-last-print), "Unpairing"); and Send says Send alone when the
printer's name does not fit ([The Send step](#the-send-step), "As built, phase 5"). Its record is
[printer-fixes-wizard](../docs/orchestration/printer/records/printer-fixes-wizard.md).

**What waits for the real printer.** Items 1 to 9 are built and joined against the simulated
printer. What the real printer reports while it heats, waits for a person and fails, and so the
words under the card's track, the sentences of a failure and the error codes its Details name,
waits for the session at the H2S: the example files' sentences are examples. How to pair a
printer is the documentation page `set-up-a-printer`
([its source](../docs/user/pages/set-up-a-printer.md)), written from the code as built and untried
at a real printer by someone new to it; what the printer's required mode costs a group waits
for the session at the H2S.

### Before other Onshape groups, stage 1

Of [the plan before other Onshape groups](../docs/plans/2026-12-17-before-other-groups-plan.md),
stage 1 ships the configuration's new form, the Layers and the wider catalog under the screens,
which come in stages 2 and 3; every configuration route of the front server ships in it,
unreachable from the page. Its build records are
[1W](../docs/orchestration/before-other-teams/build/1W.md) (the page) and
[1J](../docs/orchestration/before-other-teams/build/1J.md) (the joins).

24. **The page reads the configuration's new form.** Built Thu 2026-12-17 against the fake front
    servers and joined with the real front server and slice service (the joined suite's walks,
    [together/README.md](../together/README.md#what-the-run-holds)): the table of settings in
    format 2 and the profile values from the catalog entries; `GET /api/configuration?shape=new`
    and `POST /api/catalog/entries`, each profile worked out for the printer type and nozzle,
    with its Orca print settings from the row of layers and its filament changes for the flow;
    the reads at a step move, on the page becoming visible, at a menu's opening (at most once a
    second) and from the reload glyph, coalesced, an equal read changing nothing; an answer in
    format 1, or older than one heard, retried quietly or ignored; filaments sorted by name after
    case folding, with no colour; a new plate still starting on PETG · Structural, by id; the configuration's ids in the stored plate and
    the submit, the choice settled by id then by name; `nozzle_flow` and `filament_overrides` in
    the plate configuration; "The parts now use <filament> · <profile>."
    ([The configuration and the table of settings](#the-configuration-and-the-table-of-settings),
    [The profile's value of a setting](#the-profiles-value-of-a-setting),
    [The configuration in use](#the-configuration-in-use), [The Settings step](#the-settings-step),
    [Submitting a plate](#submitting-a-plate), [What the browser keeps](#what-the-browser-keeps)).
    The page still slices only for the H2S with its 0.6 mm High Flow nozzle (the plan's decision
    3). Joined and seen: the real servers agree on the new routes, and G-Flex PETG · Standard,
    worked out as the page does, is sliced as Generic PETG with G-Flex's 29 filament changes,
    its summary naming `filament_id` PMPE20 and the filament profile "Generic PETG". Compared with
    `main` on the real Orca, every built-in default profile gives the same G-code but for the
    lines that name profiles; the summary gains `printer_model`
    ([the printer type sliced for](../contracts/sliced-file.md#the-printer-type-sliced-for)).
    Believed, not yet seen in production: that every group's saved configuration,
    converted, slices as before, which every slice after the deploy shows. A plate sliced by the
    page of before shows as changed after the deploy and is sliced again
    ([Submitting a plate](#submitting-a-plate)). The page lines `catalog_lost_shown` and
    `printer_type_none`, and the configuration area's sentence for `unusable`, came in stage 2
    (item 25); the reload glyph of this item was replaced there by the gear.

### Before other Onshape groups, stage 2

Stage 2 of [the plan before other Onshape groups](../docs/plans/2026-12-17-before-other-groups-plan.md)
brings several printers, other Bambu Lab models and the configuration area. Its build records
for the page are [2A](../docs/orchestration/before-other-teams/build/2A.md) (the seams),
[2W1](../docs/orchestration/before-other-teams/build/2W1.md),
[2W2](../docs/orchestration/before-other-teams/build/2W2.md),
[2W3](../docs/orchestration/before-other-teams/build/2W3.md),
[2W4](../docs/orchestration/before-other-teams/build/2W4.md) and
[2J2](../docs/orchestration/before-other-teams/build/2J2.md) (the joins).

25. **Several printers and the configuration area on the page.** Built Thu 2026-12-17 against the
    fake front servers and the fake host, its browser suite run on the merged branch, and joined
    with the real front server, relay and printer connector against two simulated printers (the
    joined `test_browser_printer.py`: pairing and adding through the Printers section, a second
    printer added from the page and sent to while the first prints); shipped Sat 2026-12-19:
    - the gear in place of the reload glyph, the configuration area with its six rules of
      navigation, one form with one guard on every way off, saving with one save id a press, the
      three conflict messages with Save again and Revert, a `422` in the service's words, the
      sentence for `unusable`, the reload waiting while a form is dirty, For download and Add a
      printer type for download ([The configuration area](#the-configuration-area));
    - the Printers section: the rows, a printer's form with the three values fetched once, the
      nozzles, one `PATCH` and one connection change under one press, a printer connector's
      screen, Add a printer connector, Add a printer with its addition id and resend, the removal
      questions, names in place of "the printer" ([The Printers section](#the-printers-section),
      [A printer that cannot be connected to](#a-printer-that-cannot-be-connected-to));
    - the printers list with a front server of before read as one printer, and the printer's
      status following it ([The printers list](#the-printers-list));
    - the plate's target and nozzle chosen by the rule, a target that went, the configuration
      worked out per plate with `configurationFor` and `workedOut()`
      ([Which printer a plate is for](#which-printer-a-plate-is-for),
      [The configuration and the table of settings](#the-configuration-and-the-table-of-settings));
    - the Settings step's Filament, Printer, Nozzle and Profile, the quiet line, the check with
      the hold on Next, and the page lines `catalog_lost_shown` and `printer_type_none`
      ([Filament, Printer and Nozzle](#filament-printer-and-nozzle)); the summary's third line
      ([The header](#the-header));
    - the Layout step's figures line with the sizes only, the centre move, the gone note, "Laid
      out for …" with Go back, and `fitOn` ([What is on the step](#what-is-on-the-step));
    - the Send step's printer choice: its rows and lines, the four outcomes of a change, the held
      change for a nozzle the printer type lacks, the nozzle's line in three cases, the
      free-printer line, the order of lines, the plate-clear line naming the printer connector, the
      other models' refusals and signed-commands warning, no supported printer, the send naming
      the printer, the last printer kept, `printer_chosen`, and a followed print holding Send on its
      own printer only ([The printer choice](#the-printer-choice));
    - the printer-status icon and its details for several printers, "How to pair a printer"
      opening Add a printer connector, and the icon in the area's band
      ([The printer-status icon](#the-printer-status-icon));
    - `reports.pageLine` ([What the wizard reports about itself](#what-the-wizard-reports-about-itself));
      `api.js`'s `single` and the mark on `PATCH`
      ([What every request carries](#what-every-request-carries));
    - the look targets `look-configuration` and `look-printer-choice`.

    Unproven at the H2S and on any printer but the simulated one: everything that reaches a
    printer. Not built in this item: the stored plate's `slices`, which nothing writes, and
    showing a kept slice of another printer type on return to it (`slicing.js`). Open, as
    their sections say: an unreachable slice service during a save
    ([A form and its save](#a-form-and-its-save)); a printer type of another plate size chosen at
    the Send step moving the plate at once, and a print card that names no printer of several
    ([The printer choice](#the-printer-choice)).

### Before other Onshape groups, stage 3

Stage 3 of [the plan before other Onshape groups](../docs/plans/2026-12-17-before-other-groups-plan.md)
brings the screens that edit filaments and profiles, the History, and a plate that is open when
the configuration changes. It changes no front server route; its one new shape is the page line
`config_file_chosen`. Its build records for the page are
[3A](../docs/orchestration/before-other-teams/build/3A.md) (the seams),
[3W1](../docs/orchestration/before-other-teams/build/3W1.md),
[3W2](../docs/orchestration/before-other-teams/build/3W2.md),
[3W3](../docs/orchestration/before-other-teams/build/3W3.md),
[3W4](../docs/orchestration/before-other-teams/build/3W4.md),
[3W5](../docs/orchestration/before-other-teams/build/3W5.md) and
[3J](../docs/orchestration/before-other-teams/build/3J.md) (the joins).

26. **Filaments, profiles, the History and the open plate on the page.** Built Sun 2026-12-20
    against the fake front servers and the fake host, its browser suite run on the merged branch
    (549 tests), and joined with the real front server for the History
    (`together/tests/test_browser_history.py`: a save from a filament's section, its entry in the
    real history list, its file downloaded under the name the History shows, and the file put back
    through the real preview and the save with `from_file`); shipped Sun 2026-12-20:
    - stage 3's sections, the provider, `host.groups`, the keeping back, `configuration.reload()`,
      `buttonOff()` and a `held` conflict, the shared `differences.js` and `profile-changes.js`
      ([Stage 3's sections and the host](#stage-3s-sections-and-the-host),
      [A form and its save](#a-form-and-its-save));
    - a filament's section and Add a filament
      ([A filament's section and Add a filament](#a-filaments-section-and-add-a-filament));
    - a profile's screen, its advanced settings with both flows, Add a profile, and the rows lifted
      into `setting-rows.js`
      ([A profile's screen and its advanced settings](#a-profiles-screen-and-its-advanced-settings));
    - the History with Download, Put back, Put back from a file and `config_file_chosen`
      ([The History](#the-history));
    - advanced settings' tabs, the Filament tab, Save as profile, `filament_overrides` sent only
      when not empty, and the refusal before submitting ([Advanced settings](#advanced-settings));
    - the waiting configuration, `sliceRunning`, the line with Slice again on the Send and Preview
      steps, and `filament_overrides_flows`
      ([A plate that is open when the configuration changes](#a-plate-that-is-open-when-the-configuration-changes));
    - the navigation test over every screen of the three stages, the stage 3 walk and
      `look-configuration`'s 108 pictures.

    Believed: the file chooser and Download inside real Onshape's panel; `config_file_chosen`
    records the chooser's first use, and `config_history_downloaded` a Download's press (whether the
    file then reached the computer only the user sees). Not carried through
    the real front server by the joined suite: Put back by an entry, the filament values and the
    profile check, each held by the front server's suite to the contract's examples, from which the
    fakes are made. A date alone in a file's `at` through the real servers is unshown, since a new
    Onshape group's history holds no entry of PenguinSlicer's own to download.

### The import's build

[The import from Bambu Studio or Orca Slicer](../docs/specs/2027-01-01-slicer-import-design.md), built
Fri 2027-01-01 against the fake front servers, whose answers for it are the real slice service's
([Import from Bambu Studio or Orca Slicer](#import-from-bambu-studio-or-orca-slicer)). Believed: the
file chooser inside real Onshape's panel, and a print with an imported profile.

### The printer choice's build

Of [the plan of the printer choice](../docs/plans/2027-01-01-printer-choice-plan.md), its unit
`wizard-steps` is built against the fake front servers and not yet joined with the real one: the
configuration in use and the order of the opening
([The configuration in use](#the-configuration-in-use)), the printers of every configuration
([The printers list](#the-printers-list)), the rule for new parts and the last printer
([Which printer a plate is for](#which-printer-a-plate-is-for)), one menu on two steps
([The Printer menu](#the-printer-menu)), the lines of a printer whose configuration lacks the filament
or the profile ([Filament, Printer and Nozzle](#filament-printer-and-nozzle),
[The printer choice](#the-printer-choice)), followed prints that name their configuration
([After Send](#after-send)), and the gear and the summary in [The header](#the-header). Against a front
server of before, which knows no `configurations`, the page reads `groups` as the configurations and
each list as that of the configuration it asked for.

### The user documentation

[The user documentation's build plan](../docs/plans/2026-12-21-documentation-plan.md) (its design
[User documentation: design](../docs/specs/2026-12-21-documentation-design.md)), built Mon
2026-12-21 as the wizard's part of its units `help`, `pictures` and `join`, shipped that day:

27. **The help icon, the help overlay, the help lines and the links in one module.** Built
    against the stub help texts, then the rendered ones
    ([The help icon and the help overlay](#the-help-icon-and-the-help-overlay)):
    - the three icons and the dialog in `index.html`, `screen-help.css`;
    - `screen-help-overlay.js`, `screen-help-choice.js`, `screen-help-sentences.js`;
    - the store's `configScreen` and `screenHelpOpen`, the area telling its screen,
      `PRINTERS_SCREENS` exported, and the reload's wait;
    - `reports.js`'s help lines with their own budget and family
      ([What the wizard reports about itself](#what-the-wizard-reports-about-itself));
    - `docs-links.js`, with every link of `outage-model.js`, `printer-model.js`, `send-choice.js`,
      `sending.js` and `config/printers/section.js` moved to it, and the wizard's tests that pinned
      the old addresses changed; `docs/guides/how-to-pair-a-printer.md` turned into a pointer to
      the documentation page, with `user-words.test.js` changed to match.
28. **The pictures command**, `make -C wizard docs-pictures`, with its scene and its tests, and the
    41 pictures taken with the help icon in the header.

    Measured on the merged branch (Mon 2026-12-21, an aarch64 Linux machine shared with other
    work): `make -C wizard test`, Node 2,356 passed in 7.6 s and the tools 472 in 18.4 s;
    `make -C wizard test-browser`, 528 passed in 284.1 s (the three new browser tests about 1.7 s
    of it; [the plan's entry](../docs/plans/penguin-slicer-plan.md#the-suites-past-a-few-minutes)).
    Believed: the help overlay and its new tab inside real Onshape's panel; the help lines show
    its first use there ([the plan's entry](../docs/plans/penguin-slicer-plan.md#the-help-overlay-inside-real-onshapes-panel)).
    Firefox untested, as for the rest of the wizard.

### Claude prints

Built Sat 2027-01-02 against the fake front servers, not yet shipped
([The Claude screen](#the-claude-screen), [The plate engine](#the-plate-engine)).

## Where this guide departs from the mockup's decisions

Whoever builds from [the mockup's decisions](../docs/mockups/print-wizard/DECISIONS.md) follows the
guide where the two differ, in these places. Every other decision cited in this file is followed as
the mockup has it, and the mockup's questions are answered as it has them: M1, faces on the hull; M2,
the mouse like Onshape; M3, parts arrive lying their best way; M6, two buttons and Arrange never
turns; M16, no layout tools beyond the mockup's; M17, leaving the Preview step does not stop the
slice; M29, the bounding-box rule, end patches included, the 30 degrees to tune; M7, M11, M21, M22,
M23, M25, M26 and the 11 px pointer line as the mockup has them. M18 is a departure, below.

| The mockup's decision | What the mockup says | What the guide says |
|---|---|---|
| [The Terms](../docs/mockups/print-wizard/DECISIONS.md#terms), "configuration" | The configuration holds the printer | The paired-printer record links the group to its printer and holds the name the printer reports; the configuration names the printer's Orca profile, from which the plate's size and height come ([The configuration](#the-configuration-and-the-table-of-settings)) |
| [The Terms](../docs/mockups/print-wizard/DECISIONS.md#terms), "group" | A collapsible set of settings in the mockup's view of every setting (advanced settings here) | "Setting group"; "group" is the users who share a configuration and a printer ([Terms used below](#terms-used-below)) |
| [The Terms](../docs/mockups/print-wizard/DECISIONS.md#terms), "administrator"; [decision 42](../docs/mockups/print-wizard/DECISIONS.md#send-step) | An administrator pairs the printer, once, from the computer beside it | Any signed-in user of the group types the pairing code, from any computer ([Pairing a printer](#pairing-a-printer)) |
| [decision 58](../docs/mockups/print-wizard/DECISIONS.md#words-on-the-panel-version-6) | Where a permission matters, the word is "administrator" | No sentence sends the user to an administrator; no user of a group has rights another lacks ([The words it uses](#the-words-it-uses)) |
| [decision 42](../docs/mockups/print-wizard/DECISIONS.md#send-step), [decision 44](../docs/mockups/print-wizard/DECISIONS.md#the-printer-status-icon) | With no printer paired, a message and the "How to pair a printer" link | The pairing form in the printer details only, with that link; the Send step's message is the owner's shorter one, linking to the documentation page on setting up a printer, and has no form ([Pairing a printer](#pairing-a-printer), [When Send is not offered](#when-send-is-not-offered)) |
| [decision 2](../docs/mockups/print-wizard/DECISIONS.md#whole-panel); fake 25 | The header names the configuration; its name links nowhere and the reload glyph reloads nothing | The header names no configuration: the printer chosen says which is in use, and the gear on the top line opens the configuration area, whose closing and saves read it again ([The configuration in use](#the-configuration-in-use), [The configuration area](#the-configuration-area)) |
| [decision 12](../docs/mockups/print-wizard/DECISIONS.md#settings-step-step-2); `QUICK` in the mockup's `js/settings.js` | Each quick change's menu starts with "Default (40 %)", the profile's value, then the other listed values | The menu is the list of values, the profile's among them and chosen when there is no change, with no "Default" entry; a value off the list is one more entry at its top ([The Settings step](#the-settings-step)) |
| [decision 13](../docs/mockups/print-wizard/DECISIONS.md#settings-step-step-2), an on-and-off setting | A box to tick | A menu of "Off" and "On", as the table of settings gives its choices ([Advanced settings](#advanced-settings)) |
| [decision 13](../docs/mockups/print-wizard/DECISIONS.md#settings-step-step-2), Reset all | The button arms itself ("Reset all 2?") and a second press resets | A confirmation joined to the button, Keep my changes first ([Advanced settings](#advanced-settings)) |
| [decision 13](../docs/mockups/print-wizard/DECISIONS.md#settings-step-step-2) | The changes made in the view of every setting last for this page load | The changes are in the browser's storage and outlast a refresh; only the open and closed sections live in memory ([Advanced settings](#advanced-settings)) |
| Fake 13 | The view of every setting shows a sample of 99 settings | Every parameter setting of Orca's, from the table of settings, with Orca's own labels, groups and explanations ([Advanced settings](#advanced-settings)) |
| [decision 17](../docs/mockups/print-wizard/DECISIONS.md#parts-step-step-1) | After 20 seconds of failed retries, a notification that the part was not added, to be clicked or uploaded again | Quiet retries; from 20 seconds the panel line with its countdown, and Try now and Stop while the wait is longer than 15 seconds; up to 300 seconds, then "The server could not be reached." with Try again; nothing dropped, the part keeps its row ([Retrying](#retrying)) |
| [decision 22](../docs/mockups/print-wizard/DECISIONS.md#parts-step-step-1) | Quantities clamp at 150 | One part's quantity clamps at 150; parts that together pass 150 get a red message and Next is off; at most 25 different parts ([The limits on a plate](#the-limits-on-a-plate)) |
| [decision 51](../docs/mockups/print-wizard/DECISIONS.md#units-version-6) | Uploads read in inches unless the configuration says millimetres, with a line of text and no control; a 3MF states its own units | Binary STL only; a switch beside the upload area, "Read STL files in: inches / millimetres", starting at the configuration's value (millimetres in the built-in default) and kept in the browser's storage ([The Parts step](#the-parts-step)) |
| [decision 37](../docs/mockups/print-wizard/DECISIONS.md#send-step); fake 11 | A plate is numbered ("Plate 1, 16 instances, on Shop H2S"; "Downloaded the sliced file of Plate 1") | No plate is numbered and no count of plates is kept; the plate is named by what it holds ("16 instances, on Shop H2S"); a Remove all parts button starts afresh ([The Parts step](#the-parts-step), [After Send](#after-send)) |
| [decision 30](../docs/mockups/print-wizard/DECISIONS.md#preview-step), [decision 31](../docs/mockups/print-wizard/DECISIONS.md#preview-step) | The slicing card has Cancel slice, disabled while the server cannot be reached; a cancelled slice has its message | No Cancel slice and no "cancelled by the user"; a slice ends without a result only when the same plate's later slice replaces it or the slice service is asked to stop ([The slicing card](#the-slicing-card)) |
| [decision 32](../docs/mockups/print-wizard/DECISIONS.md#preview-step) | A timeout suggests a profile with thicker layers | Every failure's sentences are the slice service's, shown as they are (for a timeout: try again, or slice fewer instances at once); Orca's sentence under Details on the two empty-layers failures, as the mockup has it, comes from the error report's `orca_sentence` ([When a slice fails](#when-a-slice-fails)) |
| [decision 33](../docs/mockups/print-wizard/DECISIONS.md#preview-step), how the view draws | The layer preview drawn by the mockup's method | What must be achieved, the appearance, four requirements and stated targets; the method is found while building ([The layer preview](#the-layer-preview)) |
| [decision 33](../docs/mockups/print-wizard/DECISIONS.md#preview-step), no combs and no show-through | At any viewing angle, with no exception for motion | A simpler look is allowed while the view is moving, the four colours kept; the rules hold for the view at rest ([The layer preview](#the-layer-preview)) |
| [decision 45](../docs/mockups/print-wizard/DECISIONS.md#coming-back-to-running-work), [decision 46](../docs/mockups/print-wizard/DECISIONS.md#coming-back-to-running-work), [decision 47](../docs/mockups/print-wizard/DECISIONS.md#coming-back-to-running-work); [Requirements on printer delivery](../docs/mockups/print-wizard/DECISIONS.md#requirements-on-printer-delivery), item 3 | A refresh throws the page's state away and the server finds the user's work; with no slice, an empty Parts step | The browser's storage keeps the plate, with a plate for each tab; a page with parts and no slice opens on its stored step; work does not follow to another browser ([When a user comes back](#when-a-user-comes-back)) |
| [decision 46](../docs/mockups/print-wizard/DECISIONS.md#coming-back-to-running-work), [decision 48](../docs/mockups/print-wizard/DECISIONS.md#coming-back-to-running-work) | The Send step only for a running delivery job; a failed print a notification on the Parts step, the parts not kept | A plate with a delivery job, running or ended, opens on the Send step while its sliced file is kept; a failed print is the failure on the print card ([When a user comes back](#when-a-user-comes-back)) |
| [decision 48](../docs/mockups/print-wizard/DECISIONS.md#coming-back-to-running-work); M18 | After two hours away a finished unsent slice is gone, and the page opens on an empty Parts step | A sliced file is kept two hours after its slice or its last print ended, whichever is later; a returning page whose sliced file has expired keeps the plate and shows the expired message with Slice again ([When a user comes back](#when-a-user-comes-back)) |
| Fake 16 | Cancel sending always works at once | Cancel sending until the relay allows the start; a cancel just after is answered with printer delivery's sentence and the card goes on following ([After Send](#after-send)) |
| Fake 9 | A "plate too large" error against a cap on a plate's volume | No such error; a plate too heavy ends as out of memory or too slow ([When a slice fails](#when-a-slice-fails)) |
| [decision 43](../docs/mockups/print-wizard/DECISIONS.md#the-printer-status-icon), "Failed (red)" | The icon reads Failed in red after a print that failed | No Failed: the word and the dot say only what the printer can do now (Free after any ending); the last ending is a badge on the glyph while it is news (red "!", green tick, grey square), and lines in the printer details and on the Send step ([the design of Mon 2026-12-07](../docs/specs/2026-12-07-last-print-and-printer-state-design.md), [The last print's ending](#the-last-prints-ending)) |
| [decision 60](../docs/mockups/print-wizard/DECISIONS.md#the-users-last-print-version-7) | The last-print note for 12 hours after the print finished, at its time of day | The news window's 12 hours, one figure for every surface, counted from the start of a span; the time in its honest form, "at", "between … and …" or "before …", with the day when it is not today ([The last print's ending](#the-last-prints-ending)) |

**Where what is built still differs from the mockup, the guide unchanged** (phase 5, against the
contract as it stands; each is in its build record's "Targets missed"):

- **The printer-status icon and the details while a plate is on its way** say the share sent
  ("Sending 40%", from `current.sent_percent`) but no time left and no finish, which nothing
  reports before the printer does ([The printer-status icon](#the-printer-status-icon), "As
  built").
- **The print card while the plate is on its way** ([decision 37](../docs/mockups/print-wizard/DECISIONS.md#send-step))
  shows the share sent only once the upload to the printer has begun, and no layer, time left or
  finish until the printer reports them; the mockup's showed 0 %, "0 of 134" and a time from the
  slice's estimate. The icon, the printer details and the card of a print the page does not follow show the same share sent
  (`current.sent_percent`), with no time left or finish, which nothing reports before the printer
  does. Under the track it gives printer delivery's words for the stage, which the mockup's never
  did ([After Send](#after-send), "As built").
- **A failed print's Details** ([decision 40](../docs/mockups/print-wizard/DECISIONS.md#send-step))
  hold what the printer reported (its error code, and that its screen shows the fault and its own
  help), not the mockup's "check the filament path … and the nozzle for a clog": what to check is
  known only from the printer's own help, which printer delivery does not have.
- **The plate is not numbered** on the card ("2 instances, on Shop H2S"), as the guide departs from
  decision 37 above.

### Departures on the owner's order

The owner's review of phase 2 on Wed 2026-12-02 ([the owner's feedback](../docs/phase-2-review-feedback.md))
ordered these departures from the mockup's look, built by batch panel-1
([its record](../docs/orchestration/phase-2-feedback/records/panel-1.md), pictures in
[look/panel-1](../docs/orchestration/phase-2-feedback/look/panel-1/README.md)). The guide lists
them under [The look's departures on the owner's order](README.md#the-looks-departures-on-the-owners-order).
`css/panel.css` stays the mockup's but for type and spacing ([Type and spacing](#type-and-spacing));
every one is in `css/wizard.css` or the page's code.

| Item | What the mockup has | What the wizard does |
|---|---|---|
| 1 | No button that empties the plate | **Remove all parts**, its confirmation "Remove all parts?" with Cancel and Remove all, no "plate" in either ([The Parts step](#the-parts-step)) |
| 2 | The message past 150 instances under the list; the twenty-sixth part a notification; the Layout step's status line a red line without the red message's left edge | Both Parts step red messages (`message`, kind `error`) at the top of the step in `.step-holds`, the refusal with a ×, neither saying "plate", pinned in sight while the list scrolls; on the Layout step the one-line status (`#layout-alert`) above the view takes the red message's style and says what holds Next at the top, and the red messages (`#layout-errors`) stay under the view, as the mockup has them, so the view never moves on the page ([How the panel tells the user something](#how-the-panel-tells-the-user-something), [The limits on a plate](#the-limits-on-a-plate), [What is on the step](#what-is-on-the-step)) |
| 3 | The list of parts in two columns from 680 px | One column at every width; the Parts step at most 480 px wide, held at the left ([Width, look and the three widths](#width-look-and-the-three-widths)) |
| 4 | Filament and Profile side by side and the quick changes two to a row from 480 px, each stretching with the panel | One column at every width; the Settings step at most 480 px wide, held at the left; advanced settings' `.adv-col` stays 480 px ([The Settings step](#the-settings-step)) |
| 5 | The browser's own chevron in each menu | Every menu's own chevron, 12 px in from its right edge (8 px in advanced settings) ([The Settings step](#the-settings-step)) |
| 6 | Infill 15, 25, 40, 60, 100 %; Walls 2, 3, 4, 6 | Infill 10, 15, 20, 30, 40, 50, 90, 100 %; Walls 2, 3, 4, 5, 6 ([The Settings step](#the-settings-step)) |
| 7 | A unit's width varies, so a box after a longer unit ("mm or %") sits further left | Every value box and menu on one right edge: the unit 38 px wide, "X or %" on two lines ([Advanced settings](#advanced-settings)) |
| 8 | A section's heading and a setting group's heading both bold black with the same chevron, a rule under a group's heading | The section's heading a tinted band, pinned while its rows scroll (below 480 px; from 480 px the column's heading is pinned); a group's heading small capitals, grey, semi-bold, no rule, more space above than below; chevrons and rows as the mockup has them ([Advanced settings](#advanced-settings)) |
| 9 | The view of every setting under the mockup's name for it | "Advanced settings" in every sentence a user reads (`ADVANCED_SETTINGS`, `IN_ADVANCED_SETTINGS`, `OPEN_AT`, the header in `index.html`); stored fields, ids and the report's step value `advanced` unchanged, so no stored plate is lost |
| 27 | A sample of settings | The table's 334 settings; nothing for the four text settings not offered ([Advanced settings](#advanced-settings)) |
| 15 | The slicing card's "0:31 elapsed · about 0:44 left", and "taking longer than the expected" in amber | "0:31 elapsed" only; the mockup's `#slice-expected` holds only "no news since …", in amber (batch panel-2, [The slicing card](#the-slicing-card)) |
| 17 | No printer paired: the mockup's message with "How to pair a printer" | "Sliced file cannot be sent directly to printer." and one sentence that is all a link to the documentation page on setting up a printer, in a new tab (batch panel-2, [When Send is not offered](#when-send-is-not-offered)) |
| Send step (Sat 2026-12-05, the owner's testing) | The Send step in two columns from 680 px, the card of what will be printed beside the printer's part; the plate-clear line a filled yellow `.clear-plate` with "⚠"; amber messages with amber bold words; "Print from" under its own heading; one green line for a finished print; "not known yet" for each figure the printer has not given | One column at most 480 px wide, held at the left; one style of message, its kind told by its left edge alone; Print from the summary card's last row; the card of the last print first on the step, sending again under a heading with a secondary Send; a figure not given left out, the time left estimated from the slice's print time ([The Send step](#the-send-step), [After Send](#after-send), [The user's last print](#the-users-last-print)) |
| 29 (Thu 2026-12-03) | A selected instance in its part's colour with a faint dark-blue glow; blue face patches; the parts' colours `#9fb4c8`, `#b7a6d6`, `#9cc9b0`, `#d6c08f`, `#c9a0a0`, `#8fc3d6`, `#b0b0b0` | Every selected instance the one blue `#2f81f7`, a selected one that breaks a rule `#7a0f1a`; white face patches; the slate blue, lavender and sky blue replaced by `#b4bf96`, `#d6a6c8` and `#e0b090` ([The selection's colour](#the-selections-colour); [its record](../docs/orchestration/phase-2-feedback/records/layout-selection-and-shared-orientation.md)) |

### Differences from the mockup of the plan before other Onshape groups

The configuration area with all its sections, the Settings step's printer fields, the Send step's
printer choice and the icon for several printers follow the later mockup
(`docs/mockups/before-other-groups/`). `make -C wizard look-printer-choice` and `look-configuration`
draw them beside its pictures; these differences are left, none ordered by the owner:

| Where | The later mockup | The wizard |
|---|---|---|
| Every `<select>` (Profile, the quick changes) | Every dropdown's arrow 16 × 10 at 10 px in | Version 8's 12 × 8 grey chevron, 12 px in, which `test_settings_step.py` holds; the menus of rows take the new one. A change across the whole wizard and its tests, left for the owner |
| The Settings step | Only Advanced settings under Profile | The quick changes (Infill, Walls, …) under Profile as phase 2 built them; stage 2's specs do not change them |
| Add a printer connector | The steps' list less indented, its link not underlined, the Onshape group's name bold | The list further in, the link underlined, the name not bold (its inputs white since stage 3, one rule in `config.css` for every text box of the area) |
| A printer's screen | Change at the right edge of the access code's and IP address's boxes | Change right after the value, inside the box |
| The printer details for several printers | Not drawn | Drawn from the spec; the icon matches the mockup's header |
| "Laid out for …" on the Layout step | Its own place | Under the view with the step's other messages, as the Layout step draws every message |
| The summary and the button while a change is held at the Send step | The same words | They name the printer chosen while the plate's target is still the one before |
| The search's Brand, Material and Printer menus (stage 3) | A small triangle | The 16 × 10 chevron every menu of the area takes, one chevron across the area |
| A setting PenguinSlicer no longer has (stage 3) | Named by its label | Named by Orca's name (`pressure_advance`), since the table no longer holds its label (3W2, 3W3) |
| Add a filament past 20 filaments (stage 3) | The reason as the button's tooltip | The same, through `buttonOff()`; a touch screen shows no tooltip, so there the user sees only Add off |
| The line "The configuration changed after these parts were sliced." and the Filament tab's states, Save as profile and the refusal before submitting (stage 3) | Not drawn for the plate's steps | Drawn from the specs ([Screens designed in the guide](#screens-designed-in-the-guide)) |

## Screens designed in the guide

These screens and states have never been drawn; they exist only in the guide's words, in the
mockup's look and following its patterns
([Designed here and not in the mockup](README.md#designed-here-and-not-in-the-mockup)). Each is
specified here where the last column says, and each gets the tests of its section.

| Screen or state | The guide | This file |
|---|---|---|
| A sign-in that could not be made, the page after Sign out, and Connect inside Onshape's panel | [Signing in](README.md#signing-in) | [Signing in and signing out](#signing-in-and-signing-out) |
| A filament or profile gone when the configuration is read again, and a configuration the user no longer has | [The configuration in use](README.md#the-configuration-in-use) | [The configuration in use](#the-configuration-in-use) |
| The switch that says how STL files are read, and Remove all parts | [The Parts step](README.md#the-parts-step) | [The Parts step](#the-parts-step) |
| A printer that cannot be connected to: the case's text, the two fields of a change, the troubleshooting details, the followed notice and the Send step's four lines | [A printer that cannot be connected to](README.md#a-printer-that-cannot-be-connected-to) | [A printer that cannot be connected to](#a-printer-that-cannot-be-connected-to) |
| The slicing card without a Cancel button | [Slicing](README.md#slicing) | [The slicing card](#the-slicing-card) |
| A sliced plate that expires, with the page open or found expired on return | [A sliced plate that expires](README.md#a-sliced-plate-that-expires) | [A sliced plate that expires](#a-sliced-plate-that-expires), [When a user comes back](#when-a-user-comes-back) |
| A slice waiting behind others, waiting while the slicer restarts, and no room to wait | [Slicing](README.md#slicing) | [The slicing card](#the-slicing-card), [While the slice service is stopping](#while-the-slice-service-is-stopping), [No room to wait](#no-room-to-wait) |
| The pairing form in the printer details, the Send step's link to it, a wrong code, too many wrong codes, and unpairing | [Pairing a printer](README.md#pairing-a-printer) | [Pairing a printer](#pairing-a-printer) |
| A print gone quiet, one gone quiet at a printer that is Not connected, and Stop following for the sender | [A print that has gone quiet](README.md#a-print-that-has-gone-quiet) | [A print that has gone quiet](#a-print-that-has-gone-quiet) |
| The page reloading itself for a new version | [The page reloading itself](README.md#the-page-reloading-itself-for-a-new-version) | [Reloading for a new version](#reloading-for-a-new-version) |
| What a restart shows: the slicing card starting again, and a printer not heard from yet | [Slicing](README.md#slicing), [The printer-status icon](README.md#the-printer-status-icon) | [The slicing card](#the-slicing-card), [The printer-status icon](#the-printer-status-icon) |
| A printer busy with a print nobody sent from PenguinSlicer | [When Send is not offered](README.md#when-send-is-not-offered) | [When Send is not offered](#when-send-is-not-offered) |
| The limits on parts: 7.5 MB, 25 different parts, 150 instances | [The limits on a plate](README.md#the-limits-on-a-plate) | [The limits on a plate](#the-limits-on-a-plate) |
| Running out of memory | [When a slice fails](README.md#when-a-slice-fails) | [When a slice fails](#when-a-slice-fails) |
| The retry message with its countdown, also for a lost progress stream | [When the server is slow](README.md#when-the-server-is-slow-or-cannot-be-reached) | [Retrying](#retrying), [Progress streams](#progress-streams) |
| The Send step before there is a printer | [The Send step](README.md#the-send-step) | [The Send step](#the-send-step) |
| A confirmation | [How the panel tells the user something](README.md#how-the-panel-tells-the-user-something) | [How the panel tells the user something](#how-the-panel-tells-the-user-something) |
| A part the slice service accepts and the page cannot draw | [A part that cannot be used](README.md#a-part-that-cannot-be-used) | [A part that cannot be used](#a-part-that-cannot-be-used) |
| A part the browser refuses to store | [What the browser keeps](README.md#what-the-browser-keeps-and-why-it-is-the-record) | [What the browser keeps](#what-the-browser-keeps) |
| The Send step in one column with one style of message, the card of the last print, and the estimate of a print's time left | [The Send step](README.md#the-send-step), [After Send](README.md#after-send) | [The Send step](#the-send-step), [After Send](#after-send), [The user's last print](#the-users-last-print) |
| The last ending's badge, its lines in the printer details, the plate-clear line led by it, and a message on the printer's screen | [The last print's ending](README.md#the-last-prints-ending) | [The last print's ending](#the-last-prints-ending) |
| The line "The configuration changed after these parts were sliced." with Slice again (stage 3) | [The configuration in use](README.md#the-configuration-in-use) | [A plate that is open when the configuration changes](#a-plate-that-is-open-when-the-configuration-changes) |
| Advanced settings' Filament tab, Save as profile and a profile with a lost setting refused before the slice (stage 3) | [Advanced settings](README.md#advanced-settings) | [Advanced settings](#advanced-settings) |
| Still open: the icon and the printer details after a print is no longer followed | [After a print is no longer followed](README.md#after-a-print-is-no-longer-followed) | [A print that has gone quiet](#a-print-that-has-gone-quiet) |

## Open items

Every undecided or unmeasured item that bears on building the wizard, each also named where it bears
above. Build what each line says is safe; do not build past it.

- **The layer preview's speed without a graphics card**, the first trial of phase 2
  ([The risks to try first in phase 2](README.md#the-risks-to-try-first-in-phase-2)). Measured: method C
  meets the builder's part, and the view built on it meets it again in the page
  ([The layer preview](#the-layer-preview)). Safe: everything, on method C; open is only the owner's
  part, the renders and the frame rate on the Mac.
- **Laying on a face, auto-orient and Arrange on real exported parts**, the second trial
  ([The risks to try first in phase 2](README.md#the-risks-to-try-first-in-phase-2)). The builder's
  part passed; open is the owner's look at each part's pictures and the round parts exported from
  Onshape, which only the owner can supply. Safe: the rules as built, with their angles as constants.
- **A quick change whose value is not on its menu**
  ([its item](README.md#a-quick-change-whose-value-is-not-on-its-menu)). Safe: its recommendation,
  the value as one more entry at the top of the menu, which is built
  ([The Settings step](#the-settings-step)); open is only the owner's answer.
- **After a print is no longer followed**
  ([its item](README.md#after-a-print-is-no-longer-followed)). Built meanwhile: its recommendation,
  the line in the printer details from `last_print.ended`, never Failed
  ([A print that has gone quiet](#a-print-that-has-gone-quiet)).
- **Saying that a part will need supports**
  ([its item](README.md#saying-that-a-part-will-need-supports)). Build nothing.
- **Who writes the one-line description of a plate**
  ([its item](README.md#who-writes-the-one-line-description-of-a-plate)). Built meanwhile: its
  recommendation, the front server; the page sends no description.
- **What only real Onshape can settle**, in phase 4
  ([its item](README.md#what-only-real-onshape-can-settle),
  [To be confirmed inside Onshape](README.md#to-be-confirmed-inside-onshape-in-phase-4)). Safe: Connect,
  and the panel's headers sent only when known.
- **Whether the browser's storage reliably holds a full plate**
  ([its item](README.md#whether-the-browsers-storage-reliably-holds-a-full-plate)). Safe: the amber line
  and the reports.
- **Whether progress reaches the page unheld when hosted**, phase 3
  ([its item](README.md#whether-progress-reaches-the-page-unheld-when-hosted)). Safe: streams and asking
  behind one interface.
- **A configuration that names a profile the catalog has lost**
  ([its item](README.md#a-configuration-that-names-a-profile-the-catalog-has-lost)). Nothing of the
  wizard's: such a slice fails with the slice service's sentence, Back to Settings.
- **The limit on wrong pairing codes**, phase 5
  ([its item](README.md#the-limit-on-wrong-pairing-codes)). Show printer delivery's sentence.
- **A user's fifth progress stream**
  ([Open items of the other guides](README.md#open-items-of-the-other-guides-that-would-change-the-panel)).
  Safe: ask every `POLL_S` and show nothing of the refusal.
- **A send repeated while its delivery job is live**, **unpairing while a print is followed**,
  **pairing again**, **an old connector**, **the printer's required mode**, phase 5
  ([Open items of the other guides](README.md#open-items-of-the-other-guides-that-would-change-the-panel)).
  Safe: the recoveries in [After Send](#after-send) and [Pairing a printer](#pairing-a-printer), and
  any refusal's sentence shown as it is.
- **Saving while the slice service cannot be reached**, stage 2
  ([its item](README.md#saving-while-the-slice-service-cannot-be-reached)). Built meanwhile:
  "Saving…" through the quiet retries, then the panel line ([A form and its save](#a-form-and-its-save)).
- **Choosing a printer type of another plate size at the Send step**, stage 2
  ([its item](README.md#choosing-a-printer-type-of-another-plate-size-at-the-send-step)). Built
  meanwhile: the centre move at once ([The printer choice](#the-printer-choice)).
- **Unused and unaligned, stage 2**: `FIGURES` in `src/layout-sentences.js` is unused since the
  figures line gives the sizes only; the comment of `storage.js` gives a stored printer target as
  `{printer, name}` though it carries `model` too. Each can go or be corrected with any later change
  of its file.
- **The file chooser and Download inside real Onshape's panel**, stage 3 (the plan's decision 8).
  Safe: the browser's file input and the sliced file's download seam, as built; `config_file_chosen`
  records the chooser's first use, `config_history_downloaded` the press of an entry's Download
  (added by the stage 3 review's fixes), and the wizard's guide
  sends a user whose chooser does not open to a browser tab ([The History](#the-history)).
- **Small leftovers of stage 3**: Save again after a conflict on Add a filament applies the same
  filaments to the newer read with names worked out there, while the green lines told are those of
  the press (rare: another user adding a filament of that name meanwhile); a configuration read
  between a new slice's start and the microtask that sets `sliceRunning` is taken at once and the
  slice just begun is sliced again by the invalidation (right, if wasteful); `differences.js`
  writes `null` for a flow taken away from a built-in default's per-flow value, which the front
  server's rule 10 accepts and no screen has saved yet; Put back asks two requests (the entry and its
  file, for `default_version`), where the history's list could carry `default_version` and make it
  one ([its backlog entry](../docs/plans/penguin-slicer-plan.md#small-leftovers-of-stage-3s-page)).
- **Left open in the contract and owned by the front server's guide**: two requests renewing Onshape's
  tokens at once (phase 4), and Railway's limit on one request, which bounds one part's upload of up to
  7.5 MB and one sliced file of up to 50 MB (phase 3)
  ([Left open by the guides](../contracts/wizard-front-server.md#left-open-by-the-guides)). Nothing for
  the wizard to build differently.
