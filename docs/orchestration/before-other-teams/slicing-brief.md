# What the slicing side, the wizard and the profiles leave open before other groups use PenguinSlicer

Root of all paths: `/repos/popcornpenguins/penguin-slicer/.worktrees/before-other-teams-specs/`. Each bullet is: claim — locator (file and heading) — quote — stated or inferred. Reading ran to the 40-call budget; "Not read" lists what was skipped.

## Short answer

- Profiles today: the "profile catalog" holds only the Bambu Lab H2S: 4 printer profiles (0.2, 0.4, 0.6, 0.8 mm nozzle), 137 filament profiles (136 Orca's, 1 own: G-Flex PETG) and 16 process profiles. Other Bambu models are not in it.
- Every plate is sliced for the H2S with the 0.6 mm High Flow nozzle. The wizard cannot pick a printer or nozzle. The configuration names one printer and each profile must name the same one.
- The "configuration" is one JSON document per group in the state bucket. No screen edits it. Either a group gets the "built-in default" (PETG with 4 profiles, PLA with 1, G-Flex PETG with 1), or the owner puts a hand-written file into the bucket through Cloudflare's console.
- "Advanced settings" can change all 334 process settings of the "table of settings", for one plate only. Changes live in the tab's browser storage and are cleared when the filament or profile changes. They cannot be saved as a profile; that is a backlog entry (section 1, Slice service).
- Plan (a), the fuller catalog: the documents say Orca 2.5.x packs the Bambu profiles in `BBL.opc`, which the catalog script cannot read, so the pin stays at 2.4.2. The catalog generator takes only H2S profiles and drops 27 filaments with no High Flow variant. No document designs an administrator's page or an enable/disable list.
- Plan (b), save advanced settings as a profile: recorded as a backlog entry "needs design". It names what a saved profile holds, who is an administrator, and what users without advanced settings see. A profile cannot replace filament settings today (cooling is the example).
- The G-Flex PETG work is the pattern for own filament profiles: a hand-written parent-plus-differences file, built into the catalog, with build rules that refuse silent mistakes. It has never been printed.
- Slice capacity: one Orca at a time, four waiting, the fifth told "busy". Hosted memory ceiling 6,000 MB; heaviest plate measured on the host was 2,562 MB. Plates near the ceiling and a deploy during a slice are unseen at Railway.
- Slice jobs live in one slice service process's memory; more than one process or container is "new design, not a setting".
- Browsers: Chrome (current stable, desktop) only. Safari gets a plain page saying it needs Chrome.
- Sliced files and parts are kept two hours; a stored plate 12 hours.
- Feedback recorded as not done: High Flow speeds (waits for real profiles and Orca 2.5), several Mac and graphics-card measurements, the quick-change menu choice, and the backlog asks of Sun 2026-12-06.
- Conflicts: whether Edge is tested (wizard guide and review guide disagree); whether hosted figures set in phase 3 replaced the starting ones (the guides still say "to be measured").

## 1. Deferred, not built, broken, unproven, waiting, left for the owner, known limitation

### Wizard

- Tests that run the previous release's page against the new front server wait for a second release — `docs/phase-2-review-guide.md`, "What was not built, or not measured" — "they need a second release, and none has been made." — stated
- The paired printer's name on the Layout step's figures line is not built; the line still names the printer profile — `docs/plans/penguin-slicer-plan.md`, "Where things stand" (The wizard) — "not built is the paired printer's name on the Layout step's line of figures" — stated
- Which value a quick-change menu shows when the profile's value is off its list: built as option 1 (one more entry at the top), owner has not confirmed — `wizard/README.md`, "A quick change whose value is not on its menu" — "The Settings step, built in phase 2, does what is recommended below, the first option, until the owner answers." — stated
- No warning that a part will need supports; the user learns it from an empty-layers failure on the Preview step — `wizard/README.md`, "Saying that a part will need supports" — "Recommended: leave it until real parts show how often the failure happens." — stated
- What a user's fifth tab shows when the fifth progress stream is refused is not designed — `wizard/README.md`, "Open items of the other guides that would change the panel" — "what the fifth tab shows is not designed" — stated
- No notification for a dropped stored setting change or for a page whose opening fails (no sentence exists); no report of 3D-view frame rates when a tab closes — `docs/phase-2-review-guide.md`, "What was not built, or not measured" — "no document gives a sentence for either" — stated
- Layout step: the hold at the start of a drag is about 0.28 s against a 0.25 s target — `docs/phase-2-feedback-review-guide.md`, "What falls short or was not done" — "stays about 0.28 seconds against the target of a quarter of a second" — stated
- Layer preview: main thread held 251 ms loading and 340 ms turning on the heaviest plate; worst frame rate 8.6 fps; page memory 992 to 1,016 MiB against a 1,024 MiB target, accepted as built — `docs/phase-2-review-guide.md`, "2. What falls short of a target" (The wizard) — "over 250 ms in two runs of five" — stated
- The 30 fps targets with a graphics card (Layout and layer preview), Chrome on the Mac, several tabs' full plates in storage, and advanced settings' drawing time for 334 settings were never measured — `docs/phase-2-review-guide.md`, "What was not built, or not measured" (Not measured) — "Chrome on the Mac at all" — stated
- First layer within 5 s of opening the Preview step: only 0.8 to 1.7 s from the fetch is measured — `docs/phase-2-review-guide.md`, "2. What falls short of a target" (The wizard) — "not measured from the step's opening" — stated
- Sending the largest part needs about 1 Mbit/s of upload speed; below that, each attempt is cut at 60 s and retried without end — `docs/phase-2-review-guide.md`, "2. What falls short of a target" (The wizard) — "needs about 1 Mbit/s of upload speed" — stated
- The slicing card keeps its last figure for up to 30 s after the slice service is back — same heading — "keeps its last figure, with no line, for up to 30 s" — stated
- Faces offered to lay a part on: three faces of the elevator blocks are no longer offered; some made shapes (a star prism) still get refused poses; no rule or test for round sides under 18 facets; the oracle test runs only with default profiles and supports off — `docs/phase-2-review-guide.md`, "The faces offered to lay a part on" — "A user cannot lay those blocks on those faces." — stated
- The line "2 parts, 5 instances on one plate." keeps the word "plate" (owner's items 1 and 2 named only the button and limit sentences) — `docs/phase-2-feedback-review-guide.md`, "What falls short or was not done" — "stays in the line under the Parts step's list" — stated
- A sliced file of an earlier slice job is still served by its id for its two hours, against the owner's "no way we're serving up an old slice file"; only a hand-made request reaches it — same guide, "What falls short or was not done" and decision 28 — "the front server answers a request naming an earlier slice job" — stated
- A send already pressed is not recalled by a later change to the plate — same guide, decision 26 — "A Send already pressed is not recalled" — stated
- Two tabs on one stored plate without the browser's locks (plain HTTP from another machine) are untested — same guide, "What falls short or was not done" — stated
- The previews' look scripts `look-preview-step` and `look-final-fixes` are broken (each stops before its last picture, cause not found) — `CLAUDE.md`, component table (wizard row) — "each stops before its last picture, cause not found" — stated
- Phase 4 (Onshape panel) is built but "not yet used in real Onshape" for the later fixes; sign-in the user never sees was not tried — `docs/plans/penguin-slicer-plan.md`, "Known future work" — "Whether the trip to Onshape can be made inside the panel without the user seeing it is not known and was not tried" — stated
- Phase 5 printer parts are joined with the simulated printer and unproven at the H2S (a print that fails by itself, a stop while preparing, an AMS print from any slot but the first, and others) — `CLAUDE.md`, component table (delivery row), and plan "Known future work", "A print from an AMS, seen at the real printer" — stated
- Changing an uploaded part's units after upload: remove and upload again — plan "Known future work", "Changing an uploaded part's units without uploading it again" — "Today the fix is to remove the part, change the choice and upload the file again." — stated
- No time left is shown for slicing; the estimate is off by about 2x on fitted plates and 5x on 100 spacers — plan "Known future work", "A better estimate of slicing time" — "so the wizard shows no time left" — stated
- Arrange packs footprints, not shadows, so it never nests parts — plan "Known future work", "Arrange packing shadows" — stated

### Front server (phase 2 work)

- Phase 2 front server is built but for the previous-release tests (second release needed) — `CLAUDE.md`, component table (front row) — stated
- The order of slices after a slice service restart is not kept; cost is one longer wait — `docs/orchestration/phase-2-feedback/records/final-review.md`, "The findings still open" item 1 — "The order of slices after a slice service restart is not kept" — stated
- Two faults left on `main`: an answer nested deeper than Python's reader goes is not caught; a stored record naming another slice job makes the sweep delete that job's file early. Neither occurs today — `docs/phase-2-review-guide.md`, "2. What falls short of a target" (The front server) — "The front server never writes such a record" — stated
- A request body up to 7.5 MB is received whole before the checks; "a bound for each route is phase 3's, at the host" — same section, table row "Refused before the body is read" — stated. Whether phase 3 set it was not checked — inferred
- Connections past 400 are refused until one closes; limiting one client belongs at the host — `front/README.md`, "The limits that matter" — "Past 400 the front server accepts no more until one closes" — stated
- The figures 50 idle connectors, 40 following pages and 4 streams per user are a proposal, not ruled on — `front/README.md`, "The figures for users at once" — "have not been ruled on" — stated
- Front server memory at the hosted target, the monthly cost, Railway's request-body limit, whether Cloudflare holds progress streams, and an upload through the hosted address across a deploy of the front server are unmeasured — `front/README.md`, "What is undecided or unmeasured" (About the host) — "Still to be seen on the real service" — stated. Check phase 3 records before relying on these, since phase 3 was declared done Sat 2026-12-05 — inferred
- Edit screens for the configuration are not built; "No user can change one" — `front/README.md`, "The fixed set, until the edit screens exist" — "in no phase yet" — stated
- Nothing checks a group's configuration against the catalog; after an Orca upgrade a missing profile shows only as a failed slice — `front/README.md`, "A configuration that names a profile the catalog has lost" — "As designed, nothing compares the two" — stated
- A deploy is not started by anything; the owner is to talk with the Railway project's co-lead and decide — plan "Known future work", "What starts a deploy" — stated
- No loop guard for the printer connector, the front server's calls to the slice service, or the buckets — plan "Known future work", "A loop guard for the printer connector, the slice service and the buckets" — stated
- An asynchronous server for the held wait is deferred — plan "Known future work", "An asynchronous server for the held wait" — "limits how many connectors it serves" — stated

### Slice service

- Taking Orca 2.5.x is not possible yet: Bambu profiles are packed in `BBL.opc`; the pin stays at 2.4.2; size of the work unknown — `slice/README.md`, "Taking a new Orca version" (Where it stands) and "Known future work"; `CLAUDE.md`, "Gotchas learned the hard way" — "the pin stays at 2.4.2 until it can" — stated
- High Flow speeds: five of the sixteen process profiles give faster walls and infill for High Flow that Orca 2.4.2 does not use (outer wall 120 mm/s, not 500, at 0.30 mm); not verified for Orca 2.5; to be settled when real profiles are made — `docs/phase-2-review-feedback.md`, item 28; plan "Known future work", "Profiles for the real printer" — stated. For PETG the plan says the flow limit of 12 mm³/s holds speeds to about 65 to 110 mm/s, so the issue "does not arise for PETG" — stated
- G-Flex PETG has never been printed; the first print at the H2S is the proof — `docs/plans/penguin-slicer-plan.md`, "Where things stand" (The slice service) — "G-Flex PETG has not been printed yet" — stated
- PETG profiles (Structural, Pulley, Mount, Draft) wait for real prints: hole compensation, press fits, supports coming off, lightning infill, real times — `docs/orchestration/print-profiles/record.md`, "What only printing can show" — stated
- No profile for Polymaker PA6-CF or TPU 95A; PLA is still Orca's stock profile; the owner decided Mon 2026-12-14 not to add a profile for Polymaker PETG now — plan "Known future work", "Profiles for the filaments the owner has, and a better PLA profile" — stated
- Mount and Structural are to be made one profile (asked Sun 2026-12-06) — plan "Known future work", "One profile for Mount and Structural" — stated
- Cooling: a profile may replace process settings only; fan settings need a contract change — plan "Known future work", "Cooling for stronger PETG layers"; `docs/orchestration/print-profiles/record.md`, Rulings 5 — stated
- A value inside a setting's bounds that Orca refuses against another setting fails after Orca has started and does not name the setting; only one such case measured — `docs/phase-2-review-guide.md`, "2. What falls short of a target" (The slice service) — stated
- Five failure remedies offer "try again" where the contract marks a repeat not worth it — same section — "five remedies" — stated. Status after later fixes not checked — inferred
- Four text settings (notes, extra solid infill layers, two infill rotation templates) are not offered; the owner left them out Wed 2026-12-02. Closed — `wizard/README.md`, "Advanced settings" — "the owner left them out on Wed 2026-12-02" — stated
- Orca's own nondeterminism: with several CPUs, sliced files differ slightly run to run; one CPU is 2.2 to 2.5 times slower; production keeps all CPUs, "Left for the owner" — `docs/orchestration/real-parts/result.md`, "Choices" — stated
- Contract examples differ from the real table (part record, progress report stage name, settings table example); no user reads them — `docs/phase-2-review-guide.md`, "The contracts' examples" — stated
- The shared set of plates for the placement checks has height plates 0 and 1 mm from the figure, not 0.01 mm — `docs/phase-2-review-guide.md`, "2. What falls short of a target" (The slice service) — stated
- The placement check once did not foresee supports (four-each-a refused as `slice.orca_too_close` with supports on). Later closed: the spacing with supports on is 12 mm — `docs/orchestration/real-parts/result.md`, "What was refused, warned or failed"; `contracts/plate-configuration.md`, "Limits" (`SPACING_SUPPORTS_MM`) — stated
- The request that cancels a slice job is built but unused — `slice/README.md`, "What is built and what is not" — stated
- Slice time and memory estimate fit; slice container memory limit, disk (what the part store and finished jobs take), Orca on plates near 6,000 MB, a stop during a slice at Railway: see section 4

### Send step and printer-side items that touch slicing

- Preselection when two filament profiles of one material are not interchangeable (G-Flex beside ordinary PETG): nothing built; the user checks the preselected spool at every send — plan "Known future work", "The Send step's preselection when two filament profiles of one material are not interchangeable" — stated
- Nozzle options: every plate is sliced for the 0.6 mm High Flow nozzle; four PETG configuration profiles need 0.4 mm forms; a vendor-advises-against warning belongs with this feature — plan "Known future work", "Nozzle options, and a test with each of the owner's nozzles" — stated
- Which build plate a slice is for (always Textured PEI) and whether the plate is clear are open — plan "Known future work", "The build plate a slice is for", "Whether the plate is clear when a print starts" — stated
- Other Bambu Lab models: delivery reads the H2S only — plan "Known future work", "Other Bambu Lab models" — stated

## 2. How printers, nozzles, filaments and process profiles are chosen today

### What each term is

- **The profile catalog** is the slice service's own list of Orca profiles, each written out in full with nothing left to inherit; it records which printers each filament and process fits — `slice/README.md`, "Offer profiles: the profile catalog" — "every Bambu Lab H2S printer profile of the pinned Orca, and every filament and process profile that names one" — stated. Built by `slice/scripts/flatten_orca_profiles.py` into `slice/src/penguin_slice/profiles/catalog/` — `slice/README-details.md`, "Profiles" — stated
- **The configuration** is a group's shared settings, one JSON document per group: `printer`, `upload_units`, `filaments` (1 to 20, each with name, colour and 1 to 20 profiles); each configuration profile names its three Orca profiles plus overrides of process settings — `contracts/configuration.md`, "Fields", "Filament", "Profile" — stated
- **The built-in default** is the document a group gets with no document or an invalid one. It names the H2S 0.6 mm nozzle, reads uploads in millimetres, and offers PETG, PLA and G-Flex PETG — `contracts/configuration.md`, "The built-in default"; copy at `contracts/examples/configuration-default.json` — stated
- **Own filament profile** is a filament profile PenguinSlicer writes: an Orca filament profile as parent plus the settings it replaces — `docs/specs/2026-12-13-g-flex-petg-filament-design.md`, opening terms — stated
- **The table of settings** lists every setting a plate configuration may change (334 at Orca 2.4.2) with Orca's labels and explanations, each process profile's value of each setting, and the catalog's names with each printer's plate size — `contracts/settings-table.md`, opening and "Rules" — stated

### What exists today

- Printers: four H2S profiles, one per nozzle size: 0.2, 0.4, 0.6, 0.8 — `slice/src/penguin_slice/profiles/catalog/printer/` (four files); `slice/README.md`, "Offer profiles" — stated. No other model.
- Printer height is 340 mm on every catalog printer — `slice/README.md`, "How well it must do it" table — stated
- Nozzles: the flattening script writes the High Flow variant and the Textured PEI plate into every printer profile; every printer in the catalog therefore reads `high_flow` — `slice/README-details.md`, "Profiles" — "a value the flattening script writes, not one Orca chose" — stated
- Filaments: 137 (136 Orca's plus `Polymaker G-Flex PETG @BBL H2S`); the default offers Generic PETG, Generic PLA and G-Flex PETG — same sources — stated
- Process profiles: 16: 0.6 nozzle: 0.18 Balanced Quality, 0.24 Balanced Quality, 0.30 Standard; 0.2 nozzle: 0.08 High Quality, 0.10 Standard, 0.12 Balanced; 0.8 nozzle: 0.24 Balanced, 0.32 Balanced, 0.40 Standard; five more with no nozzle in the name (0.08, 0.12, 0.16, 0.20 High Quality; 0.16, 0.20, 0.24 Standard) — `slice/src/penguin_slice/profiles/catalog/index.json` — stated (read from the names; which printer each fits is in the index)
- The catalog lists 27 Orca profiles it left out, each with a reason; the first reads "filament_extruder_variant has no 'Direct Drive High Flow', only ['Direct Drive Standard']" — `slice/README.md`, "Offer profiles"; `catalog/index.json` ("skipped") — stated
- The default set (a plate configuration naming no printer): H2S 0.6 nozzle, Generic PETG, 0.24mm Balanced Quality, Textured PEI — `slice/README.md`, "Offer profiles"; `contracts/plate-configuration.md`, "Profiles" — stated

### Who edits the configuration, and how

- Nobody through a screen. Every group gets the default, unless the owner writes a document by hand and places it in the state bucket through Cloudflare's console — `contracts/configuration.md`, "How it is kept"; `front/README.md`, "The fixed set, until the edit screens exist" — "No user can change one." — stated
- "Administrator" means whoever edits the configuration and pairs the printer; in the design it is every user of a group — `docs/mockups/print-wizard/DECISIONS.md`, terms table; `CLAUDE.md`, "Terms" — stated
- The write path exists though no screen uses it: reads and writes are whole-document, a write is conditional, the second of two edits is told to reload — `contracts/configuration.md`, "How it is kept" — stated
- An invalid document gets the default, the saved file is left alone, and the log names the first broken rule. The front server does not check that names are in the catalog or that overrides are in the table; the slice service refuses at slice time — `contracts/configuration.md`, "When a document is invalid" — stated
- A wrong printer name is not caught: the group sees that printer's plate size — `contracts/configuration.md`, annotated example, "printer" — stated

### What "Advanced settings" lets a user change, and saving

- Every setting that is a parameter with a value: 334 of Orca 2.4.2's 355 process settings, in Orca's six sections and 39 groups; process settings only, no filament or printer settings — `wizard/README.md`, "Advanced settings"; `contracts/settings-table.md`, "How it is made" — "A setting of the filament or the printer profile cannot be replaced" (`contracts/configuration.md`, annotated example) — stated
- Not offered: programmatic settings (run a program, name a file, custom G-code) and four text settings — `wizard/README.md`, "Advanced settings" — stated
- Changes sit in one shared set with the four quick changes (Infill, Walls, Supports, Brim); a change is a departure from the profile's value — `wizard/README.md`, "The Settings step" — stated
- Not saved for next time except in the browser: "they are kept in the browser's storage ... and come back after a refresh". A stored plate is dropped 12 hours after last use — `wizard/README.md`, "Advanced settings" (last paragraph), "What the browser keeps" — stated
- Changing the filament or the profile clears every change — `wizard/README.md`, "The Settings step" — "Changing the filament or the profile clears every change" — stated
- No search box, no Common/All switch, no "changed only" filter — `wizard/README.md`, "Advanced settings"; mockup question M26 asks whether to bring "Changed only" back — stated
- The profile's value of a setting is its override if it has one, else the process profile's — `contracts/configuration.md`, "Profile" — stated

### Plan (a): a fuller catalog from Orca's Bambu printer, nozzle and filament profiles, with an administrator's page

- No document designs an administrator's page or an enable/disable list. The nearest entries are "Edit screens for the configuration" and "Permissions inside a group" — plan "Known future work" — "Every user of a group may edit its configuration ... Limits are added if a group needs them." — stated
- Orca 2.5.x packs the Bambu profiles in `BBL.opc`; the catalog script cannot read it; pin stays at 2.4.2. Tried Sat 2026-11-19: upgrade to 2.5.1 stopped at "machine profile 'Bambu Lab H2S 0.6 nozzle' not found"; return to 2.4.2 left no change — `slice/README-details.md`, "What happened when the command was run to other versions and back"; `CLAUDE.md`, "Gotchas learned the hard way" — stated
- Orca's profiles inherit from one another and Orca's command line does not resolve `inherits`; the desktop app exports only differences; the catalog therefore stores each profile flattened and regenerates after an Orca upgrade — `slice/README-details.md`, "Profiles" — stated
- The generator takes only H2S-family printers and filaments and processes naming one. A wider catalog is a change to that selection (not stated as a plan) — `slice/README.md`, "Offer profiles"; `docs/specs/2026-12-13-g-flex-petg-filament-design.md`, "Own filament profiles in the profile catalog" ("every Orca filament profile that fits a printer of the H2S family") — inferred
- Compatibility: the catalog records which printers each filament and process fits; a plate configuration is refused unless the printer is in the catalog and its filament and process fit it — `slice/README.md`, "Offer profiles"; `contracts/plate-configuration.md`, "Profiles" — stated
- Variant compatibility: a filament lacking a High Flow variant is skipped (27 today); the filament's list values hold standard then High Flow, and the catalog slices with the High Flow value — `catalog/index.json` ("skipped"); G-Flex design, table of the profile — "The catalog slices with the High Flow value." — stated
- The catalog is fixed until the Orca version moves; who notices a configuration naming a profile the catalog has lost is open until the first upgrade; adding or removing catalog entries per group would raise the same question — `slice/README.md`, "Who notices a configuration that names a profile the catalog has lost" — "nothing is designed to notice a configuration that still names it" — stated; extension to a larger catalog — inferred
- Process settings keyed by nozzle: at Orca 2.4.2 no setting is `per_variant`; Orca 2.5 keeps Standard and High Flow values apart (release notes, unverified by slicing) — `contracts/settings-table.md`, field `per_variant`; plan "Known future work", "Profiles for the real printer" — stated
- The table of settings is taken from Orca's source at each version, with every setting classified, so a larger catalog changes `process_values` (about 366 kB, 34 kB compressed, for 16 process profiles) — `contracts/settings-table.md`, "Rules" — stated; size growth with a larger catalog — inferred
- Own filament profiles to fill gaps (an id such as `PMPE20` the printer's list lacks) exist; a printer, nozzle or filament Orca ships needs none — G-Flex design, "New entities and identifiers" — inferred
- Other models: delivery's readings, fault tables, stage numbers and print address differ by model; each stays believed until a calibration run — plan "Known future work", "Other Bambu Lab models" — stated
- Slicing for another nozzle: filaments and process profiles are chosen per printer profile (nozzle size is part of the printer name), the four PETG configuration profiles are on 0.6 mm process profiles and need 0.4 mm forms — plan "Known future work", "Nozzle options" — stated

### Plan (b): save advanced settings on a filament as a new profile

- Recorded: "An administrator should be able to make a profile, or change one, from the settings of advanced settings and save it into the group's configuration under a name" — plan "Known future work", "Profiles made and edited from advanced settings, and advanced settings turned off for some users" — "It needs design" — stated. Open points listed there: what a saved profile holds (today "one of Orca's process profiles with replacements"), who is an administrator "once not every user is", and what a user without advanced settings sees of a profile's settings
- The profile's data already has a home: `overrides` in a configuration profile, checked against the table of settings. A saved profile would write there — `contracts/configuration.md`, "Profile" — inferred
- A saved profile cannot change filament-profile settings (temperature, fan, flow); that is why G-Flex needed an own filament profile — `contracts/configuration.md`, annotated example ("a group that needs another temperature needs another Orca filament profile"); plan "Cooling for stronger PETG layers" — stated
- Writing needs the edit path: whole-document conditional write exists; no screen — `front/README.md`, "Writing" — stated
- A saved profile written against a catalog entry would hit the "lost profile" question after an Orca upgrade — `slice/README.md`, "Who notices a configuration that names a profile the catalog has lost" — inferred
- A rename is costly: a saved configuration naming a renamed filament profile is invalid, and the group gets the default until its document is edited — G-Flex design, "New entities and identifiers" — stated
- The wizard keeps a user's choice by filament and profile names; a name gone from the document falls back to the first filament or profile — `contracts/configuration.md`, "Profile" (last paragraph) — stated

### What the G-Flex PETG work did to add one own filament profile

- One hand-written file in `slice/src/penguin_slice/profiles/own/filament/` holds the name, parent (`Generic PETG @BBL H2S`), printers it fits (H2S 0.4 and 0.6 mm), replaced settings (29 in the design's table; flow limit and fan top speed deliberately kept as the parent's) and the source of its figures — G-Flex design, "Own filament profiles in the profile catalog" and "The G-Flex filament profile" — stated
- The build refuses: a setting the parent lacks (Orca silently ignores unknown settings), a value of another form or length, a value equal to the parent's, a name or `filament_id` of an Orca profile, a missing parent, a printer the parent does not fit — same sections; `slice/README.md`, "Offer profiles" — stated
- The catalog, the table of settings, the table of filament profile names and the built-in default each gained an entry; the default's third filament has one profile "Standard" copied from PETG Structural — G-Flex design, "The built-in default configuration"; `contracts/configuration.md` — stated
- A group with its own saved configuration sees nothing new until it adds `Polymaker G-Flex PETG @BBL H2S` to its document — G-Flex design, "What a user sees" — stated
- A new Orca that ships the same name or id fails the build; delete the own file to switch to Orca's — G-Flex design, "New entities and identifiers"; `slice/README.md`, "Taking a new Orca version" — stated
- Built Mon 2026-12-14 as four units (catalog, send log, page line, records) — `docs/plans/2026-12-14-g-flex-petg-filament-plan.md`, "Units" — stated

## 3. Owner feedback recorded as not yet done

- High Flow speeds: "nothing is built now"; to be raised "at the point in time we're doing the work to actually replace the temporary profiles" and checked when Orca 2.5 is taken — `docs/phase-2-review-feedback.md`, item 28 — stated
- Items 10, 16, 25, 26 need no code; items 23 and 28 change documents only; every other item of the Phase 2 feedback is recorded as built — `docs/phase-2-review-feedback.md`, "The feedback is complete (Wed 2026-12-02)"; plan "Where things stand" ("is built") — stated
- Item 19 (slice service lines at a deploy) was a question still open on Wed 2026-12-02; hosted, the stopping slice service waits for no log fetch and its last lines stay in the host's log view (7 days). Treat as closed — `front/README.md`, "The limits that matter" — stated
- The owner's checks left to the owner: renders of each trial part, the layer preview's and Layout step's frame rate on the Mac, round parts exported from Onshape at coarse and fine settings — `docs/plans/penguin-slicer-plan.md`, "Phase 2" (Needing an answer from the owner); `wizard/README.md`, "The risks to try first in phase 2" — stated
- Mockup questions M1 to M29 (lay on face, mouse, tools such as scale and cut, "Changed only") are listed; no answers recorded in the file read — `docs/mockups/print-wizard/DECISIONS.md`, "Please react to these" — stated
- Asked Sun 2026-12-06 and not built: one profile for Mount and Structural; profiles for the owner's filaments and a better PLA; several printers for a group; one connector serving several printers added from the page; a queue of plates; a group's own label for a filament source; profiles made from advanced settings and advanced settings hidden from some users; the test routine for clicks in complicated assemblies — plan "Known future work" (each entry) — stated
- Asked Sat 2026-12-05: change a part's units without uploading again — plan "Known future work" — stated
- The owner's decision on what starts a deploy waits for a talk with the Railway project's co-lead (said Sat 2026-12-05) — plan "Known future work", "What starts a deploy" — stated
- Mon 2026-12-14: slicing for another nozzle "planned soon"; no filament profile for Polymaker PETG now — plan "Nozzle options" and "Profiles for the filaments the owner has" — stated
- Cooling experiment (print a bearing block with default fan and one with lowered fan, break across layers) is not done — plan "Cooling for stronger PETG layers" — stated
- First prints at the H2S for G-Flex and the PETG profiles, and the owner's calibration session at the H2S, are not done — plan "Where things stand"; `docs/orchestration/print-profiles/record.md`, "What only printing can show" — stated
- Three items closed by later records: the walls menu (2, 3, 4, 5, 6), the name "Advanced settings", and the product name in item 17 are built — `docs/phase-2-review-feedback.md`, "The owner's answers to the three points left open" — stated

## 4. Limits that matter with more users

### Slice queueing, memory, processes

- One Orca runs at a time, four wait, the fifth gets "The slicer is busy with other plates."; both counts are slice service settings, starting figures to change from the log — `slice/README.md`, "Run one slice at a time, and let a few wait"; "How well it must do it" table — "the fifth to arrive while four wait is told 'busy'" — stated
- The wait in the worst case is four full time limits; at the slowest measured plate (34.3 s) the last in line waits about 137 s — same section — stated
- One user can hold all five places; accepted — same section — "That is accepted, and capacity is added if it proves too little." — stated
- Memory ceiling: 2,000 MB on one machine, 6,000 MB hosted as a starting figure chosen without a measurement there; the host sizing adds 502 MB of rise and 400 MB for the service (6,902 MB by calculation) — `slice/README.md`, "How well it must do it" table — stated
- Heaviest plate measured at Railway (Sat 2026-12-05): 2,562 MB, 30 s; nothing near 6,000 MB measured; time limit 240 s; the two estimates; "two Orcas at about 3,000 MB each" versus one is undecided — `slice/README.md`, "Unmeasured" — stated
- Orca's memory spike is under a tenth of a second; the watchdog uses the kernel's high-water mark; a plate near the ceiling can go either way — `CLAUDE.md`, "Gotchas"; `slice/README.md` ceiling section — stated
- With 2,000 MB, twelve of the largest block with supports on and about 95 pulleys or more are stopped as too large — `slice/README.md`, "How well it must do it" table — stated
- Number of slice service processes: one, in one container. Slice jobs live in that process's memory; several worker processes behind one address lose slice jobs; "More than one slice container" is "new design, not a setting"; a pool is a backlog entry needing design — `slice/README.md`, "Known future work"; `CLAUDE.md`, "Gotchas"; plan "A pool of slice service processes, sized by how busy slicing is" — stated
- Whether slice jobs wait often is read from the log's report of slicing (jobs run, waited, longest wait) and the regular error look — plan "A pool of slice service processes ..."; `CLAUDE.md`, "Deploying and reading production" — stated. The ledger `docs/error-looks.md` was not read
- Limits per plate: 150 instances, 25 different parts, 7.5 MB and 157,284 triangles a part, 1 MB a plate configuration, 340 mm height, 5 mm spacing (12 mm with supports on) — `contracts/plate-configuration.md`, "Limits" — stated
- Request rates per user: 120 part uploads a minute, 30 plate configurations a minute, 4 progress streams — `front/README.md`, "The limits that matter" — stated

### Storage

- Part store on the slice service: 1,024 MB on one machine, kept two hours after last use; chosen without measurement, to be set for the slice container "before phase 3"; not found closed in the files read — `slice/README.md`, "Unmeasured" (Disk); `docs/phase-2-review-guide.md`, "The slice service" table — stated
- Known disk figures: 187.5 MB of parts for one full plate, 269 to 448 MB for one slice job's folder on the largest plate — `slice/README.md`, "Unmeasured" (Disk) — stated
- Sliced file: at most 50 MB (0.08 to 14.1 MB so far), kept two hours after its slice ended or after its last print ended if later; R2 backstop three days; sweep every ten minutes — `front/README.md`, "The limits that matter" — stated
- Log bucket lines 90 days; one machine's log folder 90 days and 5 GB; one connector's printer messages 1 GB a day — same table — stated
- Browser storage: 25 parts of 7.5 MB per tab's plate; a stored plate dropped after 12 hours unused; several tabs' storage unmeasured — `wizard/README.md`, "How well it must do it" table (Storage in the browser) — stated

### The two-hour rule

- A sliced file is kept two hours; after that the front server refuses it and the page shows an "expired" message with "Slice again"; the stored plate outlives it (12 hours) — `wizard/README.md`, "A sliced plate that expires" and "What the browser keeps"; `front/README.md`, limits table — stated
- A slice ended up to 30 s late when the progress stream had to be reopened, so a file can be kept up to 30 s past its two hours — `docs/phase-2-review-guide.md`, "2. What falls short of a target" (The front server) — stated
- Mockup question M18 asks whether dropping at two hours is right; the owner's answer is not in the file read — `docs/mockups/print-wizard/DECISIONS.md`, "Please react to these" — stated

### Browsers

- Chrome, current stable, desktop or laptop, is supported and is where every measurement was made; Safari is not supported, in the panel or outside it, and gets a plain page from the front server — `wizard/README.md`, "Browsers other than Chrome" — stated
- Edge: the wizard's guide says "Edge is tested"; the review guide says a run of the browser tests in Edge was not made because there is no Edge on the machine — see conflicts

### Other limits worth knowing

- Threads: 100 serve requests; idle connectors about 50; pages following about 40; connections held open 400 — `front/README.md`, "The limits that matter" — stated
- Onshape's yearly allowance is 2,500 calls; a sign-in costs 2; the owner's reading was 257 on Sun 2026-12-06 — `front/README.md`, limits table; plan "Which calls Onshape counts against the yearly allowance" — stated
- Railway's interface allows 1,000 requests an hour for the token, shared by all agents — `CLAUDE.md`, "Gotchas" — stated
- Estimated cost: about $7 a month with a few slices a day (calculation, not measured) — `front/README.md`, "The cost" — stated

## Conflicts and open questions

- Edge: the wizard's guide says Edge is tested, the review guide says no Edge run was made. Which holds now is unknown. Locators: `wizard/README.md`, "Browsers other than Chrome"; `docs/phase-2-review-guide.md`, "What was not built, or not measured".
- Hosted figures: the slice guide still says phase 3 "still needs" the memory ceiling, time limit and part-store limit set from measurements, while phase 3 was declared done on Sat 2026-12-05. Whether the hosted settings in `deploy/settings.toml` were changed was not checked.
- The wizard's guide lists the quick-change menu as an open item the owner "has still to confirm"; no later record answering it was found.
- Phase-2 review guide "What falls short" rows predate later work (the four text settings, cookie size, the lines at a deploy). Each was checked against later documents above and reported as closed where a later document says so; others (the five retry remedies, request-body bound at the host) were not.
- Whether a fuller catalog needs the profile catalog's size, the table of settings (366 kB today for 16 process profiles) or the wizard's menus redesigned is not discussed in any document; the answer is inferred only.
- Where a saved profile would live, and how it relates to the catalog's names after an Orca upgrade, is not decided anywhere.

## Not read

- `docs/phase-2-review-guide.md` Part 3 and Part 4 in full (about 650 lines): skimmed by heading only, since later feedback and guides cover them.
- `docs/phase-2-review-feedback.md` items 1 to 27 beyond items 18, 28 and the closing sections.
- `docs/orchestration/phase-2/records/*` and `docs/orchestration/phase-2-feedback/records/*` except `final-review.md` "The findings still open"; `docs/orchestration/real-parts/` except `result.md` partly (brief, fix-1, review-1, review-2 not read).
- `docs/research/2026-12-05-print-profiles-for-robot-parts.md`, `docs/research/2026-11-19-wizard-layout-and-advanced-mode-research.md` (grep only), `docs/guides/petg-profiles.md` (headings and grep only).
- `slice/README-details.md`, `wizard/README-details.md`, `front/README-details.md` beyond the passages cited; `docs/error-looks.md` (real queue figures, if any), `docs/architecture.md`, `docs/phase-3-review-guide.md` and `deploy/settings.toml` (hosted settings).
