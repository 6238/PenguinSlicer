# Before other Onshape groups use PenguinSlicer: the plan

This plan builds the five designs that
[the front door of Tue 2026-12-15](2026-12-15-before-other-groups.md) lists and the owner
approved for building on Thu 2026-12-17
([owner feedback, section 12](../orchestration/before-other-teams/owner-feedback.md#12-go-for-building-owner-thu-2026-12-17-about-0030-pt)):
[editing an Onshape group's configuration](../specs/2026-12-15-editing-a-groups-configuration-design.md),
[several printers](../specs/2026-12-15-several-printers-design.md),
[the wider profile catalog](../specs/2026-12-15-wider-profile-catalog-design.md),
[profiles an Onshape group makes for itself](../specs/2026-12-15-group-profiles-design.md) and
[sending to other Bambu Lab models](../specs/2026-12-15-other-bambu-models-design.md), each with
its details file beside it. The sixth design, Sentry, is built and shipped and is not part of
this plan, but for the rows its design already gave the events these designs add.

The specs and their details hold every value, rule, sentence and figure. This plan does five
things: it cuts the work into three stages that each ship alone, it cuts each stage into units
that do not depend on each other once the stage's contracts are settled, it maps each
guarantee to the test that holds it, it assigns what the specs leave to the builder, and it
records the decisions made while planning. The mockup
[before other groups](../mockups/before-other-groups/README.md), at its fourth round, is the
reference for the look, layout, order and words of the new screens at 320, 480 and 640 px;
where a spec quotes a sentence, the spec's sentence stands, and
[the second fixes of round 4](../orchestration/before-other-teams/feedback-round-4-second-fixes.md#where-the-mockup-must-now-follow-the-specs)
and [the first fixes](../orchestration/before-other-teams/feedback-round-4-fixes.md#mockup-sentences-and-screens-that-differ-from-the-specs)
list the screens where the mockup must follow the specs.

[The plan's review](2026-12-17-before-other-groups-plan-review.md) of Thu 2026-12-17 (4
must-fix, 9 should-fix) is folded in, with the orchestrator's rulings on the findings that
needed a decision. The shared brief every unit agent reads is
[the unit brief](2026-12-17-before-other-groups-unit-brief.md). What the owner needs when he
is back is in [For the owner when he is back](#for-the-owner-when-he-is-back).

## For the owner when he is back

Kept current by the orchestrator at each stage's end; this is the state at the end of the
build, Sun 2026-12-20. The one-page picture of the whole is
[what was built and where it stands](../before-other-groups-overview.md), which also holds
the backing for the open choices. Since this section was written: the owner's printer
connector was restarted (the log shows it syncing with its printer at Sun 2026-12-20
18:36 PT), so the restart below is done.

- **What shipped.** Stage 1, the configuration's new form and Orca's wider catalog under the
  screens, shipped Thu 2026-12-17 (the first deploy that morning could not slice and was put
  back within minutes; the fix, and a slice the slice service now makes at its start before it
  counts itself healthy, shipped the same morning). Stage 2, several printers, other Bambu Lab
  models and the configuration area with its Printers section, shipped Sat 2026-12-19 23:41 PT.
  Stage 3, the screens for filaments, profiles and the History, is built and reviewed (Sun
  2026-12-20), with the review's findings fixed: a profile added to G-Flex PETG now slices, and
  "Standard nozzle values on a High Flow nozzle." shows only where it is true. Stage 3 shipped
  Sun 2026-12-20 04:18 PT (commit 70c2c7ee), and its deploy check and the walk after the deploy
  passed.
- **What you must do: restart your printer connector, once.** If you have not restarted it since
  the stage 2 deploy (Sat 2026-12-19 23:41 PT), stop it at its computer (Ctrl-C in its window)
  and start it again, as the section
  [After the update: getting your printer back](../guides/printer-connector.md#after-the-update-getting-your-printer-back)
  of the guide for the printer connector says. No pairing again: it keeps its token and its
  printer, so after the restart the H2S is listed in the Printers section and a send goes
  through. Until then the page shows the H2S as Not connected and says "The printer connector
  <name> needs a restart to take PenguinSlicer's update.", and you cannot send to it, watch or
  stop a print from the page; a print already going at the printer goes on printing. If the H2S
  is not listed after the restart, the guide's last step adds it again from the Printers section.
  This was shown against the simulated printer only.
- **Unproven, and what will show it.**
  - Any X1, P1, A1 or P2S printer: every reading of them is believed until such a printer's
    messages reach the log (its first report sends you the Sentry mail "model not yet seen") and
    [First prints on a new model](../guides/first-prints-on-a-new-model.md) is followed.
  - The H2S with the new printer connector, until your first send after the restart; then a
    printer's screen asking for its serial number, IP address and access code, a 0.4 mm standard
    slice and send, a nozzle swap waited for, and the rest
    [the session at the H2S](../guides/session-at-the-h2s.md#several-printers-and-the-new-nozzles)
    lists.
  - Put back from a file and Download inside real Onshape's panel: no agent reaches real Onshape,
    and the review of stage 3 could not try the file chooser there. Each press of Put back from a
    file writes a line saying how the file chooser ended, so its first real use shows whether it
    opens there; each press of Download writes a line naming the entry, so the log shows the press,
    though only you will see whether the file reached your computer. If the chooser does not open
    in the panel, a browser tab does it.
  - The new screens in Firefox and Safari: every browser test runs in Chromium only, so how the
    configuration area, its file chooser and its downloads behave in the other two browsers is
    unseen.
  - A real printer with stage 3: the review sliced with the real Orca but sent nothing to a
    printer; the first print of a profile your Onshape group made (G-Flex PETG's in particular)
    will be the first.
  - Which of Orca's print settings each Layers takes on printers other than the H2S: worked out
    by rule, not yet seen in prints.
  - What a real printer's certificate gives as its issuer, to note at the session at the H2S.
- **Choices of stage 3 that change something a spec said**, each in the build record named:
  - A second filament made from one catalog filament is named with the next free number,
    "Generic PETG 2", and a name another filament or profile already has is refused with
    capitals and small letters counted alike (3W1, choices 1 and 2; 3W3, choice 6).
  - Add a filament is off past 20 filaments and says why only in its tooltip, as the mockup
    has it; when another user's save leaves no room, there is no Save again, only the reason
    (3J, choices 3 and 4). A touch screen shows no tooltip.
  - A setting PenguinSlicer no longer has is named by Orca's own name ("pressure_advance"),
    since the list of settings no longer holds its label (3W2, choice 2; 3W3, choice 3).
  - A profile PenguinSlicer ships is never refused before a slice and never marked for the
    settings it sets beyond the list, which its screen shows under "Also set by"; a profile an
    Onshape group made is refused at the Preview step for a setting PenguinSlicer no longer has,
    and also for a value it no longer takes, with its own sentence (3W2, choices 1 to 3; 3W3,
    choice 2).
  - Slice again after a configuration change slices again only when the change touches what
    the parts are sliced with; otherwise the sliced file stays and the line goes. A newer
    configuration is also taken when the slice it waited for fails or expires (3W5, choices 2
    and 3).
  - Put back is offered only on a save whose saved copy is kept, and the file of one of
    PenguinSlicer's own entries, which carries a day and no time, is taken as it is (3W4,
    choice 3; 3J, choice 1).
  - The Filament tab asks for the filament's values once; if that fails, the tab alone says so
    and asks again the next time it opens (3W2, choice 4).
  - A file the browser cannot read says "PenguinSlicer could not read <file>, so nothing was put
    back." and points to a browser tab (3W4, choice 9).
  - From the review's fixes ([their record](../orchestration/before-other-teams/build/3X-review-fixes.md)):
    a setting PenguinSlicer ships with G-Flex PETG and sets outside the list of settings (its
    filament id among them) is never "a setting PenguinSlicer no longer has" in a profile copied
    from it; a name typed for a filament or a profile loses characters nobody sees, and a name
    that differs only by a full-width or other compatibility form of its letters counts as taken
    (a letter of another script that looks the same, a Cyrillic "Р", is still another name);
    "What it changes" tells apart settings whose labels read alike ("Fan speed (min fan speed
    threshold) 50 %"), and a price reads "per kg"; the History keeps an entry whose time cannot
    be read, with no time.
- **Choices of stage 2 that change something a spec said**, each in the build record named:
  - The section "After the update: getting your printer back" has no step of pairing again
    or adding the H2S as the plan foresaw: the restart is the whole of it (2J1).
  - A printer type without the nozzle chosen, picked at the Send step, is held there with
    "A Bambu Lab A1 has no High Flow nozzle. Choose a nozzle for … on the Settings step.",
    Change settings and Go back; nothing is sliced until Change settings is pressed (2J2,
    choice 2).
  - On the Settings step a printer that the plate's filament does not fit is greyed ("Not for
    PETG"), and a filament that does not fit after a change of printer or nozzle moves to the
    first that fits, with the notification "<filament> cannot be printed on a <model>." (2W3,
    decisions 7 and 8). Printer type is a menu of rows, where the mockup drew a list box
    (decision 9).
  - A sliced file is kept per printer type and nozzle only in the tab's memory: going back to
    a printer type sliced for earlier slices again, where the spec has the page use the sliced
    file it kept (2W4).
  - The question when removing a printer connector says "delete it from that computer. Its
    files hold their access codes.", since the page's words test refuses "folder" (2W2,
    choice 3).
  - A printer connector started before the update cannot be asked for a printer's three
    values: the printer's screen says at once that it needs a restart, rather than "did not
    answer" after 15 seconds (the review's fixes, F11).
  - The steps of a printer that cannot be connected to point to the printer's screen in the
    Printers section wherever they said "below" (the review's fixes, F3).
  - When a printer connector answers that it does not hold the printer, a printer's screen
    says at once that it did not answer, rather than after 15 seconds (2V, decision 1).
  - A model no table lists is named as the printer reports it, after "Bambu Lab": "PenguinSlicer
    does not slice for a Bambu Lab Stand-in yet." (2M decision 7, 2J1).
  - The front server writes no line of a printer connector's telemetry that may carry a text
    from that computer (an error's message, the certificate's issuer) to its printed output,
    only to the log files, beyond the spec's list of lines naming an IP address (2F,
    decision 5).
  - The Layout step's line "Laid out for <name>, chosen on the Send step." stays until a
    sliced file is made for the plate, so a slice that failed still offers Go back (2J2,
    choice 4).
- **Open doubts of stage 3.** The joined tests carry the History's save, list, Download and Put
  back from a file through the real servers, not Put back of an earlier save, the filament's
  values or the check of a profile, which the front server's own tests hold; the review drove all
  three, and the file of one of PenguinSlicer's own entries, through the real page and servers
  once, and they agreed. Two rare cases, harmless: a Save again on Add a filament after
  another user added one of the same name tells the names of before; a configuration read in
  the instant a slice starts slices that plate again. The rest are small leftovers in
  [the backlog](penguin-slicer-plan.md#small-leftovers-of-stage-3s-page).
- **Points still open with you**, none blocking:
  - The choice of a profile's layers is named **Layers** (Thin, Medium, Thick), as the specs
    and the mockup's fourth round already had it in place of "Quality"; nothing is open here.
  - Orca refuses every built-in profile on the H2S's 0.8 mm nozzle (their supports), which a user
    can now choose: the slice is refused at the Preview step
    ([the backlog entry](penguin-slicer-plan.md#profiles-for-the-real-printer)).
  - G-Flex PETG now slices as Generic PETG with G-Flex's 29 changes: same G-code, but the
    sliced file's summary and the sends report read "Generic PETG"; its filament id is
    unchanged, so sends are unaffected.
  - The fault tables of the X1, P1 and A1 are not taken from Bambu Lab's server: their address
    is in a file of Orca's source not on this machine and the terms are unread
    ([the backlog entry](penguin-slicer-plan.md#fault-sentences-for-the-x1-p1-and-a1)).
  - Recommended and not built: the deploy command puts the slice service back by itself when
    the walk after a deploy fails, as it does not today.
  - PENGUINSLICER-4 in Sentry is open: one failed read of the front server's own record in
    storage, once, on Wed 2026-12-16 05:17 PT.
  - The statbotics mirror's mail rule also fires for PenguinSlicer's issues.
  - The log keeps the printer's own messages whole, a whole serial number or IP address inside
    them, for calibration runs, as you decided on Sat 2026-12-19
    ([your feedback, section 13](../orchestration/before-other-teams/owner-feedback.md#13-whole-serial-numbers-and-ip-addresses-in-the-log-bucket-owner-sat-2026-12-19-about-2255-pt));
    PenguinSlicer's own lines carry at most a serial number's last four characters.
  - What else waits is in [the backlog](penguin-slicer-plan.md#known-future-work), among it a
    save while the slice service cannot be reached, a change of plate size at the Send step, a
    sliced file kept for each printer type, and the link "How to check" on the print card.

## Terms of this plan

- **The integration branch** is `feature/before-other-groups-specs`, in the worktree
  `/repos/popcornpenguins/penguin-slicer/.worktrees/before-other-teams-specs`. It holds the
  specs and `main` merged. Every unit branches from it and is merged back into it by the
  orchestrator.
- **A stage** is a set of units merged into the integration branch, then merged to `main` by
  one pull request and deployed by itself. A stage boundary is the moment a stage is deployed:
  the previous stage's pages, printer connectors and processes then meet this stage's.
- **A unit** is one agent's work in its own worktree on its own branch, built test-first,
  finished when its done-check passes.
- **The contracts unit** of a stage (1A, 2A, 3A) runs first and alone. It settles every shape
  that passes between the stage's other units and lands the seams. Every other unit of the
  stage starts from the integration branch with the contracts unit merged.
- **A seam** is a small hook, signature, data file or fake that a contracts unit lands in a
  shared file, so that two later units each work in files of their own.
- **A join unit** writes the tests that need two units' code and runs the suites that need
  everything merged. It starts once the units it joins are merged.
- **The real-Orca lock** is the file lock `/var/tmp/penguin-locks/real-orca.lock` that every
  agent and person on this machine takes before running the real Orca, so that one real Orca
  runs at a time ([CLAUDE.md, gotchas](../../CLAUDE.md#gotchas-learned-the-hard-way)). Within
  the slice service it is taken by the target `make -C slice test-orca-locked`, which 1A
  builds before any other unit starts; no unit runs the real Orca by any other command but
  `make -C together test-orca`, which takes the same lock.
- **A slot** is the orchestrator's permission for one unit to run. At most four units run at
  once (8 CPUs and 12 GB in the container), and at most one of them runs a browser suite or a
  look target at any moment; a unit starts one only when its message says the browser slot
  is its own.
- **A build record** is a unit's own file under
  `docs/orchestration/before-other-teams/build/<unit>.md`: what it built, every decision it
  settled, each suite's result line.

## The stages, riskiest first

Dependencies decide most of the order. Every screen of the five designs rests on the
configuration stored as differences from the built-in default, on profiles that slice by
their Layers, and on a catalog that holds more than the H2S: a nozzle other than the 0.6 mm
High Flow cannot be sliced for without the Layers and the wider catalog, and a printer type for
download cannot be saved without the configuration's new form. So those come first, though the
printer connector release is the single riskiest change. Within what dependencies allow, each
stage is placed as early as its risk asks.

| Stage | What a user can do after it ships | Deliberately not reachable | What makes it risky |
|---|---|---|---|
| 1. Under the screens: the wider catalog, profiles that slice by their Layers, and the configuration stored as differences | Nothing new on the screen but the reworded sentences ("Onshape group", "PenguinSlicer developers") and the header's "Config: 6238 (Popcorn Penguins)". Every slice now goes through the converted configuration, the table of layers and the wider catalog, and gives the same sliced file as before | Every new route of the front server and the slice service has no caller in the page: no save, no history, no Filament tab, no other printer type or nozzle. The page keeps slicing for the H2S with the 0.6 mm High Flow nozzle | The conversion of a saved configuration is written at the first read, so a wrong conversion changes every print of the Onshape group until it is corrected; the configuration from before is kept untouched, so a correction is possible (see [Shipping](#shipping), "Rollback and recovery"). The slice service loads 1,653 profiles at its start, so its memory and start time at Railway meet the health check and the 6,000 MB ceiling for the first time. Typed filament values reach Orca's files for the first time (the routes exist, unreached) |
| 2. Several printers and other Bambu Lab models: the one printer connector release | Open the configuration area from the gear; pair printer connectors and add printers by serial number, IP address and access code; see each printer's three values on its screen; keep a list of nozzles; remove printers and printer connectors; choose the printer and nozzle on the Settings step, so a 0.4 mm standard nozzle can be sliced for; change printer at the Send step; wait for a nozzle swap; add printer types for download; send to an X1, P1 or A1 as a believed model; read the two new guide pages | The configuration area lists only Printers: no filament's section, no Add a filament, no History (its entries are written from this stage on), no profile's screen, no Filament tab, no Save as profile | One printer connector release with no old and new together. **From the deploy until the owner restarts the shop's printer connector (and, if the connector shows a pairing code, pairs it again and adds the H2S on the page), he cannot send to the H2S, see its state, nozzle, filament sources or a going print's progress, or stop a print from the page, and the printer's messages are not kept.** He can still open the page, slice, download a sliced file and use the configuration area; the H2S is listed as Not connected with "needs a restart", and a print already going at the printer goes on printing. The relay's core (`service.py`, 4,192 lines) and the printer connector's run loop are rekeyed by printer. An access code lives only in a settings file, so a wrong "forget" loses it. A printer's whole serial number, IP address and access code pass through the relay's memory to the page for the first time. The merge of reports and the start message change on the H2S's own path. Everything about the other models is believed |
| 3. The configuration area's filaments, profiles and History | Add filaments by searching the catalog; rename and remove filaments; make, change and remove profiles; Save as profile from advanced settings with its Filament tab; see what a profile changes on every printer; History with Download, Put back and Put back from a file; see a lost or no-longer-offered entry; be told when the configuration changed after a slice | Nothing of the five designs is left unreachable. The retirements of shapes kept for pages of before wait for 7 days of logs (Known future work) | The largest surface of screens, but low in feasibility risk: every server route it calls shipped in stage 1. A file put back is hostile input. The file chooser inside Onshape's panel cannot be tried here |

A screen is never shipped half working: in stage 2 the configuration area's list holds only
the sections built (Printers), so the frame is whole and the missing sections are absent, not
broken; in stage 1 no page code calls a new route.

## Units

Every unit is built test-first in its own worktree,
`/repos/popcornpenguins/penguin-slicer/.worktrees/bog-<unit>` (lower case), on the branch
`feature/bog-<unit>-<word>`, made from the integration branch. "Parallel" in a stage's table
means the unit edits no file another parallel unit of that stage edits, so any of them may run
at the same time; each stage's **Run order** paragraph says which run together. The
orchestrator gives at most four slots at once and at most one browser slot (see the term
"A slot").

**What no two units use at once.**

- **The real Orca:** only under the real-Orca lock (`flock`), through
  `make -C ROOT/slice test-orca-locked` (with `TESTS=<file>` for one file) or
  `make -C ROOT/together test-orca`. 1A builds the first target and runs it once; then 1B, 1C
  and 1J run it, and the lock makes them wait for each other. The target runs pytest bounded
  by a time limit and a memory limit on pytest itself, and does not depend on `orca-source`,
  which reaches the network when its stamp differs. A unit worktree never runs
  `make -C slice install`, `install-orca` or `orca-source`: it links `ROOT/slice/tools` to the
  main checkout's `/repos/popcornpenguins/penguin-slicer/slice/tools` (Orca 2.4.2 and the
  three source files; `orca-source/VERSION` holds 2.4.2 and the source's hash) and runs
  `make -C ROOT/slice sync`. `make -C together test-orca` calls `install-orca`, which then
  finds Orca's stamp equal and reaches nothing.
- **Browsers:** `make -C wizard test-browser`, the look targets and `make -C together test`
  each start Chromium; one at a time across the build, in the browser slot. The Node fast suite
  runs with `NODE_TEST_FLAGS=--test-concurrency=2`.
- **Ports:** no test uses a fixed port; every server a test starts listens on port 0.
- **Outside services:** no unit reaches Railway, Cloudflare, Sentry, Onshape, Bambu Lab, GitHub
  or a printer. Deploying is the orchestrator's, at each stage's end.

### Stage 1 units

| Unit | Components | Delivers | Runs |
|---|---|---|---|
| 1A Contracts, seams and the words | contracts, every component's sentences | Every stage 1 shape under "To be built" with its examples; the built-in default's format 2 file; the seams; the reworded built sentences and the service's words as built | First, alone |
| 1B The catalog | slice, delivery (one rule) | The wider catalog, the offered list, the table of layers, the table of settings' format 2 served, the catalog routes, `nozzle_flow`, `printer_model`, the one-off slice per printer type and nozzle, the real-Orca proofs of the conversion | Parallel |
| 1C Filament settings and profile checks | slice, contracts' bounds script | The table builder's filament settings and their classification, `filament_overrides` checked and built, `POST /profiles/check`, `GET /filament-values`, the copy of the built-in default's values, the real-Orca proofs of filament changes and G-Flex PETG | Parallel |
| 1F The configuration's new form | front | The merge, the conversion, the `shape=new` read, the save with its identifier, the file's preview, `POST /api/profiles/check`, the slice job's names and Layers, the copy command | Parallel |
| 1H The configuration's history | front | The history's storage and retention, its lines, PenguinSlicer's entries, the printer entries' writer, the history routes and the file route | Parallel |
| 1P Pass-through routes and log reports | front | The table of settings' format passed on, the catalog and filament-values routes passed through, the sends report's names, the report of routes kept for pages of before | Parallel |
| 1W The page reads the new configuration | wizard | The page reading `shape=new`, the table's format 2 and the catalog entries; `process` from the table of layers; ids in the stored plate; filaments sorted by name; the header's name; the older-answer rules | Parallel |
| 1J Joins | slice, together | The test of every built-in default profile against the real catalog; the joined walks on format 2 and the entries route; the whole real-Orca suite and the joined suite on the merged branch | After 1B, 1C, 1F, 1P, 1W |
| 1D Documents and the closing of the contracts | docs, every component's guide and details, contracts | Every document of stage 1, the mockup's corrections, the shapes moved out of "To be built" | Last |

**Run order, stage 1.** 1A alone. Then 1B, 1C, 1F and 1H together (four slots); 1P and 1W
each take the next slot that frees. Of these, 1W is the only one with a browser suite (once, at
its end). 1J starts once 1B, 1C, 1F, 1P and 1W are merged (1H may still run beside it); 1D
starts once every other stage 1 unit is merged, alone.

#### 1A Contracts, seams and the words

**Builds.** The "To be built" sections and their examples under
`contracts/examples/to-be-built/` for every stage 1 shape:
[the plate configuration](../specs/2026-12-15-wider-profile-catalog-design-details.md#the-plate-configuration)
(`nozzle_flow`, the usable area's wording) and its `filament_overrides`
([profiles' contracts](../specs/2026-12-15-group-profiles-design-details.md#contracts-to-be-built));
the sliced file's `printer_model`; the table of settings' format 2 with `filament_settings`,
`nil_allowed`, `nil_label` and `min_exclusive`; the slice service's HTTP interface (format 2
table, `POST /catalog/entries` with the `process_names` field of decision 6 and its bounds,
`GET /catalog/offered`,
`GET /filament-values`, `POST /profiles/check`, the new codes); the configuration's format 2
([the details](../specs/2026-12-15-editing-a-groups-configuration-design-details.md#an-onshape-groups-differences-format-2):
the built-in default's file, the differences, the entry of a profile, rules 7 to 12, the merge,
the configuration file); the wizard and the front server (the `shape=new` read, the save with
`save`, `put_back` and `from_file`, the history routes, the file route, the file's preview,
`POST /api/profiles/check`, `GET /api/filament-values`, the catalog pass-throughs, the submit's
`config_filament_id` and `config_profile_id`, the codes, the amended rule "a format the page
asks for"); the error report's new codes and kinds (`front.configuration_invalid` becomes a
failure of the service).

As built, in one commit across every component (the contracts' rule "A change in one commit"):
the service's words "Tell PenguinSlicer developers what you were doing when it happened." in
`contracts/error-report.md`, `check_user_words.py`, the slice service, the front server, the
relay and the wizard with every example that carries them; the built sentences reworded to say
"Onshape group" (the relay's three, `front.group_not_allowed`, the printer connector's line in
`config.py`, the wizard's `YOUR_GROUP` as "your Onshape group").

`check_user_words.py` gains, each with a planted fault in `--self-test`: "the PenguinSlicer
team" as a retired phrase; "group" or "groups" as a whole word not preceded by "Onshape " in a
message or remedy, and in the sentence modules' string literals, with an allow list naming each
exception and its reason; a name inside quotation marks in a message or remedy.

**Seams and data.** `front/src/penguin_front/default_configuration_2.json`, equal to
`contracts/examples/to-be-built/configuration-default-2.json`, written by the conversion's rule
(every profile's `layers` per the profiles design's table, G-Flex PETG's `dgflex` with its 29
`filament_overrides`, fixed ids beginning with `d`, `changes` with the G-Flex entry) and checked
by the front server's own parse. `records.FORMATS` gains `configuration` 2 and
`configuration_history` 1. `front/src/penguin_front/configuration_history.py` with
`record_save(...)`, `lines_between(old, new)` and `record_printers(...)` as signatures that do
nothing (1H fills them; 1F calls them). `slice/src/penguin_slice/settings/table-format-1.json`,
a copy of today's stored table, kept for pages of before.
`settings_table.validate_overrides(raw, entries=None)`, which checks against the array given
(1C passes `filament_settings`). Two empty route modules registered in `web.create_app`,
`catalog_routes.py` (1B) and `profile_routes.py` (1C). In the front server, two empty route
modules added to the one tuple of `app.py` that registers every routes module:
`front/src/penguin_front/catalog_routes.py` (1P) and `history_routes.py` (1H); after 1A nobody
edits `app.py` in stage 1. The target `make -C slice test-orca-locked [TESTS=<file>]` in
`slice/Makefile`: `flock` on the lock path `together/Makefile` uses
(`/var/tmp/penguin-locks/real-orca.lock`, the folder made first), pytest run from the slice
service's own environment under `timeout --kill-after=10` and `prlimit --as` on pytest itself,
one test at a time, no dependency on `orca-source`; 1A runs it once on one existing real-Orca
file to show it takes the lock and passes. `plate_configuration.py` accepting
`nozzle_flow` and `filament_overrides` by form only (a string of the two words; an object of
strings), the meaning left to 1B and 1C. The front server's Sentry `ROUTES` rows and
`contracts/examples/sentry-events.json` for `configuration_history_failed` and the unusable
configuration, as [the Sentry design's details](../specs/2026-12-15-sentry-design-details.md)
give them (decision 17). The wizard's fake front servers (`wizard/tests/fakes/front_server.js`,
`wizard/tests_browser/fake_front_server.py`) answering `shape=new`, format 2, the entries and
offered routes from the examples, and as a front server of before. The front server's fake
slice service answering the new routes from the examples. `make -C slice previous-release` run
before any interface changes, so the fast suite tests the previous release's requests against
the new service.

**Files.** `contracts/**`, the files named above (with `slice/Makefile` and
`front/src/penguin_front/app.py`), each component's errors and sentence tables for the reworded
sentences.

**Done-check.** Every fast suite (`make -C slice test`, `make -C front test`,
`make -C wizard test`, `make -C delivery test`, `make -C onshape test`, `make -C deploy test`)
and the five contract scripts, `check_user_words.py --self-test` and
`check_to_be_built.py --self-test`; `make -C slice test-orca-locked TESTS=<one existing file>`
once.

#### 1B The catalog

**Builds.** [The wider profile catalog's details](../specs/2026-12-15-wider-profile-catalog-design-details.md):
"What the build takes" (every single-nozzle model, the flows from the variant list, the
two-nozzle models skipped, the string fit, `no_high_flow_form`, the G-Flex own file kept and
listed `not_offered`), "How it is stored" (the grouped tree, `index.json`), "The process values"
worked out at start, "The offered list" with its rules, the table of layers written by the build
([the profiles design's rule](../specs/2026-12-15-group-profiles-design-details.md#the-table-of-layers)),
"Which printer type and nozzle" on the slice side (`choose_profiles` with `nozzle_flow`,
`nozzle_volume_type` written at assembly), "What the slice service checks", the summary's
`printer_model`, the slice job's line gaining `nozzle_flow`, the format 2 table and the kept
format 1, `POST /catalog/entries` (with `process_names`, decision 6) and `GET /catalog/offered`,
`write_filament_profile_names.py` growing to 233 with the relay's copy. The relay's 0.2 mm rule
in `delivery/relay/penguin_delivery_relay/plate_fit.py`.

The one-off slice per printer type and nozzle: the target `make -C slice catalog-calibration`,
run once by this unit under the real-Orca lock, its record under
`docs/orchestration/catalog/records/`, each pair that fails or names another nozzle listed in
`not_offered` with the record's words, and the check of standard values on a High Flow nozzle
(if Orca does not use them, those fits are left out, as the spec says, and the build record
says so for the owner). The record holds, for each pair, the printer type and nozzle, the
verdict and Orca's sentence only: no path, host name, user name or other output of this
machine. It is committed on 1B's branch, and before that branch is merged an agent who did not
make it reads it for paths, host names and user names (the orchestrator sends that reader).

**The slice service's start and memory with the whole catalog, as a gate.** Railway's health
check waits 300 s (`deploy/settings.toml`, `health_timeout_s`) and the slice container's
ceiling is 6,000 MB, which must also hold Orca's slices of 1 to 2 GB each. 1B measures, on this
machine, the start until `GET /health` answers and the loaded service's high-water mark
(`VmHWM`, read from `/proc/<pid>/status`), and writes both into its build record (1D moves
them into the slice service's details).
The gate: the high-water mark under 3,000 MB (half the ceiling); a start over 150 s (half the
health check's wait), confirmed on a quiet machine, is reported before anything ships, since a
duration never fails a test. A fast test holds that the process loads the catalog once (one
load however many requests ask for it), asserting the memory figure and only reporting the
time. 1J repeats the measurement on the merged branch, with 1C's table and filament values in.

Real-Orca tests, in `slice/tests_orca/`: the H2S 0.4 mm standard and the A1 0.4 mm slices
asserting the summary's diameter, flow and model;
`test_converted_default_profiles_slice_as_before` (every built-in default profile as format 1
named it and as converted, on the H2S 0.6 mm High Flow nozzle, G-code equal but for the lines
naming the profiles, Pulley included); the sample part sliced with each row's three sets on one
nozzle of each printer type. Each runs through 1A's `make -C slice test-orca-locked`.

**Files.** `slice/scripts/flatten_orca_profiles.py`, `slice/src/penguin_slice/profiles/**`
(catalog, `layers-table.json`, the offered list), `print_config.py`, `settings_table.py`,
`catalog_routes.py`, `plate_configuration.py` (the meaning of `nozzle_flow`), the summary writer,
`slice/scripts/write_filament_profile_names.py`, `slice/Makefile` (the target
`catalog-calibration`; 1A's `test-orca-locked` left as it is), `slice/tests/`,
`slice/tests_orca/`, `contracts/examples/filament-profile-names.json` and the relay's copy,
`delivery/relay/penguin_delivery_relay/plate_fit.py` and its test.

**Interface.** Writes `index.json` and `layers-table.json` in the shapes the details give (1C's
table builder reads `index.json`); answers the routes as 1A's examples fix them.

**Not at the same time.** The real Orca, under the lock only.

**Done-check.** `make -C slice test`, `make -C delivery test`, the five contract scripts,
`make -C slice test-orca-locked` once at the end, and the memory gate above.

#### 1C Filament settings and profile checks

**Builds.** [The classification](../specs/2026-12-15-group-profiles-design-details.md#which-filament-settings-are-offered-the-classification)
(`make_settings_table.py` reading `s_Preset_filament_options`, `TabFilament::build` and
`filament_options_with_variant`; `classification.json`'s `filament` object; the build failing on
a setting classified nowhere or a text setting offered; `follows_nozzle`; the added bounds;
`nil_allowed`, `nil_label`, `min_exclusive`); the stored table's format 2 (defaults kept,
`process_values` and `catalog` dropped); `make_settings_bounds.py` over `filament_settings` and
the regenerated `settings-at-bounds.json`; the plate configuration's `filament_overrides`
checked and built into the slice job's own filament file (`filament_build.py`); the one check
function (`profile_check.py`, with `printer_limits`); `POST /profiles/check` and
`GET /filament-values` in `profile_routes.py`; `slice.bad_filament_overrides`,
`slice.unknown_filament`, `slice.setting_past_printer_limit`; `default_profile_values.json`
(the built-in default's values for settings the page does not offer), held equal to the
contract example of the built-in default by a fast test (decision 24); the hostile-input tests.

Real-Orca tests: the sample part with `{"nozzle_temperature": "240", "fan_max_speed": "50"}`
over Generic PETG's H2S profile; G-Flex PETG sliced with the own filament profile and with the
built-in default's entry, G-code equal but for the lines naming the filament profile; the least
accepted `filament_diameter` and `filament_max_volumetric_speed`; each built-in default profile
once on the H2S 0.2 mm and 0.8 mm nozzles, recording what Orca does.

**Files.** `slice/scripts/make_settings_table.py`, `slice/src/penguin_slice/settings/`
(`classification.json`, `table.json`), `filament_build.py`, `profile_check.py`,
`profile_routes.py`, `default_profile_values.json`, `errors.py` (three codes),
`contracts/scripts/make_settings_bounds.py`, `contracts/examples/settings-at-bounds.json`,
`slice/tests/`, `slice/tests_orca/` (its own files).

**Interface.** Reads 1A's `validate_overrides(raw, entries)` seam and `index.json` as the
details fix it; writes `table.json` in the shape 1A fixes, which 1B's `settings_table.py` serves.

**Not at the same time.** The real Orca, under the lock only. `make -C slice orca-source` is not
run: the source comes through the link to the main checkout.

**Done-check.** `make -C slice test`, `python3 contracts/scripts/make_settings_bounds.py --check`
and the other four scripts, `make -C slice test-orca-locked` for its own real-Orca files.

#### 1F The configuration's new form

**Builds.** [Editing's details](../specs/2026-12-15-editing-a-groups-configuration-design-details.md):
"The built-in default and an entry" (the file read, `default_version` derived and recomputed by
a test), "An Onshape group's differences, format 2" (rules 7 to 12, the merge, names in one
place, the slice service's check at a save, the conversion of format 1 with every shape it
names), "Storage, and the move during a deploy", "Reading and saving" (the read, the save with
its identifier and repeat, `409`, `422`, `429`, `503`, `put_back`, `from_file` and its name
rule), the file's preview route, and the error codes. From the profiles design: the save asking
`POST /profiles/check` with `printers` empty, `POST /api/profiles/check` for the Settings step,
the slice job's `layers`, `config_filament_id`, `filament_name`, `config_profile_id`,
`profile_name` written from the merged configuration, and
[the copy command](../specs/2026-12-15-group-profiles-design-details.md#a-profile-made-on-the-page-shipped-with-penguinslicer)
`python -m penguin_front profile-to-default` with `make -C front profile-to-default ARGS=`.

The conversion asks the slice service for what it needs (decision 6): the catalog's printers
from the format 2 table, and the table of layers' row and the named Orca print settings' values
from `POST /catalog/entries`. It writes nothing while the slice service cannot be reached; the
read then answers `503 front.slice_unreachable`, which the page retries. A format 1 `process`
the route's bounds refuse (a name longer than the route's 120 characters, or past the count of
names 1A fixes for `process_names`) is never sent: the conversion reads it as a `process` the
catalog lacks (Medium, no carried change), so a hand-written document never fails its read for
ever; `front/tests/test_configuration_formats.py` holds both cases.

**Files.** `front/src/penguin_front/configuration.py`, `configuration_merge.py` and
`configuration_formats.py` (new), `slice_client.py` (the calls it adds), `slices.py` (the
submit's ids, names and Layers), `__main__.py` (the copy command), `front/Makefile`,
`front/tests/` (its own files).

**Interface.** Calls 1H's `record_save` and `lines_between` through 1A's seam, and the slice
service's routes through the fake slice service from 1A's examples.

**Done-check.** `make -C front test` and the five contract scripts.

#### 1H The configuration's history

**Builds.** [The history](../specs/2026-12-15-editing-a-groups-configuration-design-details.md#the-history):
heads, documents and the unusable copy under `config-history/<group>/`, written after the
conditional write, retention of 100, `configuration_history_failed`, the lines between two
merged configurations with every `what` and `how`, PenguinSlicer's entries worked out from the
built-in default's `changes` and shown only where they reached the Onshape group,
`record_printers` with its one-entry rule for a repeated identifier, `GET /api/configuration/history`,
`GET /api/configuration/history/<entry>` with `404 front.configuration_save_unknown`, and the
file route with the configuration file's shape.

**Files.** `front/src/penguin_front/configuration_history.py`, `history_routes.py` (registered
by 1A), `front/tests/` (its own files).

**Interface.** Fills 1A's three signatures; tests them with merged configurations built in the
test.

**Done-check.** `make -C front test` and the five contract scripts.

#### 1P Pass-through routes and log reports

**Builds.** `GET /api/settings-table?format=2` passed on, `POST /api/catalog/entries`,
`GET /api/catalog/offered` and `GET /api/filament-values` passed through (signed in, for no
Onshape group or with its check as each contract says, compressed when accepted,
`front.slice_unreachable` when the slice service does not answer), the page's
`POST /api/catalog/entries` passed on with any `process_names` field removed, since that field
is the front server's own (decision 6; a test in `front/tests/test_catalog_routes.py`); the log reader's
`--report sends` naming the filament and the profile from the slice job's line, reading slice
lines from two hours before the span; a report of requests to the routes kept for pages of
before (`GET /api/configuration` without `shape=new`, the table's format 1, and from stage 2
`GET /api/printer`), for the retirement rule's 7 days (`--report kept-routes`, *proposed*).

**Files.** `front/src/penguin_front/settings_table.py`, `catalog_routes.py` (registered by
1A), `log_reading.py`, `front/tests/` (its own files).

**Done-check.** `make -C front test` and the five contract scripts.

#### 1W The page reads the new configuration

**Builds.** The read `GET /api/configuration?shape=new` at the moments editing's details name
(coalesced, at most once a second when a menu opens), then the catalog entries for the
configuration's printer type and nozzle; the table of settings' format 2 and advanced settings'
profile values from the entries' `process_values`; `process` written from the table of layers'
row and the profile's `layers`; `config_filament_id` and `config_profile_id` in the submit and
in the stored plate, `settleChoice` by id then by name; `CONFIG_NOW_USES` reworded to "The parts
now use …"; filaments sorted by name after case folding; the header's name always the Onshape
group's; an answer in format 1, or older by `X-PenguinSlicer-Version` than one already heard,
ignored or retried quietly as editing's storage section says. The page still slices for the
built-in default's printer type and nozzle (decision 3).

**Files.** `wizard/src/opening.js`, `configuration.js`, `settings.js`, `plate-configuration.js`,
`storage.js`, `sentences.js`, `wizard/tests/` (its own files).

**Interface.** Reads the fake front servers that 1A extended from the examples.

**Done-check.** `make -C wizard test` and the five contract scripts; `make -C wizard
test-browser` once at the end.

#### 1J Joins

**Builds.** In the slice service's fast suite, the test that every built-in default profile
meets the check on every catalog printer profile and flow its catalog filament fits (needs 1B's
catalog and 1C's check). The joined walks (`together/tests/test_walk.py`,
`test_browser_walk.py`) moved to the format 2 table and the entries route: they show that the
real front server and slice service agree on the new routes, which no fake shows. Then, on the
merged integration branch: `make -C slice test-orca-locked`, `make -C together test-orca` (it
takes the lock), `make -C together test`, `make -C wizard test-browser` (the browser runs in
the browser slot, one after the other), and 1B's measurement of the slice service's start and
high-water mark again, with 1C's table and filament values merged, written into its build
record beside 1B's figures.

**Done-check.** Those runs pass; each passing run is quiet; the high-water mark is under 1B's
gate.

#### 1D Documents and the closing of the contracts

**Builds.** Every document the table under [Documents that ship with the code](#documents-that-ship-with-the-code)
gives stage 1, the mockup's corrections, and the closing of the contracts (decision 9): each
shape built in stage 1 moved out of "To be built" into its contract's body, its example moved
over the as-built path and its row removed from `contracts/examples/to-be-built/README.md`,
every test's path to it repointed.

**Done-check.** Every fast suite, the five contract scripts, no test naming a path under
`contracts/examples/to-be-built/` for a shape built in the stage, every relative link resolving.

### Stage 2 units

| Unit | Components | Delivers | Runs |
|---|---|---|---|
| 2A Contracts and seams | contracts, every component | Every stage 2 shape under "To be built"; every printer example and fake body with the new fields; every new error code with its sentences; the shared pure functions of the page; every call site in a file one unit owns and another unit fills; the page's wiring in `main.js`; the snapshot of the printer connector as released | First, alone |
| 2R Relay: printers and printer connectors | delivery (relay) | Records per printer connector and per printer, their states and conditional writes, pairing, adding, removing, forgetting, settling, the upgrade, the send and the start gate by printer, renames, the list of nozzles, the history entries due | Parallel |
| 2V Relay: the three values and the day's ceiling | delivery (relay) | The fetch of a printer's three values, the connector's answer route, `values_in_hand()` amended, the day's ceiling per printer with `printer_messages_day` | Parallel |
| 2M Relay: other Bambu Lab models | delivery (relay), front (guide pages), docs/guides | The family table, standings, the model's identity, the refusals and warning at Send, `printer_family`, `printer_model_not_yet_seen`, the fault and reading lookups keyed by model, the two new guide pages | Parallel |
| 2C Connector: several printers | delivery (connector) | The settings file as a list with one writer, one link per printer, additions checked off the sync loop, `forget` and the rules for refusals, pairing again, the answer for the three values, `pair` without prompts | Parallel |
| 2N Connector: one reading for every model | delivery (connector, simulator) | The merge, the gate on whole reports, the whole report before a start, the start as the connector's own message, the notes for a believed model, the simulated printer's new keys and scenarios | Parallel |
| 2F Front server: the printer routes | front | `GET /api/printers`, the six writes and the fetch, the send naming a printer, the routes kept and retired, the log's withholding, the history writer passed to the relay, the page's lines | Parallel |
| 2W1 Page: the configuration area and saving | wizard | The gear, the area's frame with its six rules, one form at a time with its guard, the save with its identifier, retries and conflict messages, For download and its task | Parallel |
| 2W2 Page: the Printers section | wizard | The Printers section's rows, a printer's screen (name, three values, nozzles, the second part's table), a printer connector's screen, Add a printer connector, Add a printer, removals | Parallel |
| 2W3 Page: the Settings and Layout steps | wizard | Filament, Printer, Nozzle and Profile in order, the quiet line, a change refused for the printer and nozzle, the filament fit marks, the summary, the plate's target and nozzle, the Layout step's figures | Parallel |
| 2W4 Page: the Send step and the printer-status icon | wizard | The printers list polled, the printer choice at Send, the nozzle's line, the free-printer line, the four outcomes of a change and Go back, sliced files per printer type and nozzle, the order of lines, the other models' refusals and warning, the icon and the printer details for several | Parallel |
| 2J1 Joins: the orderings and the printer connector as released | delivery | The table of required orderings, both halves on one fake clock; the printer connector as released run against the new relay | After 2R, 2V, 2M, 2C, 2N |
| 2J2 Joins: joined, browser and look | together, wizard | The changed joined printer tests, the navigation test, the look targets for stage 2's screens; `main.js` after the wizard units | After every stage 2 unit but 2D |
| 2D Documents and the closing of the contracts | docs, guides, every component's guide and details, contracts | Every stage 2 document and guide, "After the update: getting your printer back", the shapes moved out of "To be built" | Last, after 2J1 and 2J2 |

**Run order, stage 2.** 2A alone. Then the relay and connector units first, being the
riskiest: 2R, 2C, 2N and 2V together (four slots). As each finishes, the next slot goes to 2M,
2F, 2W1, 2W2, 2W3 and 2W4, in that order, never more than four at once. Each wizard unit runs
its browser suite once at its end in the browser slot, one at a time. 2J1 starts once 2R, 2V,
2M, 2C and 2N are merged (wizard units may still run beside it); 2J2 once every unit but 2J1
and 2D is merged, and it takes the browser slot; 2D once 2J1 and 2J2 are merged, alone. Each
unit's files are listed in its section; no file is in two units that may run at the same time
(the list under [Shared files and their owners](#shared-files-and-their-owners)).

#### 2A Contracts and seams

**Builds.** [Several printers' contract changes](../specs/2026-12-15-several-printers-design-details.md#contract-changes)
under "To be built": the connector and the relay (abilities `several_printers` and
`printer_values`, the pair offer and its answer with `kept` and `earlier_removed`, the sync body
and answer, `403 removed`, telemetry's `printer`, `values_asked` and the answer route, the start
gate, body sizes), with the "Example" and "Keys" tables `check_to_be_built.py` reads; the relay
and its caller (every call of the table, the `history` callable, `printer_messages_day`,
`values_in_hand()` amended); the wizard and the front server (`GET /api/printers`, the six writes
and the fetch, the send's `printer`, the kept and retired routes, `printer_chosen`,
`printer_case_shown`'s `printer`). [Other models' contract changes](../specs/2026-12-15-other-bambu-models-design-details.md#what-a-user-sees-contracts):
`model_standing` and `printer_warnings` on the printer object, `printer_family` on each sync
answer printer, `KEEP`'s three keys, the start's answer passed on. Every printer object example
and every body of `wizard/tests/fakes/printer-cases.json` gains and loses the fields
([the gotcha](../../CLAUDE.md#gotchas-learned-the-hard-way)); a shape a page must still read
from a front server of before goes to `wizard/tests/fakes/before/`.

Every new error code of the relay and the front server, with its status, kind and sentences, in
the components' error tables (data only) and as examples, passing `check_user_words.py`.

**Seams in the relay.** `service.py` is 2R's in stage 2, and 2V and 2M never edit it, so 2A
lands in it every call into their modules, each calling a function that answers as the code
does today until its unit fills it:

- `delivery/relay/penguin_delivery_relay/model_families.py` (2M fills it), with
  `model_standing(model)` and `printer_family(model)` answering from a table holding only the
  H2S (`seen`), every other model `model_not_known`; `send_refusal(printer, plate)` (None today),
  called once among the send's refusals beside `plate_fit.nozzle_refusal`;
  `printer_fields(printer)` (`model_standing` and `printer_warnings` as the H2S has them),
  called once where the printer object is built; `start_refusal(answer)` (None today), called
  where the start's answer is read; `model_seen(printer_id, model, write_line)` (nothing
  today), called where a model report is taken, for `printer_model_not_yet_seen`;
  `table_key(model, serial)` (the serial's first three characters, as today), called by every
  fault and reading lookup that now takes the serial's prefix.
- `delivery/relay/penguin_delivery_relay/printer_values.py` (2V fills it), with
  `asks_for(group, connector)` (an empty list), `answer(...)` and `values_in_hand()` (nothing in
  hand); the service's `values_in_hand()` returns what it returns today joined with
  `printer_values.values_in_hand()`.
- In `service.py` also: the relay taking a `history` callable at construction, and the sync
  answer built by calling `printer_values.asks_for` and `model_families.printer_family`. In
  `connector_app.py`: the route `POST /api/connector/printer-values` calling
  `printer_values.answer(...)`. The relay's `abilities.py` gains `several_printers` and
  `printer_values`.

A call site 2V or 2M finds missing is reported, not added: 2R adds it once both are merged, or
the orchestrator gives it to 2J1.

**Seams in the printer connector.** `run_loop.py` is 2C's and `__main__.py` is 2C's, so 2A lands
in them what 2N needs: one call, before a start is sent, to the printer link's
`before_start(job)` (the default answers ready; 2N builds it in `printer.py`); every request
for a whole report going through one method of the printer link, `whole_report()`, so 2N's gate
sits behind it; and the option `--whole-report-seconds` of `run`, hidden from `--help` and
passed to the printer link. The connector's `abilities.py` gains `several_printers` and
`printer_values`.

**The printer connector as released.** A target `make -C delivery previous-connector
COMMIT=<commit>` copies `delivery/connector/penguin_delivery_connector/` at that commit into
`delivery/tests/previous_connector/` as test data, importable under a name of its own and left
out of coverage, as `make -C slice previous-release` does for the slice service's examples. 2A
runs it at the commit `main` is at when stage 2 starts and commits the copy, so 2J1 can run the
connector the owner runs today against the new relay (2C and 2N then change the package, and a
connector of before can no longer be made from it). The owner's connector fetched its code when
it last started; stage 1 changes only a sentence of the connector, so this copy stands for it.

**Seams in the front server.** Every new event's row in the Sentry `ROUTES` and
`contracts/examples/sentry-events.json`, so no unit's suite meets
`front/tests/test_sentry_routes.py` failing at the merge, and every new page line in the front
server's list of page lines in `reports.py`: the relay's `printer_unknown_to_relay`,
`printer_model_not_yet_seen`, `printer_record_upgraded`, `printer_values_asked`,
`printer_values_dropped`, `printer_listed_by_other_connector`, `printer_model_disagrees`,
`printer_model_unlisted`, `paired_printer_record_removed` and `printer_messages_day`, and the
page's `printer_chosen`, `catalog_lost_shown` and `printer_type_none`, as the Sentry design's
rows give them (decision 17). The page line of a printer type that cannot be used is named
`printer_type_none`, the catalog's details' name ("printer type" is the specs' term); the
Sentry design's details call it `printer_profile_none`, a difference 2D writes into those
details. (`process_fallback_shown` is from the text before the mockup rounds and is not built.)

**Seams in the wizard.** `wizard/src/main.js` is changed by 2A alone in stage 2, then by 2J2:
2A lands the wiring every wizard unit needs (the configuration area's mount behind the gear,
the section registry with the Printers section registered, the printers list started where
the printer's status is started today, each a call into a module whose owner fills it). A
wizard unit that needs another change in `main.js` writes it in its build record, and 2J2 makes
it. `pairing.js` and `connection-change.js` stay at their paths in stage 2, owned by 2W2, with
the exports 2A fixes (2W4's `sending.js` and `panel/printer-icon.js` import `pairing.js`); the
Printers section wraps them. The sentence functions of `printer-sentences.js` and
`outage-sentences.js` that come to take a printer's or a printer connector's name get their new
signatures from 2A, with every existing call site adapted to pass a name; 2W2 then owns their
words. Also in the wizard:
`wizard/src/printer-choice.js` (`supported`, the states' mapping, the plate's target rule,
`defaultNozzle`, the key of a printer type and nozzle) and `wizard/src/printer-type.js`
(`printerTypeAndNozzle`, `nozzlesOf`), each with its table test; the state's shape for the
printers list and the stored plate's `target`, `nozzle`, `slices` and `lastPrinter`
(`storage.js`); the configuration area's section interface
(`wizard/src/config/sections.js`: a section's id, its label, its screens, and the host each
screen is drawn in, which gives the form, the confirmation, the back button and the save) with a
fake host in `wizard/tests/fakes/config-host.js`. The wizard's fake front servers answering the
new routes from the examples, and as a front server of before (`GET /api/printers` `404`). The
front server's stand-in relay answering the new calls.

**Files.** `contracts/**`, `wizard/tests/fakes/**`, the files named above (among them
`service.py`, `connector_app.py`, both `abilities.py`, `run_loop.py`, the connector's
`__main__.py`, `delivery/Makefile`, `delivery/pyproject.toml` for the coverage omission,
`delivery/tests/previous_connector/`, `front/src/penguin_front/sentry.py`, `reports.py`,
`wizard/src/main.js`, `printer-sentences.js`, `outage-sentences.js` and their call sites), the
relay's and the front server's `errors.py`.

**Done-check.** Every fast suite and the five contract scripts, with both `--self-test`s.

#### 2R Relay: printers and printer connectors

**Builds.** [Several printers' details](../specs/2026-12-15-several-printers-design-details.md):
"The Printers section" on the relay's side (names, limits, additions, results, the listing of
`GET /api/printers`, a sender's name, the history entries due and written once), "When things
fail" (every code and every addition result), "Two users at once", "Adding and removing across a
restart" rules 1 to 9 and 11 on the relay's side, "What is kept where" (the two records, the
delivery job's `printer`, the relay's memory keyed by `(group, printer)`), "The moment this
ships" (the upgrade at `start()` and `take_up()`, the copy at the end of the overlap, the
paired-printer record removed, a connector without `several_printers`, `assign`), and the
calls of the relay and its caller. The log's lines name `printer`.

**Files.** `delivery/relay/penguin_delivery_relay/service.py` (the whole file; 2A's calls into
`model_families` and `printer_values` kept, moved with the code around them as it is rekeyed),
`relay.py`, `deliveries.py`, `outage.py`, `records.py`, `connector_app.py` (beyond 2A's route),
`delivery/relay/tests/` (its own files, rewriting `test_relay_one_group_per_connector.py` and
`test_relay_two_groups.py`).

**Interface.** The relay and its caller, and the connector and the relay, as 2A fixed them;
tested against a fake connector that orders events.

**Done-check.** `make -C delivery test` and the five contract scripts.

#### 2V Relay: the three values and the day's ceiling

**Builds.** "The three values fetched for a printer's screen" on the relay's side (the ask id,
the ask in the next sync answer, a held sync answered at once, the answer handed to the waiting
call, `printer_values_asked` with its outcome, `printer_values_dropped`, the wait as a setting
`RelaySettings.values_wait_s`), `printer_values.values_in_hand()` holding only the values
passing through memory (the service's `values_in_hand()` reads it through 2A's seam), the plant
test (made-up values in the answer and in an addition, an exception raised while they pass,
searched in the store, every line, the printed output and the Sentry stand-in), and "The day's
ceiling" per printer with `printer_messages_day`, with telemetry's `printer` read on the
relay's side.

**Files.** `delivery/relay/penguin_delivery_relay/printer_values.py` (2A's module, filled),
`telemetry.py`, `delivery/relay/tests/` (its own files). Never `service.py`.

**Done-check.** `make -C delivery test` and the five contract scripts.

#### 2M Relay: other Bambu Lab models

**Builds.** [The family table](../specs/2026-12-15-other-bambu-models-design-details.md#which-models-and-the-family-table)
with each cell's mark, `TWO_NOZZLE_MODELS`, `model_standing`, the model's identity
(`printer_model_disagrees`, `printer_model_unlisted`), "The relay's reading" (`_loaded`, the
card, the signing bits), the refusals at Send (`delivery.model_cannot_be_sent_to`,
`delivery.plate_for_another_model`, the two card codes) and `printer_warnings`,
`delivery.start_refused_unverified` read from the start's answer, `printer_model_not_yet_seen`
once per printer id, the readings and fault tables keyed by model in place of the serial's first
three characters, all through the functions of 2A's `model_families` seam that `service.py`
already calls. `make -C delivery fault-tables` is not changed: the X1, P1 and A1 tables are not
fetched in this build (decision 7), and a fault from those families shows the code's existing
sentence. The two guide pages
["Getting a Bambu Lab printer ready for PenguinSlicer"](../specs/2026-12-15-other-bambu-models-design-details.md#the-guide-pages)
and "First prints on a new model", written to the rules for a guide for a person, rendered with
`front/scripts/render_guide.py`, and the front server's test comparing the first page's list of
models with `MODEL_FAMILIES`.

**Files.** `model_families.py` (2A's module, filled), `printer_reading.py`, `faults.py`,
`plate_fit.py`, `delivery/relay/tests/` (its own files),
`docs/guides/bambu-lab-printer-ready.md`, `docs/guides/first-prints-on-a-new-model.md`, their
pages in `front/src/penguin_front/guide_pages/` and their entries in the front server's list of
guide pages, one front test file. Never `service.py`.

**Done-check.** `make -C delivery test`, `make -C front test`, the five contract scripts.

#### 2C Connector: several printers

**Builds.** "The printer connector's own computer" (the settings file as `[[printers]]` with
`pairing`, a home of before read and written anew, one link and one `Looking` per printer, the
search for each serial on one pass, the model in the short form from the answer or
`model_marks`, no serial characters in any sync body, `pair` without prompts and refusing while
`run` runs, `--printer-ports` moved to the addition's address), rules 3, 8, 9, 10 and 11 on the
connector's side, the answer for the three values from the settings file with no value in its
log file or on its screen, `printer_values_given`, and the screen's line for a printer unknown
to PenguinSlicer. The new serial-check and first-status intervals are settings `--help` does
not show.

**Files.** `delivery/connector/penguin_delivery_connector/config.py`, `__main__.py` (2A's
option kept), `looking.py`, `observe.py`, `last_connection.py`, `pairing.py`, `run_loop.py`
(2A's calls kept), `relay_client.py`, `telemetry.py`, `delivery/connector/tests/` (its own
files), and the section "Moving the printer connector to another computer" in
`docs/guides/printer-connector.md`.

**Interface.** The connector and the relay, as 2A fixed them; tested against a fake relay and
fake printers.

**Done-check.** `make -C delivery test` and the five contract scripts.

#### 2N Connector: one reading for every model

**Builds.** [One reading for every model](../specs/2026-12-15-other-bambu-models-design-details.md#one-reading-for-every-model-the-connector):
the merge in `printer_report.Merged.take` with the property test, `KEEP`'s three keys, the gate
`printer.WholeReportGate` in front of every whole-report request (the run loop's waits, the
connection check, the printer library's own request) with `--whole-report-seconds` hidden from
`--help`, `before_start` asking a whole fresh report for a family that reports changes, the
start as the connector's own message with its `url` per `start_address` and its answer read, the
H2S's start equal field for field to the one recorded, the upload folder from the family, the
notes for a believed model at level `info`, `SUPPORTED_MODEL` and the pairing warning removed.
The simulated printer's new keys (`card`, `fun`, `flag3`, `start_answer`, `start_address`,
`model_answer`) and the six hand-written scenarios, each marked believed in the scenarios'
README.

**Files.** `printer_report.py`, `printer.py` (the gate behind 2A's `whole_report()`, and
`before_start`), `connection_check.py`, `delivery/simulator/`,
`delivery/simulator/scenarios/README.md`, `delivery/connector/tests/` (its own files). Never
`run_loop.py` or `__main__.py`.

**Done-check.** `make -C delivery test`, `make -C delivery test-sim`, `make -C delivery
test-properties`, the five contract scripts.

#### 2F Front server: the printer routes

**Builds.** The front server's half of the contracts 2A fixed: `GET /api/printers` (`?slice=`),
the six writes and `GET /api/printer/printers/<id>/values` (`Cache-Control: no-store`), every
`400 front.bad_request` without calling the relay, the addition id's form, the send's
`printer`, `GET /api/printer` kept, `POST` and `DELETE /api/printer/pairing` answering
`404 front.no_such_request`; the log withholding the whole body of the addition, the change and
the fetch, every field named `access_code` or `serial` at any depth, `RESULT_WORDS` gaining
four words; telemetry lines written to the log files only and never printed (a planted serial
and IP address searched in the printed output); the relay given
`configuration_history.record_printers` as its `history` callable; `printer_chosen` and
`printer_case_shown`'s `printer`; `previous_key_connectors` reading the connector records; the
stand-in relay brought to the new calls.

**Files.** `front/src/penguin_front/printer.py`, `relaying.py`, `log.py` (the withholding),
`app.py` (passing the callable), `reports.py`, `front/tests/` (its own files).

**Done-check.** `make -C front test` and the five contract scripts.

#### 2W1 Page: the configuration area and saving

**Builds.** [The configuration button and the area](../specs/2026-12-15-editing-a-groups-configuration-design-details.md#the-configuration-button-and-the-area):
the gear `#config-open` in place of the reload glyph, its tooltip and accessible name; the area
as a view over the panel, focus in and out; the band, the list from 480 px and the menu below
480 px (container queries, cut names with "…", no sideways scroll, scrolling within at 20
filaments); one form at a time (`configForm`: dirty, valid, save, Revert) with one guard on
every way off; the task's and Add a filament's leaving questions; the confirmation in place of
the foot; the area closing when the current Onshape group changes; the self-reload waiting while
a form is dirty. Saving: the save identifier made once per press and sent with every try by the
one retry policy, "Saving…", the green message from the history's line, the page taking the new
configuration at once, the three conflict messages with Save again and Revert, a `422` from a
screen shown as a failure of the service. The section host that 2A's interface names, so the
Printers section (2W2) and stage 3's sections draw in it. For download's rows and Remove, and
the task Add a printer type for download (Model, Nozzle, Flow from `nozzlesOf`, one entry per
printer type, off once all nine are there). The target `make -C wizard look-configuration`
(pictures of each configuration screen at 320 and 640 px beside the mockup's
`screens/<setup>-<screen>-<width>.png`) with a list each unit extends in a file of its own.

**Files.** `wizard/src/config/` (new: the area, the form, saving), `wizard/src/index.html` (the
gear), `wizard/src/css/` (the area's style, taken from the mockup's `config.css` where cheap),
`reloading.js` (the dirty-form wait), `wizard/tests/`, `wizard/tests_browser/` (its own files),
`wizard/Makefile` (the look target). Not `wizard/src/config/printers/` (2W2's) and never
`main.js` (2A's wiring, then 2J2's).

**Done-check.** `make -C wizard test`, the five contract scripts; `make -C wizard test-browser`
and `make -C wizard look-configuration` once at the end.

#### 2W2 Page: the Printers section

**Builds.** [The Printers section](../specs/2026-12-15-several-printers-design-details.md#the-printers-section)
on the page: the rows of printer connectors and printers, one printer on two printer
connectors, a printer that is not supported with its line, a printer's line under its title,
a printer's form (name; the three values fetched as the screen opens with their four cases and
Try again, kept in the form's memory only; Change and Do not change; the nozzles with Add a
nozzle and Remove; the lines above them; one `PATCH` and one connection change under one press;
every row of the second part's table), a printer connector's screen with the guide link, Add a
printer connector (Code, Name, Pair), Add a printer (the addition id, the fields in the tab's
memory, the resend until 10 minutes after the press, every result's sentence, the first-prints
line and the other models' sentence and links), removing a printer and a printer connector with
their questions. No sentence puts a printer connector's name in quotation marks.

**Files.** `wizard/src/config/printers/` (new), the words of `wizard/src/printer-sentences.js`
and `outage-sentences.js` (names in place of "the printer", addresses dropped, through the
signatures 2A landed), `pairing.js` and `connection-change.js` (at their paths, wrapped by the
section, their exports as 2A fixed them), `wizard/tests/`, `wizard/tests_browser/` (its own
files), its own list for `look-configuration`. Never `main.js`.

**Interface.** Draws in 2A's section host; tested with the fake host and the fake front servers.
2W4's files import `pairing.js` and the sentence modules by the exports and signatures 2A
fixed; a change to them is reported, not made.

**Done-check.** `make -C wizard test`, the five contract scripts; `make -C wizard test-browser`
once at the end.

#### 2W3 Page: the Settings and Layout steps

**Builds.** "Which printer a plate starts on (the wizard)" (the rule fed with the printers list,
the configuration's printer types for download and `lastPrinter`; a target that goes, with the
two sentences; no supported printer, and only unsupported printers, with their sentences), the
Settings step's menus in the order Filament, Printer, Nozzle, Profile (the wizard's own menu of
rows), a filament that does not fit greyed with "Not for this printer" and its tooltip, "None of
this Onshape group's filaments fits …", the quiet line from the table of layers in each form, a
change the slice service's check refuses for the printer type and nozzle with Next off (through
`POST /api/profiles/check`), the summary on the Settings, Layout, Preview and Send steps, the
plate size from the catalog's entry, the centre move on a change of printer or nozzle, the
Layout step's line of figures with the sizes only, `nozzle_flow` and `process` in the plate
configuration, `printer_type_none` and `catalog_lost_shown` page lines.

**Files.** `wizard/src/panel/settings-step.js`, `layout-step.js` (the figures line),
`panel/summary.js`, `plate-configuration.js`, `layout.js` (the centre move),
`wizard/tests/`, `wizard/tests_browser/` (its own files). Never `main.js`.

**Interface.** Reads the printers list from the state's shape 2A fixed (2W4 fills it); uses 2A's
pure functions.

**Done-check.** `make -C wizard test`, the five contract scripts; `make -C wizard test-browser`
once at the end.

#### 2W4 Page: the Send step and the printer-status icon

**Builds.** The printers list polled from `GET /api/printers` (the built rhythm), read from
`GET /api/printer` as one printer against a front server of before, the last list kept until two
answers lack it but a printer dropped at once when listed under `removed` or refused
`printer_was_removed`; [the printer choice at the Send step](../specs/2026-12-15-several-printers-design-details.md#the-printer-choice-at-the-send-step)
with its states, the Printing line, the filament that does not fit, the four outcomes of a change
with Go back, Slice for and Lay out for, sliced files per printer type and nozzle (`slices`), the
nozzle's line in its three cases with Slice for … instead and Send turning on at the poll that
reports the nozzle chosen, the free-printer line, the order of lines as one table, the
plate-clear line naming the printer connector when there are several, the other models' refusals
and the signed-commands warning, the send naming `printer`, `lastPrinter`, `printer_chosen`;
[the printer-status icon](../specs/2026-12-15-several-printers-design-details.md#the-printer-status-icon)
for several printers with its rules, its badge, its screen reader's sentence and the printer
details' rows; "How to pair a printer" opening the task Add a printer connector.

**Files.** `wizard/src/printer.js`, `state.js`, `sending.js`, `printing.js`,
`printer-model.js`, `panel/send-step.js`, `panel/printer-icon.js`, `panel/print-card.js`,
`wizard/tests/`, `wizard/tests_browser/` (its own files). Never `main.js`, `pairing.js` or the
sentence modules 2W2 owns.

**Done-check.** `make -C wizard test`, the five contract scripts; `make -C wizard test-browser`
once at the end.

#### 2J1 Joins: the orderings and the printer connector as released

**Builds.** [The table of required orderings](../specs/2026-12-15-several-printers-design-details.md#adding-and-removing-across-a-restart)
in `delivery/tests/` (the real connector run loop and the relay on one fake clock, the store in
memory shared between two relays, a fake tab, a fake network that holds, drops or repeats each
request and answer), every row with its stated end conditions; two printers printing at once; a
removal reaching an offline connector at its return. Each half was built test-first against a
fake of the other (decision 18); these tests hold them together.

**The printer connector as released against the new relay**
(`delivery/tests/test_previous_connector.py`). The run loop of 2A's copy in
`delivery/tests/previous_connector/`, driven through the seams it takes today (its clock, its
client to the relay, its printer link to a fake printer), against the new relay on the fake
clock, from a home paired before the deploy, with the paired-printer record in the store, a
live delivery job not yet started and a print going at the printer. It runs through every
route that connector calls (sync, telemetry, ping, the start gate, the acknowledgement), past
`overlap_s` and the removal of the paired-printer record, and on for a fake day. It shows
exactly what that connector does, and asserts:

- nothing it does harms the printer: the fake printer receives no start, stop, file or command
  after the deploy;
- the going print's delivery job stays live and is not ended wrongly; and when the print ends
  before the connector restarts, the job ends with an ending the page shows (the review's
  case of a print going at the upgrade);
- the job not yet started ends with `delivery.connector_needs_restart`, and the printer reads
  the case `connector_needs_restart`;
- it does not loop: its requests in each fake minute stay within its own intervals and the
  one retry policy, it meets no rate limit of the relay, and no loop guard trips;
- then a start of the new code on the same home: if the token was kept, the connector gets
  `assign`, its printer is listed, and a send goes through; if not, it shows a pairing code.

Every status each route answered, and whether the token is kept in the settings file, is
recorded by the test's assertions and written into 2J1's build record as the gap's exact
behaviour, which 2D carries into printer delivery's details and the hand-off. A `401` or `403` that makes it forget its token is not
fixed by a compatibility step (the owner ruled one out): it is written down, and 2D's section
"After the update: getting your printer back" then includes pairing again.

**Done-check.** `make -C delivery test` and the five contract scripts.

#### 2J2 Joins: joined, browser and look

**Builds.** `together/tests/test_browser_printer.py` changed, not added: it pairs through the
Printers section, adds a second simulated printer from the page and sends to the second while
the first prints; it shows that the real page, front server, relay and connector agree on which
printer a send goes to across real processes, and that a serial number typed in Chromium reaches
the connector's settings file and no state bucket record or front server line, with no access
code in any file of the log folder or on the connector's screen.
`test_browser_printer_unreachable.py` makes its connection change from the Printers section.
The navigation test (`wizard/tests_browser/test_config_area_navigation.py`) over every stage 2
configuration screen at 320, 479, 480 and 640 px. The look target
`make -C wizard look-printer-choice` (the Settings step, the Send step's printer choice and
lines, the icon and its details for several printers, beside the mockup's pictures). Every
change to `wizard/src/main.js` the wizard units wrote in their build records, made here with
its test. Then `make -C together test` and `make -C wizard test-browser` on the merged branch,
in the browser slot.

**Files.** `together/tests/`, `wizard/tests_browser/test_config_area_navigation.py` (the
whole stage's screens), the look target `look-printer-choice` in `wizard/Makefile`,
`wizard/src/main.js`.

**Done-check.** Those runs pass; `make -C together test-guard`.

#### 2D Documents and the closing of the contracts

As 1D, for stage 2's documents and shapes, and the section for the owner below.

**"After the update: getting your printer back."** A new section of
`docs/guides/printer-connector.md`, near its top, rendered into its guide page again, written
as [a guide for a person](../../CLAUDE.md#deploying-and-reading-production) is written: one
action a step, where it is done (at the printer connector's computer, or on PenguinSlicer's
page), and what the reader sees when it worked. It says, from what 2J1's test of the printer
connector as released showed:

1. At the printer connector's computer, restart the printer connector as in "Restart it"; when
   it worked, its window shows that it is running.
2. If the window shows a pairing code: on PenguinSlicer's page, open the configuration area
   with the gear, then Printers, then Add a printer connector, and type the code; when it
   worked, the printer connector is listed. (Left out if 2J1 showed the token kept.)
3. If the H2S is not listed under that printer connector: Add a printer, with its serial
   number, IP address and access code from the printer's screen; when it worked, the printer is
   listed. (Left out if 2J1 showed the printer kept.)
4. When it worked: the printer-status icon shows the printer's state again, and a send goes
   through.

It also says, in a sentence, that a print going at the printer when PenguinSlicer was updated
goes on printing. The section follows the wording rules of the error report's contract and is
read by a reviewer before the stage's pull request, as the other guides are.

### Stage 3 units

| Unit | Components | Delivers | Runs |
|---|---|---|---|
| 3A Contracts and seams | contracts, wizard | The page's new lines; the fake front servers' answers for the history, the file, the preview, the filament values and the check; the list of stage 3 screens | First, alone |
| 3W1 Page: filaments and Add a filament | wizard | A filament's section, This filament's form, Remove this filament, Add a filament's search, the lost and no-longer-offered marks, the unusable configuration's lines | Parallel |
| 3W2 Page: advanced settings and Save as profile | wizard | The two tabs, the Filament tab with its values, the per-flow line, the temperatures, the changes box's filament lines, Save as profile, the refusal before submitting, `filament_overrides` sent | Parallel |
| 3W3 Page: a profile's screen | wizard | A profile's screen, its advanced settings, Add a profile, Remove this profile, Drop this setting | After 3W2 |
| 3W4 Page: History | wizard | The History section, Download, Put back, Put back from a file, PenguinSlicer's entries, the lines as sentences | Parallel |
| 3W5 Page: an open plate when the configuration changes | wizard | The waiting configuration and its line with Slice again, a removed filament or profile replaced | Parallel |
| 3J Joins: browser and look | wizard, together | The navigation test and `look-configuration` over every configuration screen; the browser and joined suites | After every stage 3 unit but 3D |
| 3D Documents and the closing of the contracts | docs, every component's guide and details, contracts | Every stage 3 document | Last |

**Run order, stage 3.** 3A alone. Then 3W2, 3W1, 3W4 and 3W5 together (four slots); 3W3 takes
the slot 3W2 frees once 3W2 is merged. Each runs its browser suite once at its end in the
browser slot, one at a time. 3J once every unit but 3D is merged; 3D last, alone.

#### 3A Contracts and seams

**Builds.** The page's line `config_file_chosen` (decision 8) in the wizard and the front
server's contract and in the Sentry `ROUTES` as a routine page line; the fake front servers
answering the history routes, the file route, the file's preview, `GET /api/filament-values` and
`POST /api/profiles/check` from the examples, with the `409` after another user's document and
failing on demand; the section ids and screen names of stage 3 in the section interface, and the
list of stage 3 screens for the navigation test and the look target; the stage 3 sections
registered in `main.js`'s section registry, each a call into its unit's module (after 3A,
`main.js` is 3J's, as it was 2J2's); `wizard/tests/stage-boundary-3.test.js`: a stored plate and
stored state written by a stage 2 page (a fixture recorded from the integration branch at the
end of stage 2) read by the stage 3 page, and every stored key the stage 3 page writes kept in
a form the stage 2 page's storage rules read (no key changes form in stage 3).

**Done-check.** `make -C wizard test`, `make -C front test`, the five contract scripts.

#### 3W1 Page: filaments and Add a filament

**Builds.** [A filament's section](../specs/2026-12-15-editing-a-groups-configuration-design.md#a-filaments-section)
(the profiles' rows, Add a profile's row that 3W3 opens, This filament with Name and From
PenguinSlicer's catalog, Remove this filament off for the only filament); the section Add a
filament ([the catalog's search](../specs/2026-12-15-wider-profile-catalog-design.md#in-the-configuration-area):
the count line, the search box, Brand, Material and Printer menus, the rows and their lines, Add
in one save, the first new filament opened, the offered route dropped when the search closes);
the lost and no-longer-offered marks of a filament and a printer type for download, the Filament
menu's "Can no longer be sliced"; the unusable configuration's two lines at the top of each
section with Details.

**Files.** `wizard/src/config/filaments/` (new), `wizard/tests/`, `wizard/tests_browser/` (its
own files), its own list for `look-configuration`.

**Done-check.** `make -C wizard test`, the five contract scripts; `make -C wizard test-browser`
once at the end.

#### 3W2 Page: advanced settings and Save as profile

**Builds.** [The profiles design's wizard section](../specs/2026-12-15-group-profiles-design-details.md#what-a-user-sees-the-wizard)
on the plate: the tabs Print settings and Filament with their counts and first lines, the
Filament tab's values from `GET /api/filament-values` asked on opening and its failure state,
" (filament)" in the changes box, the per-flow line, both nil labels, the temperature note and
the ceiling's refusal as typed, the "Also set by" list, the dialog Save as profile (new and
Replace, the lines for a per-flow setting and for layer height and line widths, a taken name,
Save again and Leave without saving), the refusal before submitting a plate whose profile holds a
setting PenguinSlicer no longer has, `filament_overrides` sent only when not empty, every value
checked against `settings-at-bounds.json`.

**Files.** `wizard/src/settings.js`, `wizard/src/panel/settings-step.js` (the changes box), a new
advanced settings module under `wizard/src/panel/`, `sentences.js`, `wizard/tests/`,
`wizard/tests_browser/` (its own files).

**Done-check.** `make -C wizard test`, the five contract scripts; `make -C wizard test-browser`
once at the end.

#### 3W3 Page: a profile's screen

**Builds.** [A profile's screen and its advanced settings](../specs/2026-12-15-group-profiles-design.md#a-profiles-screen-and-its-advanced-settings):
Name, What it is for, Layers, What it changes in both per-flow forms with the marks for a lost or
not-offered setting, Drop this setting and Keep it, the example line with and without a printer,
Remove this profile; its advanced settings in the area (the back button "‹ <profile>", the groups
of settings in the list's place, Orca's values for the printer type and nozzle, both per-flow
fields, layer height and line widths read-only, changes kept on the way back); Add a profile with
Start from. It reuses 3W2's advanced settings rows and controls, so it starts once 3W2 is merged.

**Files.** `wizard/src/config/profiles/` (new), `wizard/tests/`, `wizard/tests_browser/` (its own
files), its own list for `look-configuration`.

**Done-check.** `make -C wizard test`, the five contract scripts; `make -C wizard test-browser`
once at the end.

#### 3W4 Page: History

**Builds.** [The history](../specs/2026-12-15-editing-a-groups-configuration-design.md#the-history)
on the page: Put back from a file at the top, the entries newest first with Download on every
entry and its line, Put back on every save's entry but the newest (never on PenguinSlicer's or a
printer's), the question in place with "PenguinSlicer's own changes since then stay." when the
built-in default moved, the `409` shown again under the newer save; Put back from a file (the
browser's file chooser, the reader with its 300 kB bound, a file that is not JSON, of another
`kind` or of a `format` the page does not read refused with the sentence and nothing sent, the
preview's answer, the two questions with Put back or Replace, both refusal sentences); each line
kind as its sentence, an unknown `what` as "Changed <section>."; "No changes yet.";
`config_file_chosen`. The file chooser inside Onshape's panel is settled here (see
[What is settled while building](#what-is-settled-while-building)).

**Files.** `wizard/src/config/history/` (new), `wizard/tests/`, `wizard/tests_browser/` (its own
files), its own list for `look-configuration`.

**Done-check.** `make -C wizard test`, the five contract scripts; `make -C wizard test-browser`
once at the end.

#### 3W5 Page: an open plate when the configuration changes

**Builds.** [A plate that is open](../specs/2026-12-15-editing-a-groups-configuration-design-details.md#a-plate-that-is-open):
`state.configurationWaiting` while a slice runs or exists, `CONFIG_CHANGED_AFTER_SLICE` on the
result and the Send step with Slice again, the waiting configuration taken on moving to the
Parts, Settings or Layout step, the user's own save taken at once, a read with an equal revision
and `default_version` changing nothing, a removed filament or profile replaced by the first that
fits with the two sentences.

**Files.** `wizard/src/configuration.js`, `result.js`, `result-sentences.js`, the Send step's
line table (one row), `wizard/tests/` (its own files).

**Done-check.** `make -C wizard test` and the five contract scripts.

#### 3J Joins: browser and look

**Builds.** The navigation test and `look-configuration` over every configuration screen of the
three stages at the widths above; every change to `main.js` the stage 3 units wrote in their
build records; `make -C wizard test-browser` and `make -C together test` on the merged branch,
in the browser slot.

#### 3D Documents and the closing of the contracts

As 1D, for stage 3's documents and shapes.

**Counts.** Stage 1 has 9 units, stage 2 has 14, stage 3 has 8: 31 units.

## What passes between units

The contracts unit of each stage writes every name below into its contract before any other
unit starts. A builder may add a field, but may not rename or drop one.

| Stage | Shape | Written by | Read by |
|---|---|---|---|
| 1 | `index.json` and `layers-table.json` in the slice service | 1A fixes, 1B writes | 1C, 1J |
| 1 | `table.json` (format 2 storage, `filament_settings`) | 1A fixes, 1C writes | 1B serves |
| 1 | `POST /catalog/entries` with `process_names`, `GET /catalog/offered`, the format 2 table | 1A fixes, 1B builds | 1F (the conversion), 1P, 1W |
| 1 | `POST /profiles/check`, `GET /filament-values`, `filament_overrides` | 1A fixes, 1C builds | 1F, 1P |
| 1 | The configuration's format 2, the built-in default's file, the configuration file | 1A | 1F, 1H, 1W, 1C (its copy of the values) |
| 1 | `record_save`, `lines_between`, `record_printers` | 1A's signatures, 1H fills | 1F; 2F |
| 1 | `GET /api/configuration?shape=new`, the save, the history routes, the file route, the preview | 1A fixes, 1F and 1H build | 1W; stage 2 and 3 pages |
| 2 | The connector and the relay; the relay and its caller; `GET /api/printers` and the printer routes | 2A | 2R, 2V, 2M, 2C, 2N, 2F, 2W2, 2W4 |
| 2 | `model_families`: `model_standing`, `printer_family`, `send_refusal`, `printer_fields`, `start_refusal`, `model_seen`, `table_key` | 2A's seam and calls in `service.py`, 2M fills | 2R (keeps the calls), the page |
| 2 | `printer_values`: `asks_for`, `answer`, `values_in_hand` | 2A's seam and calls, 2V fills | 2R's sync answers, `connector_app.py`, the service's `values_in_hand()` |
| 2 | `before_start(job)`, `whole_report()`, `--whole-report-seconds` | 2A's calls and option, 2N fills | 2C's run loop and `__main__.py` |
| 2 | The printer connector as released (`delivery/tests/previous_connector/`) | 2A | 2J1 |
| 2 | `main.js`'s wiring; the exports of `pairing.js` and `connection-change.js`; the signatures of the sentence functions that take a name | 2A | 2W1 to 2W4; 2J2 changes `main.js` after them |
| 2 | The section interface and the fake host | 2A | 2W1 (the host), 2W2; stage 3's sections |
| 2 | `printer-choice.js`, `printer-type.js`, the state's printers and the stored plate's keys | 2A | 2W2, 2W3, 2W4 |
| 3 | `config_file_chosen`; the fake front servers' stage 3 answers | 3A | 3W1 to 3W5 |

### Shared files and their owners

No two units that may run at the same time edit the same file. A file two units of one stage
need is given to one unit, and the contracts unit, which runs first and alone, lands the seams
the others call; a later join unit may take a file over once the units before it are merged. A
unit that finds it needs a file it does not own stops and reports, and never edits it.

- **Stage 1:** `plate_configuration.py` (1A's form check, then 1B's `nozzle_flow`; 1C only
  reads the field), `settings_table.py` (1B; 1C calls 1A's `validate_overrides` seam), `web.py`
  (1A registers the two route modules; nobody else edits it), `slice/Makefile` (1A's
  `test-orca-locked`, then 1B's `catalog-calibration`; 1C does not edit it), the front server's
  `app.py` (1A registers `catalog_routes` and `history_routes`; nobody else edits it in stage
  1), `slice_client.py` (1F), `slices.py` (1F), `log_reading.py` (1P), `configuration_history.py`
  (1H), `front/tests/conftest.py` (1F; 1H and 1P keep fixtures in their own helper modules),
  each component's `README-details.md` (the stage's documents unit, 1D; see
  [What is settled while building](#what-is-settled-while-building)).
- **Stage 2:** `service.py` (2A's calls, then 2R alone; 2V and 2M never), `connector_app.py`
  (2A's route, then 2R), `model_families.py` (2A's stubs, then 2M), `printer_values.py` (2A's
  stubs, then 2V), `abilities.py` of both halves (2A), `errors.py` of the relay and the front
  server (2A's rows; the others only raise), `run_loop.py` and the connector's `__main__.py`
  (2A's calls and option, then 2C; 2N never), `printer.py` of the connector (2N), the front
  server's `sentry.py` (2A's rows), `reports.py` (2A's page lines, then 2F), `app.py` (2F),
  `wizard/src/main.js` (2A's wiring, then 2J2 only), `pairing.js`, `connection-change.js`,
  `printer-sentences.js` and `outage-sentences.js` (2A's exports and signatures, then 2W2),
  `storage.js` and `state.js` (2A's keys, then 2W4), `plate-configuration.js` (2W3),
  `sentences.js` (each wizard unit adds sentences in a file of its own, imported by the text
  table 2A lands), `wizard/Makefile` (2W1's `look-configuration`, then 2J2's
  `look-printer-choice`), `docs/guides/printer-connector.md` (2C's section, then 2D's).
- **Stage 3:** `main.js` (3A's registrations, then 3J), `settings.js` and `settings-step.js`
  (3W2), `configuration.js` (3W5).

## Verification

Every guarantee the specs state is held by a named test at the lowest level that shows it. The
test names are *proposed* unless they already exist; a unit may rename a file, but not drop the
guarantee. Commands: `make -C slice test`, `make -C front test`, `make -C wizard test`,
`make -C delivery test`, `make -C onshape test`, `make -C together test`, and the contract
scripts `python3 contracts/scripts/check_user_words.py`, `check_to_be_built.py`,
`check_no_old_name.py`, `make_nesting_plates.py --check` and `make_settings_bounds.py --check`
(the five contract scripts). The real Orca runs only through `make -C slice test-orca-locked`
(new, 1A) and `make -C together test-orca`, which take the lock themselves. A unit runs the
slice service's and printer delivery's suites in the bounded form the brief gives.

### Every failure a user can see

Each code is produced on purpose by a test that asserts the whole error report a caller sees.

| Failures | Test | Command | Unit |
|---|---|---|---|
| `slice.unknown_printer` and `slice.profiles_not_offered` with the flow, `slice.bad_plate_configuration` for a bad `nozzle_flow` | `slice/tests/test_print_config_flows.py` | `make -C slice test` | 1B |
| `slice.bad_filament_overrides` (not offered, form, bound, exclusive bound, `nil`, per-flow on a plain setting, a non-offered name with a value no default holds), `slice.unknown_filament`, `slice.setting_past_printer_limit` | `slice/tests/test_profile_check.py`, `test_filament_values.py` | `make -C slice test` | 1C |
| `front.configuration_invalid` for rules 7 to 12 each with its path, `front.configuration_changed`, `front.too_many_requests`, `front.slice_unreachable` at a save and at the conversion, `front.configuration_file_invalid` with `why` `rule` and `value`, `400 front.bad_request` for a save id, an entry id and a file name | `front/tests/test_configuration_rules.py`, `test_configuration_save.py`, `test_configuration_file.py` | `make -C front test` | 1F |
| `front.configuration_save_unknown` | `front/tests/test_configuration_history.py` | `make -C front test` | 1H |
| `front.group_not_allowed`'s reworded sentences | the existing test of the code, its sentences changed | `make -C front test` | 1A |
| Each of several printers' sixteen new delivery codes, `delivery.printer_unknown` and `delivery.not_paired` reworded, every addition result, every connection change row | `delivery/relay/tests/test_relay_printers.py`, `test_relay_additions.py`, `test_relay_removals.py` | `make -C delivery test` | 2R |
| `delivery.connector_offline` and `delivery.values_no_answer` for the three values | `delivery/relay/tests/test_printer_values.py` | `make -C delivery test` | 2V |
| `delivery.model_cannot_be_sent_to`, `delivery.plate_for_another_model`, `delivery.storage_card_missing`, `delivery.storage_card_problem`, `delivery.start_refused_unverified` | `delivery/relay/tests/test_model_families.py`; the last also `delivery/connector/tests/test_start_message.py` and the scenario `signed_only_refused` | `make -C delivery test`, `make -C delivery test-sim` | 2M, 2N |
| The new outage case `connector_needs_restart` and the final report `delivery.connector_needs_restart` | `delivery/relay/tests/test_relay_upgrade.py` | `make -C delivery test` | 2R |
| Every sentence the page builds for these codes and results, and every screen's prevented refusal ("Another filament is already named PETG.", "A printer has at least one nozzle.", the For download refusal, a taken profile name) | each wizard unit's `*.test.js` over its text table | `make -C wizard test` | each wizard unit |
| A `422` from a screen's save shown as a failure of the service with the front server's detail | `wizard/tests/config-save.test.js` | `make -C wizard test` | 2W1 |

### The conversion of a saved configuration

| Guarantee | Test | Command | Unit |
|---|---|---|---|
| Today's default file saved as a format 1 document converts to no differences, its G-Flex PETG the built-in default's entry with its `filament_overrides`; the hand-written example converts keeping every filament and profile; the table of converted profiles (Medium, Thick, Thin, no carried changes) | `front/tests/test_configuration_formats.py` | `make -C front test` | 1F |
| Every shape format 1 allows that the catalog does not (a `process` or `printer` the catalog lacks, a 0.2 mm `printer`, a top-level `note`, an invalid document), a split filament, derived ids stable and unique on a collision, a second read writing nothing, a lost race reading the winner's | the same file | `make -C front test` | 1F |
| No front server serves the built-in default because of a document's form: after every kind of save, Put back and repeat the bytes of `config/<group>.json` are unchanged and no other key under `config/` is written; a read without `shape=new` gets today's document byte for byte | `front/tests/test_configuration_storage.py` | `make -C front test` | 1F |
| **Each built-in default profile's sliced output is equal before and after the conversion, with the real Orca:** Structural, Mount, PLA Standard, G-Flex PETG's Standard, Draft and Pulley on the H2S 0.6 mm High Flow nozzle, G-code equal but for the lines naming the profiles | `slice/tests_orca/test_converted_default_profiles_slice_as_before.py` | `make -C slice test-orca-locked` (under the real-Orca lock) | 1B |
| G-Flex PETG through the entry equals G-Flex PETG through the own filament profile | `slice/tests_orca/test_gflex_entry_equals_own.py` | `make -C slice test-orca-locked` | 1C |

### The table of layers

| Guarantee | Test | Command | Unit |
|---|---|---|---|
| Every row names three Orca print settings the catalog holds, each listing that printer profile in `compatible_printers` and not in the offered list's `not_offered`; Thin below Medium below Thick unless the flag holds; no "Strength" or "High Quality" set; the table's `orca_version` is the catalog's; the four H2S rows equal the hand-written ones | `slice/tests/test_layers_table.py` | `make -C slice test` | 1B |
| The rule on a made-up tree: exactly three candidates with the thickest as default, more than three with other family words, two candidates, a tie at one height, a candidate the offered list names, a "Strength" default | `slice/tests/test_layers_table_rule.py` | `make -C slice test` | 1B |
| Each row's three sets slice the sample part on one nozzle of each printer type | `slice/tests_orca/test_layers_rows_slice.py` | `make -C slice test-orca-locked` | 1B |
| The quiet line in each form (each word, Thin as Medium, Thick as Medium) and the `process` written into the plate configuration | `wizard/tests/quiet-line.test.js` | `make -C wizard test` | 2W3 |

### The catalog

| Guarantee | Test | Command | Unit |
|---|---|---|---|
| Flows from the variant list, a two-nozzle model skipped and listed, a 0.2 mm profile standard only, the string fit and `no_high_flow_form`, grouped files assembling to the flattened profile, the offered list's every refusal, `removed` leaving the catalog, no catalog file over 256 kB, process values worked out at start equal today's for the 16 H2S sets, format 1 equal to the kept copy, the entries answer's lost names and limits | `slice/tests/test_catalog_build.py`, `test_offered_list.py`, `test_settings_table_formats.py`, `test_catalog_routes.py` | `make -C slice test` | 1B |
| The G-Flex own filament profile absent from every list a user adds from | `slice/tests/test_catalog_routes.py` | `make -C slice test` | 1B |
| Orca accepts each printer type and nozzle; standard values on a High Flow nozzle | the one-off slice's record (a calibration run, not a test) | `make -C slice catalog-calibration` (new, under the lock) | 1B |
| The relay's 0.2 mm rule, each side | `delivery/relay/tests/test_plate_fit.py` | `make -C delivery test` | 1B |
| The three routes passed through unchanged, gzip or plain, a slice service that does not answer | `front/tests/test_catalog_routes.py` | `make -C front test` | 1P |
| `printerTypeAndNozzle` and `nozzlesOf` row by row; `supported` by a row for every standing; the states' mapping failing on any `state` the contract names that it does not | `wizard/tests/printer-type.test.js`, `printer-choice.test.js` | `make -C wizard test` | 2A |

### The fetch of a printer's serial number, IP address and access code

| Guarantee | Test | Command | Unit |
|---|---|---|---|
| Planted values in the connector's answer and in an addition, and in the message of an exception raised while they pass, are in no store record, no line written, no printed output and no record of the Sentry stand-in; `values_in_hand()` holds them while they pass and nothing after | `delivery/relay/tests/test_printer_values.py` (`test_planted_values_never_kept`) | `make -C delivery test` | 2V |
| The ask in the next sync answer, a held sync answered at once, `no_answer` at the wait's end on a fake clock, a connector without `printer_values`, an answer for an ask this relay does not hold answered `404` with `printer_values_dropped` | the same file | `make -C delivery test` | 2V |
| The front server's log withholds the whole body of the addition, the change and the fetch; no line holds a part of `values`; a planted serial and IP address in the telemetry lines never reach the printed output | `front/tests/test_printer_routes_withholding.py` | `make -C front test` | 2F |
| The Sentry gate replaces the planted values in free text, and drops `serial`, `address` and `access_code` at any depth | `front/tests/test_sentry_gate.py` gains the planted rows of the fetch | `make -C front test` | 2F |
| The connector answers from its settings file, `missing` for a printer it does not hold, no value in its log file or on its screen | `delivery/connector/tests/test_printer_values_answer.py` | `make -C delivery test` | 2C |
| The page keeps the three values in the form's memory only: never in storage, a report or a line; dropped when the screen closes or the Onshape group changes | `wizard/tests/printer-screen-values.test.js` | `make -C wizard test` | 2W2 |
| A serial number typed in Chromium reaches the connector's settings file and no state bucket record or front server line; no access code in the log folder or on the connector's screen | `together/tests/test_browser_printer.py` | `make -C together test` | 2J2 |

### Removing printers and printer connectors across restarts and a flaky network

Every row of [the table of required orderings](../specs/2026-12-15-several-printers-design-details.md#adding-and-removing-across-a-restart),
one test each, in `delivery/tests/test_orderings_additions.py`,
`test_orderings_removals.py`, `test_orderings_connectors.py`, `test_orderings_values.py` and
`test_orderings_forms.py` (2J1, `make -C delivery test`), each ending with the table's stated
conditions: the printer in both the records and the settings file or in neither (or kept as
unknown only in rule 11's cases), no printer on the page that is in no settings file, no access
code written after the removal reached the connector, no record `removing` once its connector
was heard from or removed, one history entry for each change, the page's result true, no start
sent after the removal reached the relay that answered the gate or the connector. Each half's
own rules are tested first in its own suite: the relay's in 2R's files, the connector's in
`delivery/connector/tests/test_forgetting.py` and `test_pairing_again.py` (2C).

### Conditional writes when another user saved first

| Guarantee | Test | Command | Unit |
|---|---|---|---|
| A stale `based_on` answers `409`; a repeat with the same `save` answers `200` with its revision, writing the entry if missing; a repeat after another user's save answers `repeated`; X, Y, X by hand and X by Put back with the Put back's answer lost: four entries, four revisions; `saved` written by the server over a page's | `front/tests/test_configuration_save.py` | `make -C front test` | 1F |
| The three conflict messages from fake answers, Save again applying the one change to the newer document by id, Revert taking theirs, a document without `saved`; one save id across a press's retries, a new one for the next press | `wizard/tests/config-conflict.test.js` | `make -C wizard test` | 2W1 |
| Save as profile's dialog with Save again and Leave without saving | `wizard/tests/save-as-profile.test.js` | `make -C wizard test` | 3W2 |
| A printer's form: two users adding different nozzles both kept, each history line true; a `PATCH` repeated with the same `save` writes once; renames last write wins with two entries | `delivery/relay/tests/test_relay_printer_form.py` | `make -C delivery test` | 2R |
| R2 refuses a stale `If-Match` and keeps the earlier winner | seen in the R2 calibration run of Sat 2026-12-05; the bucket fake holds it | (no new run) | — |

### History's Download and Put back from a file, with hostile files

| Guarantee | Test | Command | Unit |
|---|---|---|---|
| The file route's answer for a save, a printer entry and PenguinSlicer's entry, holding no printer field; the 101st entry deleting the oldest head and its document; the unusable document's bytes kept on the first save; the entry's failure not failing the save; PenguinSlicer's entries only where they reached the Onshape group, never offered for Put back | `front/tests/test_configuration_history.py` | `make -C front test` | 1H |
| Hostile files at the front server: another Onshape group's file accepted with `replaced_from_file`; a field rule 11 does not name; an added id of the built-in default's form; differences of 256 kB and one byte; a value out of the table's bounds (`why` `value` with the check's sentence); a file name with a control, format or direction character (`400`); an entry id holding a path separator refused before any read; a heading claiming other filaments than its differences (the preview names only what the differences give); the file's name and contents in no log line | `front/tests/test_configuration_file.py` | `make -C front test` | 1F |
| Hostile files at the page: a file that is not JSON, of another `kind`, of a `format` the page does not read, over 300 kB: each refused with the sentence and nothing sent; the two questions from the preview's answer and the file's `group_name`, `by` and `at`; both refusal sentences | `wizard/tests/history-file.test.js` | `make -C wizard test` | 3W4 |
| Put back absent on the newest save's entry and on PenguinSlicer's and printers' entries; Download on every entry with its line; the question with "PenguinSlicer's own changes since then stay." | `wizard/tests/history.test.js` | `make -C wizard test` | 3W4 |
| Typed filament values cannot reach Orca as text: every offered setting refuses a G-code line, Orca's braces, `;`, a line break, U+0085, U+2028, `../../etc`, a NUL and a 41-digit figure; the file's own name never changes | `slice/tests/test_filament_hostile.py` | `make -C slice test` | 1C |

### The navigation's six rules on every configuration screen

`wizard/tests_browser/test_config_area_navigation.py` (2W1 builds it over its own screens and
the fake sections; each later unit adds its screens in its own list; 2J2 and 3J run it over every
screen) checks on every configuration screen at 320, 479, 480 and 640 px: one band under the line
"PenguinSlicer" with Close always visible; the sections as a list from 480 px and as the band's
menu below; the back button naming where it goes on every item and task, and nothing deeper but a
profile's advanced settings; a title followed by its line; one form with one foot (Save grey
until dirty, "Changes not saved", Remove at the right); a confirmation in place of the foot;
no sideways scroll; focus in and out by keyboard. Command: `make -C wizard test-browser`.
`make -C wizard look-configuration` and `make -C wizard look-printer-choice` draw every screen at
320 and 640 px beside the mockup's pictures for a person to compare; neither passes or fails a
build.

### The wording rules on every new sentence

| Rule | Test | Command | Unit |
|---|---|---|---|
| The service's words name "PenguinSlicer developers"; "the PenguinSlicer team" is a retired phrase | `check_user_words.py` and its `--self-test` | `python3 contracts/scripts/check_user_words.py --self-test` | 1A |
| "Onshape group", never "group" alone, in every message and remedy and in the sentence modules | `check_user_words.py` (the new rule, with its allow list) | the same | 1A |
| No name inside quotation marks in a message or remedy; no printer connector's name in quotation marks in the page's text table | `check_user_words.py`; `wizard/tests/sentences-rules.test.js` | the same; `make -C wizard test` | 1A, 2A |
| No new sentence calls the user's work a plate (the plate-clear line names the printer's own plate and is allowed by name); no new sentence places the printer connector's computer by distance; no contraction | `wizard/tests/sentences-rules.test.js` over every sentence added in this build, by its key; `check_user_words.py` for the error reports | `make -C wizard test`, the script | 2A sets the test, each wizard unit adds its keys |
| No "student", "mentor" or "team" in any new sentence, the connector's lines included | the existing words tests of each component | each fast suite | each unit |
| The two new guides and every changed guide follow the rules for a guide for a person | a reviewer reads them before the stage's pull request (no check reads a guide's prose) | — | 2M, 2D |

### Stage boundaries

Each pairing below is held at each stage boundary by the named tests.

| Stage | An older page against a newer front server | An older printer connector against a newer relay | A front server restarted | Two front servers and two relays during a deploy |
|---|---|---|---|---|
| 1 | `GET /api/configuration` without `shape=new` byte for byte; the table's format 1 equal to the kept copy; a plate configuration of before (no `nozzle_flow`, G-Flex's own filament profile) slices; a submit without the configuration's ids accepted (`front/tests/test_configuration_storage.py`, `slice/tests/test_previous_release.py` with 1A's snapshot) | Untouched | The conversion written `if_absent`; a read after a restart reads the written differences | The previous front server reads only `config/<group>.json`; a page ignores an answer older than one it heard (`wizard/tests/config-read.test.js`) |
| 2 | `GET /api/printer` gives the first supported printer; a send without `printer` goes to the only printer or is `delivery.printer_not_named`; the pairing routes `404` (`front/tests/test_printer_routes_before.py`); a newer page against a front server of before reads `GET /api/printer` as one printer and the Printers section says it is being updated (`wizard/tests/printers-before.test.js`) | The case `connector_needs_restart`, jobs not started ended with their report (`delivery/relay/tests/test_relay_upgrade.py`); the printer connector as released run against the new relay through every route it calls, past the overlap, with a print going: no harm to the printer, the going print's job kept and ended rightly, no loop, and then the new code's start (`delivery/tests/test_previous_connector.py`, 2J1) | Records read from the store; the fetch says "did not answer"; additions resent by the tab (2J1's rows) | Every row of the orderings table that names two relays (2J1) |
| 3 | A stage 2 page reads `shape=new` and saves For download as before; it shows no History. Stage 3 changes no front server route (every one shipped in stage 1), so the routes are held by stage 1's `front/tests/test_configuration_save.py`; the page's stored state across the boundary by `wizard/tests/stage-boundary-3.test.js` (3A) | Untouched | History entries written after the conditional write; a repeat recognised (`test_configuration_history.py`) | Both front servers write `config-2/` conditionally: the same code in both, held by `front/tests/test_configuration_save.py`'s rows of a lost race and a stale `based_on` |

The deploy command deploys the slice service before the front server and stops at a failure
(`deploy/penguin_deploy/deploy.py`, `ordered_services`), so a front server of stage 1 never
stands in front of a slice service of before.

### The fakes that stand for outside systems

| Fake | Stands for | Seen | Believed | Recorded in real use, so a believed behaviour can be corrected |
|---|---|---|---|---|
| The simulated printer (`delivery/simulator/`) | Every Bambu Lab printer | The H2S's certificate with its serial, its status, its nozzle report, its model answer once (Sun 2026-12-13) | Every key the other models' scenarios add (`card`, `fun`, `flag3`, `start_answer`, `start_address`, `model_answer`), the six hand-written scenarios, a model's report as changes, the least gap of 300 s | Every printer's messages whole in the log bucket; the connector's notes for a believed model (its model answer, the start as sent and its answer, the file's listing entry); `printer_model_not_yet_seen` as one Sentry error a model, which mails the owner |
| The fake Onshape's page (`onshape/fake/`) | Onshape's right panel | Download of a file from the panel (the sliced file's) | A file chooser opening inside the panel: the fake's frame has no `sandbox` attribute, so no suite shows it | The page's line `config_file_chosen` (decision 8): the first use of Put back from a file in real Onshape shows whether the chooser opened and a file was read |
| The fake front servers of the wizard | The front server | — | — (made from the contract examples) | — |
| The front server's fake slice service and stand-in relay | The slice service and the relay | — | — (made from the contract examples) | — |
| The bucket interface's fake of R2 | Cloudflare R2 | Conditional writes, listing and deleting (Sat 2026-12-05) | A listing of about 200 files in one answer | The history route's lines in the log |
| Orca | Orca 2.4.2 | Real in the real-Orca suite | — | The slice job's line with `nozzle_flow`, `layers`, `process`, the filament's and profile's names |

### Tests that wait on nothing and reach nothing

No test reaches a real printer, real Onshape or any outside service, sleeps, or waits out a
production timer. The new intervals are settings with their defaults unchanged and a fast test
of each: the relay's `values_wait_s` (15 s), the `ended` record's life (24 hours), an addition's
result listed (10 minutes), the connector's serial check (15 s) and first status (20 s) and
`--whole-report-seconds` (300 s), the page's coalescing of reads (1 s). The joined suite sets
each it waits through to a small fraction of a second, raising every count a minute it then
drives past, as the relay's rate limits are today.

## What is settled while building

The rule for settling a choice without the owner: decide as the spec's requirement implies,
never against a requirement or an owner's decision; write the result and its reason into the
unit's build record, from which the stage's documents unit (1D, 2D, 3D) writes it into the
component's `README-details.md` (marked built), since units of one stage running at the same
time share those files; when the decision changes a shape between components, stop and report
instead.

| What | Unit | How it is settled |
|---|---|---|
| The table of layers beyond the H2S | 1B | The build applies the profiles design's rule to every printer profile; the tests above hold each row; the rows whose default is not a candidate (the A1's 0.6 mm nozzle first) and every "as Medium" flag are listed in the record. The rule itself is not changed |
| Which settings follow the nozzle (`follows_nozzle`) | 1C | `layer_height` and every `*line_width` at least; a further setting enters only where Orca's source shows its value derived from or bounded by the nozzle's diameter or the layer height, each with that reason |
| Which limits the slice service's check holds per printer profile (`printer_limits`) | 1C | Start from the `machine_max_*` keys of Orca's printer profiles; a limit enters only where a real-Orca slice under the lock shows Orca refuses or misprints past it, as the spec says; each held limit with its test; no bed temperature limit (none has a source) |
| The file chooser inside Onshape's panel | 3W4 | Built with the browser's file input; cannot be tried here (decision 8); stays believed, recorded by `config_file_chosen`; the wizard's guide says a user who meets a chooser that does not open puts the file back from PenguinSlicer in a browser tab |
| The offered list's first entries, and standard values on a High Flow nozzle | 1B | From the one-off slice's record, by the spec's rule |
| The slice service's start time and memory with the whole catalog | 1B, 1J | Measured on this machine against 1B's gate: the high-water mark under 3,000 MB, a start over 150 s reported before anything ships; 1J measures again on the merged branch |
| Ids, paths and names marked *proposed* (`config-2/`, `config-history/`, `?shape=new`, the preview route, `dgflex`, `layers-table.json`, module names) | 1A for every shape between components, each unit for its own | As the details propose, unless a reason is written in the record |
| The figures marked *proposed*: 20 printer connectors, 5 additions held, 24 hours for an ended record, 10 minutes for a result, 1 to 8 nozzles, the ask id's form and 15 s wait, 512 kB and 50 problems for the check | 2R, 2V, 1C | As the details propose |

## Documents that ship with the code

| Document | Unit |
|---|---|
| `slice/README.md` and `README-details.md` (the catalog, the offered list, the table of layers, the table's format 2, filament settings and checks, the routes, the one-off slice, the start's figures, "To be built" items moved into the body) | 1D |
| `front/README.md` and `README-details.md` (the configuration's new form, the history, the routes, the copy command, "By phase" and the opening paragraph's list) | 1D for stage 1; 2D for the printer routes; 3D for anything stage 3 changes |
| `wizard/README.md` and `README-details.md` (the configuration read, then the area, the Printers section, the Settings and Send steps, the icon, then filaments, profiles, History, the open plate; "By phase" and the opening list) | 1D, 2D, 3D |
| `delivery/README.md` and `README-details.md` (several printers, one reading for every model, the family table, "Which printers are supported", "The printer's required mode", "To be built" moved) | 2D |
| `onshape/README.md` (the file chooser believed, the line that records it) | 3D |
| `together/README.md` (the changed tests) | 1D, 2D |
| `docs/architecture.md` ("The configuration"; "Printers" and "Security"; the never-signing rule) | 1D, 2D |
| `CLAUDE.md`: the component table's entries for each component as built; the gotchas learned in each stage; the "Every printer object field" gotcha for the new fields | 1D, 2D, 3D |
| [The plan](penguin-slicer-plan.md)'s terms ("group", "one printer") and "Known future work": stage 1 adds "Retiring the shapes kept for pages of before" (the configuration's format 1 read, the table's format 1, the G-Flex own filament profile in the release after), and updates "Profiles for the real printer" and "Taking Orca 2.5.x"; stage 2 closes the three entries on several printers and "Other Bambu Lab models", adds `GET /api/printer` to the retirement entry, and updates "Nozzle options, and a test with each of the owner's nozzles"; stage 3 closes "Edit screens for the configuration", keeps the second half of "Profiles made and edited from advanced settings…", and updates "Cooling for stronger PETG layers". The entry ["Fault sentences for the X1, P1 and A1 families"](penguin-slicer-plan.md#fault-sentences-for-the-x1-p1-and-a1) was written with this plan (decision 7) | 1D, 2D, 3D |
| The documents that disagree with what happened (the front door's list: the panel "not yet used in real Onshape", the printer connector "never ran on Windows", the slice service's hosted figures) | 1D (decision 10) |
| The mockup's corrections: every sentence and screen the two fixes reports list, in `docs/mockups/before-other-groups/js/`, and the pictures of those screens in `screens/` drawn again | 1D (decision 11) |
| `docs/guides/printer-connector.md` with its new sections "Moving the printer connector to another computer" and "After the update: getting your printer back" (see [2D](#2d-documents-and-the-closing-of-the-contracts)), and its guide page rendered again | 2C writes the first section; 2D writes the second from 2J1's result, renders and reviews |
| `docs/guides/how-to-pair-a-printer.md` (pairing from the Printers section, the link to the new guide in place of explaining the modes) and its page | 2D |
| `docs/guides/bambu-lab-printer-ready.md` and `docs/guides/first-prints-on-a-new-model.md` (new) and their pages | 2M |
| `docs/guides/session-at-the-h2s.md` (the new cases: a 0.4 mm standard slice and send, a nozzle swap waited for, the start as the connector's own message, the merge, a second printer) | 2D |
| `delivery/simulator/scenarios/README.md` (the new keys and scenarios, each believed) | 2N |
| The per-model record of messages beside [what the H2S sends](../orchestration/printer/h2s-messages.md) (a template only) | 2D |

## What cannot be proven here

These stay marked unproven (believed) after the build, each with the record that will show it.

| Not proven | Why not here | What shows it in real use |
|---|---|---|
| A real X1, P1, P2S or A1: every cell of their family rows, the start's `url`, the card's state, the signing bits, the least gap between whole reports | No such printer is reachable | The first printer of such a model: its messages whole in the log bucket, the connector's notes, the Sentry error "model not yet seen" that mails the owner; a calibration run then corrects rows and marks the model seen |
| The H2S with the new nozzle flows: a 0.4 mm standard slice sent and printed, the nozzle swap seen by the poll, the start as the connector's own message, the merge of reports | No real printer is reached by an agent | The session at the H2S's new cases; the `send` line and the sends report; the printer's messages |
| Real Onshape's panel: the file chooser of Put back from a file, Download of a configuration | No agent reaches real Onshape (the yearly allowance), and the owner is away | `config_file_chosen` and `config_history_downloaded` (each Download's press, added by the review's fixes) in the panel's story (`make -C front log ARGS="--report panel"`); whether a downloaded file reached the computer only the user sees |
| The slice service's memory and start time at Railway with the whole catalog | Railway is reached only at the deploy | The deploy check's health and the slice service's load lines after the stage 1 deploy |
| Orca's behaviour past a printer's limit, and on every printer type and nozzle but those the real-Orca suite slices | The one-off slice shows Orca accepts each pair, not that prints are good | Test prints; the Preview step's failures with Orca's sentence in the log |
| Bambu Lab's fault sentences for the X1, P1 and A1 | Not built (decision 7) | Nothing until [the backlog entry](penguin-slicer-plan.md#fault-sentences-for-the-x1-p1-and-a1) is built; meanwhile such a fault shows the printer's code with the existing sentence |
| A second Onshape group's use | Nobody outside the owner's account has used the app | The log's users and groups |

## Shipping

Each stage ends the same way, by the orchestrator:

1. Every unit of the stage merged into the integration branch, each unit's worktree, merged
   branch and caches removed as it merges.
2. On the merged integration branch: every fast suite, the five contract scripts,
   `make -C slice test-orca-locked`, `make -C together test-orca`, `make -C together test`,
   `make -C wizard test-browser`, each passing.
3. The check before integration that [CLAUDE.md's quality bar](../../CLAUDE.md#the-quality-bar)
   asks for, once for the stage as a whole, by an agent who wrote none of it: the suites rerun in
   random order, the riskiest changed checks broken on purpose (the conversion's equality, the
   plant tests, the orderings' end conditions, the hostile files), hostile inputs tried where the
   stage reads from outside.
4. A pull request of the integration branch to `main`, opened and merged by the orchestrator
   (the PenguinSlicer exception in the workspace's rules).
5. Stage 2 only, just before the deploy: the hosted log
   (`make -C front log ARGS="--since 2h"`, and for the last minutes the front server's own log
   at Railway) shows the H2S idle: no delivery job in progress (no delivery job's progress line
   or live job of the shop's printer connector) and the printer's last reported state not
   printing. If a print is going, the deploy waits and the check is made again later; it is
   made again just before each try.
6. `make -C deploy deploy COMMIT=<main's commit>`, which deploys the slice service first and
   ends with the deploy check, the walk and the month's Sentry use; then the log and
   `make -C deploy sentry-recent MIN=60` read for the stage's new lines.
7. [For the owner when he is back](#for-the-owner-when-he-is-back) brought up to date. Stage 2
   only: the hand-off leads with what the owner must do for his printer, linking the section
   "After the update: getting your printer back" of
   [the guide for the printer connector](../guides/printer-connector.md) (decision 12).

### Rollback and recovery

- **Stage 1: a redeploy of the previous commit loses nothing.** The conversion writes only
  `config-2/<group>.json`, conditionally; `config/<group>.json` is never written by this or any
  later release, so the configuration from before conversion is kept, and stage 1's page
  cannot save. Held by `front/tests/test_configuration_storage.py` (after every kind of save,
  Put back and repeat, the bytes of `config/<group>.json` are unchanged and no other key under
  `config/` is written).
- **A wrong conversion is recovered** by shipping the corrected conversion and then deleting
  `config-2/<group>.json` of the Onshape groups it touched in the bucket `penguinslicer-state`
  (within the limits at Cloudflare), so the next read converts again from the kept
  `config/<group>.json`. Before the first save of that Onshape group this loses nothing; from
  stage 2 on, it loses the saves made since the conversion. Before stage 1's hand-off the
  orchestrator lists `config/` in `penguinslicer-state` and says whether the owner's Onshape
  group had a saved `config/<group>.json` at all: if it had none, production reads the built-in
  default and never ran the conversion, so decision 1's proof by production covers only the
  built-in default.
- **Stage 2 and later are fixed forward.** After stage 2's overlap (`overlap_s`) the
  paired-printer record is removed, so a redeploy of a commit from before stage 2 would unpair
  the H2S, and a redeploy of a commit from before stage 1 would show the configuration without
  the saves made since; a fault after stage 2 is fixed by a new commit, never by redeploying an
  older one. Within the overlap, a deploy that fails is taken up by the previous front server's
  relay, the overlap's own mechanism.
- **Stage 3's deploy overlap, known and harmless** (seen in stage 3's review, N5): while a front
  server of stage 2 still answers beside the new one, the stage 3 page's Put back from a file of
  PenguinSlicer's own entry (its `at` a day alone) is refused `400` and shown in the service's
  words, and the page lines `config_file_chosen` and `config_history_downloaded` are refused
  `400`, which the page drops for that load as designed. All end with the overlap; nothing is
  changed for it.
- **A rollback from stage 3 to stage 2's page drops a plate's filament change silently** (stage
  3's review, N6): the stage 2 page reads a stored set of parts whose settings hold a filament
  change (`changes: {nozzle_temperature: "244"}`) as having none and slices with the profile's
  value, saying nothing. A reason more to fix stage 3 forward, never to redeploy stage 2.

## Decisions made while planning

1. **Three stages, the foundation first.** Every screen of the five designs rests on the
   configuration's new form, on the Layers and on the wider catalog, so stage 1 ships them under
   the screens. The conversion is the riskiest data change; shipping it with no editing screen
   means every slice in production proves the equality before any screen builds on it, for
   every Onshape group that has a saved configuration (see
   [Rollback and recovery](#rollback-and-recovery) for the check of whether the owner's has one).
2. **Every configuration route of the front server ships in stage 1** (the save, the history,
   the file route, the preview, the filament values, the check, the copy command), unreachable
   from the page. A stage 2 or stage 3 page therefore never meets a front server without the
   routes it calls.
3. **Stage 1's page keeps slicing for the H2S with the 0.6 mm High Flow nozzle.** The rule for
   a plate's target needs the printers list, which arrives in stage 2; feeding it the one paired
   printer in stage 1 would change which nozzle is sliced for before the Send step can wait for
   a swap.
4. **The configuration area ships in stage 2 with Printers only.** For download needs a save,
   so the save's machinery, its identifier and the three conflict messages ship with it (the
   editing design's one rule for every save). The list shows only built sections; a filament's
   section, Add a filament and History arrive in stage 3. History's entries are written from
   stage 2 on, so none is missing when the section appears.
5. **Seams for the page.** The pure functions three wizard units share (`supported`, the
   states, the target rule, `defaultNozzle`, `printerTypeAndNozzle`, `nozzlesOf`) and the
   configuration area's section interface with a fake host are landed by 2A, so the frame and
   the sections are built at the same time.
6. **The conversion asks the slice service.** The front server holds neither the table of layers
   nor Orca's values, and the conversion needs both (the word whose row names the profile's Orca
   print settings, else the nearest by layer height, and every value in which the two sets
   differ). `POST /catalog/entries` gains an optional `process_names` field naming Orca print
   settings whose values and layer heights the answer adds (a set the catalog lacks listed under
   `lost`, which gives Medium and no carried change, as the details say). It is named apart from
   the answer's `processes`, which means the sets the rows name. It is the front server's only:
   the front server's pass-through of the page's request removes it. A name past the route's
   bounds is never sent and reads as lost. The conversion writes nothing while the slice service
   cannot be reached; the read answers `503 front.slice_unreachable` and the page retries.
7. **The owner's decision on the X1, P1 and A1 fault tables is not carried out in this build,
   and no part of it is built.** The owner decided to take those tables from Bambu Lab's server
   by a command at a release. The server's address and the form of its answer are in Orca's
   `HMS.cpp`, which is not among the three files of Orca's source on this machine, and no unit
   may reach GitHub to read it; so a fetch built now would ship an address and a form nobody has
   read. Whether Bambu Lab's terms allow the tables in a public repository is also unread. The
   decision stands, recorded with what it needs in
   [the backlog entry](penguin-slicer-plan.md#fault-sentences-for-the-x1-p1-and-a1); meanwhile a
   fault from those families shows the printer's code with the existing sentence. This is the
   first point of [For the owner when he is back](#for-the-owner-when-he-is-back).
8. **The file chooser inside Onshape's panel stays believed, with a line that records it.** No
   agent reaches real Onshape and the owner is away, so it cannot be tried during the build as
   the spec planned. The page writes `config_file_chosen` (whether the chooser opened, and the
   file's size and whether it parsed, never its name or contents) so the first real use answers
   the question.
9. **"To be built" during a stage.** The units' tests read the examples under
   `contracts/examples/to-be-built/` while the stage is built; the stage's documents unit moves
   every built shape into its contract's body and repoints the tests in one commit. Nothing built
   is left under "To be built" when a stage reaches `main`, and `main` never holds half a shape.
10. **The documents that disagree with what happened** are corrected in stage 1, which is "the
    first spec's pull request" the front door names.
11. **The mockup is corrected,** with the pictures of the changed screens drawn again, in stage
    1, so the look targets of stages 2 and 3 compare with a reference that follows the specs. The
    print wizard mockup is not touched.
12. **Stage 2 is deployed when it is ready, with the owner away, at a moment the H2S is idle.**
    The shop's printer connector then reads "needs a restart" until the owner restarts it (and,
    if 2J1 shows its token forgotten, pairs it again and adds the H2S), with no compatibility
    step, which the owner ruled out. The deploy waits while the log shows a delivery job in
    progress (Shipping, step 5), so no print of the page's is going across the gap.
13. **The service's words and the "Onshape group" rewordings ship in 1A as built code,** across
    every component in one commit, since a change to a contract changes its examples and every
    component's tests together.
14. **What the words check checks.** It gains "the PenguinSlicer team" as retired, "group" not
    preceded by "Onshape ", and names in quotation marks. Refusing "plate" in every sentence stays
    the backlog entry ["Plate" refused for the user's work](penguin-slicer-plan.md#plate-in-the-users-words),
    because the plate-clear line rightly names the printer's plate; the new sentences are held to
    it by the page's own test over their keys.
15. **Every built-in default profile against the real catalog** is a join test (1J), since it
    needs 1B's catalog and 1C's check.
16. **No joined test of old and new pages together is added.** Each stage boundary is held by
    the named fast tests above; the tests that run the previous release's page against the new
    front server stay outside the specs, as the front door lists them. The one printer connector
    the owner runs is different: 2J1 runs the connector as released against the new relay
    (in printer delivery's suite, on a fake clock, not as a joined test).
17. **The Sentry rows of the new events** are added by each stage's contracts unit, as the
    Sentry design's details give them and as the Sentry plan said each later build would.
18. **The orderings are a join unit.** Each half is built test-first against a fake of the
    other; the table, which runs both halves on one clock, is written once both are merged.
19. **The one-off slice is run in the build**, by 1B under the lock, because the offered list's
    first entries come from its record.
20. **The real Orca in unit worktrees comes by a link** to the main checkout's `slice/tools`
    (Orca 2.4.2 and its source, `VERSION` checked), never by `install-orca`, which reaches
    GitHub, and never in two units at once.
21. **Retirements wait.** The shapes kept for pages of before are retired only after the log
    shows 7 days without a request, so none is retired in this build; 1P builds the report that
    counts them.
22. **One second wave in stage 3:** 3W3 starts after 3W2, since a profile's advanced settings
    reuse the plate's advanced settings rows and controls; a seam for them would cost more than
    the wait.
23. **At most four units at once, one browser run at once,** for the container's 8 CPUs and
    12 GB.
24. **The slice service's copy of the built-in default's values** is held equal to the contract
    example of the built-in default, not to the front server's file, so no component reads
    another's files; the front server's own test holds its file equal to the same example.
25. **A shared file has one owner at a time.** The contracts unit lands every call site a
    parallel unit fills (the relay's `service.py`, the connector's run loop and options, the
    page's `main.js` and sentence signatures), and the join unit takes `main.js` over after the
    wizard units, rather than relying on careful merges.
26. **The real-Orca lock's target is 1A's,** so it exists before any unit may run the real
    Orca, and no unit runs the real Orca by another command.

## Risks, riskiest first

1. **The conversion (stage 1).** Written at the first read. Held by the real-Orca equality of
   every built-in default profile and the front server's conversion tests; the owner's Onshape
   group holds only the built-in default's profiles, each of which converts exactly. If it is
   wrong anyway, the configuration from before is kept and the recovery in
   [Rollback and recovery](#rollback-and-recovery) loses nothing before the Onshape group's
   first save.
2. **The printer connector release (stage 2).** No old and new together, the relay's core
   rekeyed, access codes in one file only. From the deploy until the owner restarts the shop's
   printer connector (and pairs it again and adds the H2S, if 2J1 shows that is needed), he
   cannot send to the H2S, see its state, nozzle, filament sources or a going print's progress,
   or stop a print from the page, and the printer's messages are not kept. Held by the orderings
   table, the plant tests and 2J1's run of the connector as released (no harm to the printer,
   no going print's record lost, no loop); the deploy waits for an idle H2S.
3. **The slice service with the whole catalog at Railway (stage 1).** Memory gated in the build
   (under 3,000 MB of the 6,000 MB ceiling), start time measured against the 300 s health check,
   both read again after the deploy; Railway keeps the previous release when a new one fails its
   health check.
4. **Typed filament values reaching Orca (stage 1, reachable in stage 3).** Held by the
   classification's build rule and the hostile-input tests.
5. **Every fact about other models is believed (stage 2).** A wrong row costs a refused start
   said at once; the first printer of a model is its calibration run.
6. **The breadth of stage 3's screens.** Held by the navigation test, the look target and the
   fast suites; the server behind them shipped in stage 1.
