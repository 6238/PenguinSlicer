# Printer delivery: what is outstanding before other groups with other printers could rely on it

Read on Tue 2026-12-15 from the sources named in the task. Paths below are relative to the
repository root (`/repos/popcornpenguins/penguin-slicer/.worktrees/before-other-teams-specs`).
"Seen" and "believed" are the documents' own marks. A later record overrides an earlier one;
where an old document still says "never run on Windows" or "nothing is hosted" and a later
record shows otherwise, the item is listed under section 3 or in "Conflicts" and not as open.

## Short answer

- One printer model has been seen: the H2S (0.6 mm high-flow nozzle, one AMS 2 Pro, one external spool). Every reading of the printer's messages is a table in the relay, each row marked seen or believed. Every other Bambu model is believed only, from Orca's source and community libraries; nothing was run on one.
- Seen at the H2S: pairing, ordinary prints (Sat 2026-12-05), stop from the page while printing, stop at the printer's screen, pause for a person, restart of the connector and of the front server during a print, file removal, first AMS print from slot 1 (Sun 2026-12-13), over the hosted service.
- Still unseen at the H2S: a print that fails by itself; a stop from the page while the printer prepares or waits; every AMS case but slot 1 (other slot, filament change, run-out, tagged spool, AMS HT, emptied slot); and every case of "a printer that cannot be connected to" and of "the last print's ending" (built Tue 2026-12-08 against fakes only).
- Design today: one group has one printer, one paired-printer record, one connector id; a connector holds one printer (address, serial, access code in its settings file) and belongs to one group. Plan entries "More than one printer for a group" and "One printer connector serving several printers" are listed as future work, not designed.
- Adding a printer today happens at the connector's computer: its `pair` command asks for the address (or lists announced printers), the serial number, then the access code, and shows a pairing code that a user types on the page. Only the access code and IP address of an already-paired printer can be changed from the page (built Tue 2026-12-08). The contract already names the printer by an `id` in the connection-change call and by the serial in the sync answer, which is a start for several printers.
- Nozzle: every plate is sliced for 0.6 mm high flow; a printer reporting any other nozzle is refused every send. Filament: materials compared by name; one filament per sliced file; a table of profile names; no group labels; G-Flex PETG has a workaround only.
- Other models: documents record differences (whole report versus deltas, idle stage -1 versus 255, storage and print-address forms, signing by firmware, AMS Lite, two-nozzle models). The pair command warns, without refusing, when it learns another model, but only from an announcement, not from a typed address. Nothing says what LAN Only / Developer Mode requirements other models have; for the H2S it is believed that the printer refuses starts in any other mode, not yet shown.
- Bugs from real use were fixed the same day or soon after (list in section 3); open from real use: a standing "front door open" report and a code with no description shown beside prints, the Send step's revisions the owner expects, and the words for a hand-set spool.

## 1. Unproven, never seen at the H2S, deferred, not built, broken, or left for the owner

### 1a. Cases the owner or a person has to make at the printer (checklist not finished)

Source for all of 1a: `docs/guides/session-at-the-h2s.md`, heading "Cases to make at the printer (calibration)", unless another heading is named.

- A print that fails by itself, not stopped by anyone: never seen; believed that the printer clears its error code at the end and keeps it in a second field. Heading "The last print's ending and the printer's state". Also `docs/orchestration/printer/records/2026-12-05-first-prints-at-the-h2s.md`, "What is left".
- Stop from the page while the printer prepares, and while it waits for a person: unseen (Orca's stop form was seen only while printing, layer 71 of 74). Headings "Cases to make..." and "The walk of what it is for"; `docs/orchestration/printer/h2s-messages.md`, "The second print".
- Stop at the printer's screen of a print that is going (only a waiting print was seen). Same checklist.
- A print that waits because the plate is missing (a part left on the plate was seen; the plate missing was not). Same checklist.
- A print stopped partway, then a new print: what the first messages hold of the old print's layer and percent. Same checklist.
- Summary of the printer messages in the log, hour by hour, idle and printing, to check a day stays well under 1 GB before leaving a connector on overnight: unchecked. Same checklist.
- AMS, still unseen after the Sun 2026-12-13 print: a print from another slot; the external spool while a slot is loaded; a slot running out (change to another slot or pause); taking a spool out and putting it back (which presence field moves); a spool with a tag; an AMS HT; a second unit; `tray_now` 254; a message carrying part of `ams`; a print refused because its slot was emptied before the start. `docs/orchestration/printer/h2s-messages.md`, "The first print from the AMS, read on Sun 2026-12-13", last paragraph; `docs/guides/session-at-the-h2s.md`.
- A filament slot of another material than the plate's: warning "still to be tried". `docs/guides/session-at-the-h2s.md`, "The walk of what it is for", item "The filament source".
- Nozzle check with each nozzle: with the 0.6 mm high-flow nozzle fitted, a plate for another diameter refused; a standard nozzle: Send off for every plate. Never tried. Same walk, item "The nozzle". Plan entry "Nozzle options, and a test with each of the owner's nozzles", `docs/plans/penguin-slicer-plan.md`, "Known future work".
- Files removed: listed as to be confirmed by looking at the printer's storage (the removal itself was seen, `250 Delete operation successful`, Sat 2026-12-05). Same walk, item "Files removed".
- The Send step's card of a print that finished: not seen on the live page (the third print was stopped). `docs/orchestration/printer/records/2026-12-05-first-prints-at-the-h2s.md`, "What is left".

### 1b. A printer that cannot be connected to (built Tue 2026-12-08, never at the H2S)

Source: `docs/guides/session-at-the-h2s.md`, heading "A printer that cannot be connected to"; `docs/plans/penguin-slicer-plan.md`, "Where things stand".

- The H2S's answer to the model question and its own name; the first sync after the update.
- Certificate: issuer and key digest before and after a restart, a firmware update and a new access code (the serial check rests on it; stricter check not designed). Also `docs/specs/2026-12-07-printer-unreachable-design.md`, "Changing the access code or the IP address from the page", Security.
- How long the H2S takes to start; whether it slows repeated wrong logins; a printer rejecting logins while starting.
- Changed access code, changed IP address (search finds it, or the printer's announcement), LAN Only Mode off, Developer Mode off, guest network that passes pings: which case shows is believed, not seen.
- On a Mac with Local Network permission off: believed text; whether macOS needs Terminal quit and opened again.
- Network tools' output on Windows, macOS and Linux for the probe: every row of its table is written by hand from documentation, not recorded.
- Where the screens are: Settings, then LAN Only (seen at the first setup, Thu 2026-12-03); the WLAN page and the firmware update screen are believed (`docs/specs/2026-12-07-printer-unreachable-design.md`, "How a printer is named").
- How often a connector is offline at the moment an access code changes: unknown (the change is held 10 minutes in memory only).
- How a managed network takes a search of its addresses: unknown (reports from one needed).

### 1c. The last print's ending (built Tue 2026-12-08, never at the H2S)

Source: `docs/guides/session-at-the-h2s.md`, heading "The last print's ending and the printer's state"; `docs/plans/penguin-slicer-plan.md`, "Known future work", row "The last print's ending, seen at the real printer".

- Caution in amber after 30 seconds of a message on the idle printer's screen; whether the printer refuses a start with the message standing; which serious health reports an idle printer raises.
- The badge across two browsers, and 12 hours as the time users come back; the 40 seconds of an exact time.
- A printer report cut for size losing `fail_reason`.
- Two scenarios of the simulated printer (`stopped_then_idle`, `idle_prompt`) written by hand, to be cut from the log. `CLAUDE.md`, row `delivery/`.
- The pictures of the icon's new screens beside the mockup are not drawn. Plan, same row.

### 1d. Windows and other computers

- Windows: the connector was paired and ran prints from a Windows computer over Tailscale on Sat 2026-12-05 (`docs/orchestration/printer/records/2026-12-05-first-prints-at-the-h2s.md`, table). Still unchecked, listed under "On the Windows computer, over Tailscale" in `docs/guides/session-at-the-h2s.md`: what the firewall asks; whether pairing hears the printer; the connection check with the printer off; the run-its-own-copy line; every printed command in `cmd.exe` and PowerShell with a file saved as `connector (1).py`; closing the console window ("last run was cut off"). That list is marked "not a condition of done".
- The guide page "The printer connector: starting it..." is untried on each system: Windows commands, starts at sign-in (Task Scheduler, a login item), what two copies running at once do (nothing stops a second copy). `docs/plans/penguin-slicer-plan.md`, Known future work, row "The guide page for the printer connector, tried on each system"; `docs/guides/printer-connector.md`, "Check that it is running".
- The pairing page says it "has not yet been tried at a real printer from start to end", lists as unconfirmed: the printer's required mode, finding the printer on the network, Windows, a changed access code or address, how long the printer takes to answer. `docs/guides/how-to-pair-a-printer.md`, "What has not been tried at a real printer" (dated Fri 2026-12-04 in its text; part is overtaken by the Sat 2026-12-05 record).
- Connector not starting at boot, no double-click install, no single executable (Rust or Go): not built, by design. `delivery/README.md`, "Not handled, by design" and "Not built"; plan rows "A connector that installs itself to start at boot" and "Moving the connector to Rust or Go".

### 1e. Believed, not seen, about the H2S

- The printer refuses a start from the connector unless in LAN-only mode with Developer Mode on: believed; and what the printer gives up in that mode is not known. `delivery/README.md`, "The printer's required mode" (recommendation: keep the requirement, state its cost once known); `docs/guides/how-to-pair-a-printer.md`, "What has not been tried".
- Heating the chamber (stage 49, `ctc` with a target), pause stages, `0500400E` as a stop code, an id outside the printer's own list such as `PMPE20` at a start, the printer's file listing form: believed. `docs/orchestration/printer/h2s-messages.md`, sections "The first real print", "The first print from the AMS", "T10.0".
- Reading heating from temperatures: not built (decision Sat 2026-12-05). `docs/orchestration/printer/records/2026-12-05-first-prints-at-the-h2s.md`, "Not built, by decision that day".
- Merging the reports of printers that send only changes: not built (same record). It matters for other models, section 4.
- Keeping the printer's model in the pairing record: first listed as not built (same record); then built on Tue 2026-12-08 as part of "a printer that cannot be connected to" (`contracts/relay-caller.md`, "What the relay keeps of an outage, and the paired-printer record", fields `printer_serial`, `printer_model`, `printer_name`). Treat as built, not seen at the H2S.

### 1f. Not built or deferred in the delivery design

Source: `delivery/README.md`, "Not built" and "Not handled, by design", unless another is named.

- Profiles for a printer with a standard nozzle: not built; such a printer is refused every send. Also `docs/guides/printer-after-first-prints-review-guide.md`, "What was left, and why".
- If the H2S ignores the slot the start names, "sending on with the Send step saying which source will be used" is the owner's to ask for. (It was seen to use the named slot for slot 1 only.)
- Pausing or resuming a running print from PenguinSlicer: not handled.
- A queue of plates: not handled; plan row "A queue of plates, started one after another at the printer".
- Checking the printer's certificate beyond the serial check: not handled (by design the connector accepts any certificate; `docs/plans/penguin-slicer-plan.md`, Phase 5, last paragraph).
- Whether the plate is clear when a print starts; the build plate a slice is for (always the Textured PEI Plate): plan rows of those names, both "asked by a tester Sun 2026-12-06", needs the real printer.
- A group's own label for a filament source; the Send step's preselection when two filament profiles of one material are not interchangeable (G-Flex): plan rows of those names. `delivery/README.md`, "Built: files, the nozzle and the filament source".
- The paired printer's name on the Layout step's line of figures: not built. `docs/printer-review-guide.md`, "The wizard"; plan Phase 5 "Components".
- Printer adapters for other brands, the preview image on the printer's screen, file names that say which part and when: plan row, new design.
- The tool the connector would use to be told a spool's real filament id (`PMPE20`) by a new command: not built; needs a calibration run first. Plan row on preselection.
- Dev copy and hosted: not about the printer; not listed here.

### 1g. Broken or open from the closing records

- Three wizard look targets fail on `main` as of Mon 2026-11-30 (`look-preview-step`, `look-print-card`, `look-final-fixes`), cause not found; still stated broken in `CLAUDE.md` (row `wizard/`). Source: `docs/orchestration/printer/records/printer-closing-leftovers.md`, "Targets missed". They are picture targets outside every suite.
- A page refreshed during a print once submitted an empty plate (refused "it has no instances") and never came back to the print card; not reproduced, cause not found, "worth a look before the session at the H2S". Same record, "Targets missed"; `docs/printer-review-guide.md`, table "The wizard". No later record found by grep that closes it.
- The first printer status after a delivery job's own deadline still names the ended job as current, for one answer (at most 10 s on the page). Same record; not found closed in the files read.
- The browser suite failed 1, 1 and 2 of 303 beside busy processes once, cause not found; later runs 304 of 304. Same record, item 5.
- 77 broken links in frozen records under `docs/orchestration/`. Same record, item 13.

### 1h. Not measured

- Fetch and upload time of a 14 MB and a 50 MB sliced file on a real link; the front server's memory with fifty held syncs; whether the held wait passes Cloudflare and Railway unheld. `delivery/README.md`, "Capacity" and "Progress streams through Cloudflare and Railway"; `docs/printer-review-guide.md`, "What was not built, or not measured". Only files up to about 0.2 MB were noted as seen on Thu 2026-12-03 (first-setup-at-the-h2s.md, "Not yet seen: ... a file larger than 0.2 MB"); later prints sent larger files, but no record gives their size or times.
- Timing figures that were guesses (15 s fresh picture, 1 minute before "start not shown yet", 5 minutes watched time, 2 minutes before a left-over end counts, 1 minute silent printer). `delivery/README.md`, "Every timing that concerns the printer". Partly answered by prints on Sat 2026-12-05 (print shown within two seconds, seen Thu 2026-12-03), no record re-closes them as a set.
- Whether Cloudflare challenges a connector: the phase 3 trial found a named script client never challenged (`docs/orchestration/phase-3/trials/railway.md:254`, outside the listed sources, cited by `docs/specs/2026-12-05-phase-3-hosting-design.md:690`); the connectors on Sat 2026-12-05 and Sun 2026-12-13 reached the hosted relay. Treat as inferred closed, not recorded as closed in the delivery guide.

### 1i. Left for the owner

- The session at the H2S as a whole: `docs/guides/session-at-the-h2s.md` (owner's calibration session, "the next system to try; not a condition of done" for Windows). `CLAUDE.md` says "unproven at the H2S" now means only what that checklist still lists.
- Revisions to the Send step: "better than before and good enough for now, with revisions to come" (the owner, Sat 2026-12-05). `docs/orchestration/printer/records/2026-12-05-first-prints-at-the-h2s.md`.
- A scenario cut from the first real print waits for an agent's reading of the tool's output before it is committed. Same record; `CLAUDE.md` now says an agent, not the owner, reads that output.
- Whether the page shows a standing health report beside a print ("The front door is open." and `0500-0200-0003-000A`, whose sentence is empty): open. Same record, "Standing reports". Seen again Sun 2026-12-13 for the front door (stood through the print and did not stop it).
- Words: "The printer has not identified this spool" for a spool set by hand: the sentence means no tag was read. Same record, "Words to look at".
- Owner choices still open in the earliest review guide (Nov 29): where "How to pair a printer" lives (now served as a guide page, built); naming a printer found by typed address (now partly addressed by the model question); the development identity on an open address (warn, built). `docs/printer-review-guide.md`, Part 4. These are early; check before relying on them.
- Deploys: nothing starts a deploy; the owner to talk with the Railway project's co-lead. Plan row "What starts a deploy". The 2026-12-08 builds were described as "not yet deployed" in the plan; `CLAUDE.md` of Mon 2026-12-14 still lists them as "not yet seen at the H2S".
- Decisions for other models: delivery guide "Which printers are supported" is built as "H2S only, warn without refusing"; the plan's "Other Bambu Lab models" row lists the needed work. See section 4.

## 2. Assumptions of one printer, one connector, one model, one nozzle, fixed filaments; how a printer is added; how pairing works

### 2a. One printer per connector, one connector or one printer per group

- "A group has one printer." `delivery/README.md`, "Pairing" first sentence; `docs/guides/how-to-pair-a-printer.md`, opening paragraph ("A group has one printer.").
- The group is defined as sharing "one configuration and one printer". `delivery/README.md`, "What it is for"; `docs/plans/penguin-slicer-plan.md`, Terms, row "group".
- "The design links one group to one connector." `docs/plans/penguin-slicer-plan.md`, Known future work, row "More than one printer for a group". Same file, rows "One printer connector serving several printers, each added and changed from the page" (asked by the owner Sun 2026-12-06: needs "a printer connector that holds several printers and a way to name a printer before it has ever connected") and "Several printers for a group, some reachable only some of the time" (needs: how a printer is named and chosen, who may send to which, what the icon and Send step show for a printer not reachable now, waiting plates, profile mismatch across printers).
- Paired-printer record: `printer/paired/<group>.json`, "one for each group with a printer paired", with one `connector` id, one `printer_name`, one `printer_model`, one `printer_serial`. `contracts/relay-caller.md`, "The paired-printer record" and "What the relay keeps of an outage".
- A group's one print stop at a time: "One print stop for a printer at a time" held in that record. Same section.
- One printer takes one delivery job at a time; a second send is refused, never queued. `delivery/README.md` (Sending, around the rule of one delivery job at a time); plan row "A queue of plates".
- A connector belongs to one group at a time; a connector paired afresh into a second group ends the first pairing unless a print is not ended. `delivery/README.md`, "A connector paired into a second group" and "Security".
- A connector's settings file holds one printer: PenguinSlicer's address, connector id, token, "the printer's address, serial number, access code, name and model". `delivery/README.md`, the table of what the connector keeps (about the "A connector that was switched off" section).
- The sync body carries one printer: `printer {model, name, serial}`, one `state`, one `printer_report` (the printer's `print` object), one `watching` print. `contracts/connector-relay.md`, "`POST /printer/connector/sync`" and "A printer that cannot be connected to".
- The page's requests have no printer argument but the connection change: `printer(asker, plate)`, `pair`, `unpair`, `send`, `mine`, `stop_print` all act on the asker's group's single printer. `contracts/relay-caller.md`, "The calls for a page's requests". Two exceptions already prepared for several: `connection_change(asker, printer: str, values, ...)` takes the printer's `id` and answers `404 delivery.printer_unknown` for any other; the sync answer's connection change names `"printer": <the paired printer's serial number>`, and results `not_this_printer` when the serial differs. `contracts/relay-caller.md`, "The call for a connection change"; `contracts/connector-relay.md`, "A printer that cannot be connected to".
- The printer's `id` is `p` plus 16 hex digits of the SHA-256 of group, connector and `paired_at`; one pairing gives one id. `contracts/relay-caller.md`, "What the relay keeps of an outage".
- Rate limits and the held wait count per connector and per user, assuming one connector per group (one held sync per connector). `contracts/connector-relay.md`, "Every request"; `delivery/README.md`, "The rate limits".
- The simulated printer plays one printer under one serial that begins like an H2S's. `delivery/README.md`, "The simulated printer".
- The relay's restart memory: delivery jobs, the print stop and the connection change are kept for one printer per group. `contracts/relay-caller.md`, "A connection change in the relay's memory" ("at most one connection change for a printer").

### 2b. One model (the H2S)

- "As built, only one printer is known to it: the H2S." `delivery/README.md`, opening paragraph, and "Which printers are supported" (built: support the H2S only, pair command warns without refusing for another model).
- The design is "designed around the one printer the owner has, the H2S with high-flow nozzles and an AMS." `docs/specs/2026-12-03-printer-after-first-prints-design.md`, "What it is for"; "Not in this design": "A printer other than the owner's."
- The pair offer carries `printer_model` such as `H2S`. `contracts/connector-relay.md`, `POST /printer/connector/pair`; `contracts/relay-caller.md`, paired-printer record.
- The name of an unannounced printer is worked from the serial number's first three characters ("093" for the H2S); the table is believed for every other model. `docs/orchestration/printer/h2s-messages.md`, "Now" table, row "The printer's name"; `docs/research/2026-12-05-bambu-printer-messages.md`, section 9.
- The relay's tables (`printer_reading.py`, `faults.py`, scenarios) are seen only on the H2S; each row marked believed until a calibration run. `docs/orchestration/printer/h2s-messages.md`, opening; `CLAUDE.md`, "Gotchas".
- Fault tables are kept for seven models, taken from Orca by serial prefix (093 H2S, 094, 239, 22E, 20P, 26A, 31B). `delivery/README.md`, "Which printers are supported"; research section 9.
- "The H2S has no AMS yet sends `tray_now` '0'" and the loaded source read from `snow`: written for the H2S; the research says other models use `tray_now` or `vt_tray`. `docs/research/2026-12-05-bambu-printer-messages.md`, "Where the sources contradicted the relay", rows `_loaded`, `SNOW_NOTHING`, `_external`.
- `_external` takes `vir_slot[0]`: fine on the H2S; "On the H2D the two entries are 255 and 254 ... Left: the H2D is not supported." Same table.
- Plate and bed: every slice is for the Textured PEI Plate, and the start command names it. Plan row "The build plate a slice is for".

### 2c. One nozzle

- Every plate is sliced for the 0.6 mm High Flow nozzle; the owner decided on Thu 2026-12-03 that everything is built around that one printer; "a printer with a standard nozzle is refused every send." `docs/specs/2026-12-03-printer-after-first-prints-design.md`, "The nozzle"; `delivery/README.md`, "Not built", item "Profiles for a printer with a standard nozzle".
- The sliced file's `needs` carry `nozzle_diameter_mm` and `nozzle_flow`; the relay compares them with the printer's reported nozzle. `contracts/relay-caller.md`, `PlateNeeds`; sliced-file summary.
- The four PETG configuration profiles are on 0.6 mm process profiles; the 0.4 mm forms are to be made. A warning for a filament whose vendor advises another nozzle (G-Flex PETG) belongs with that work. `docs/plans/penguin-slicer-plan.md`, row "Nozzle options..." (on Mon 2026-12-14 the owner said slicing for another nozzle is planned soon).
- Two-nozzle models (H2D, H2D Pro, H2C) report `extruder.info[0/1]`: not supported. Research table; `docs/research/2026-12-05-bambu-printer-messages.md`, "What differs by model".

### 2d. A fixed list of filaments, and one filament per file

- A sliced file lists exactly one filament (seen Sat 2026-12-05); `docs/guides/printer-after-first-prints-review-guide.md`, "What the build rests on", row 7.
- Filament source choice: the printer's sources are the external spool and AMS slots; materials compared by name only (PETG and PETG-CF differ); the printer's filament profile id never warns (profiles of one material are taken as interchangeable, owner's decision). `delivery/README.md`, "Built: files, the nozzle and the filament source".
- A table of filament profile names in the relay (`FILAMENT_PROFILE_NAMES`, a copy of the sliced-file contract's table). `contracts/relay-caller.md`, "Making the relay".
- G-Flex PETG has no entry in the printer's own list; its slot must be set to some other PETG entry on the screen; nothing is built to tell it apart; user must check the preselected spool at every send. `delivery/README.md` (same section); plan row on preselection.
- The printer's AMS kinds: only the units the tables name (AMS 2 Pro seen; AMS HT, second unit believed; AMS Lite and AMS 3 are listed in the research only). `docs/orchestration/printer/h2s-messages.md`; research table row "AMS kinds".
- A start names `ams_mapping` `[unit * 4 + slot]` and `use_ams` true; seen for unit 0 slot 0 only. `docs/orchestration/printer/h2s-messages.md`, "What it shows of readings that were believed".
- Group-defined filament labels: not built (plan row).

### 2e. How a printer is added today (connector's own prompts)

Source for this subsection: `docs/guides/how-to-pair-a-printer.md`, "At the computer running the printer connector"; `delivery/README.md`, "What the administrator does, once" and "Pairing".

- At the printer, on its own screen: switch on LAN-only mode and Developer Mode; note the access code and address (Settings, then LAN Only) and the serial number (Settings, then Device and Serial Number).
- At the connector's computer: install `uv` (0.8.14 or later); download `connector.py` from `<PenguinSlicer's address>/connector.py` (no sign-in; the file carries the address); run `uv run connector.py pair` (Windows) or `./connector.py pair` (macOS, Linux).
- The `pair` command: listens five seconds for printers announcing themselves and lists them to choose by number; if none, asks for the printer's address (and checks it can reach it), then asks for the serial number; then asks for the access code; connects, waits up to twenty seconds for the first status document; on failure runs the connection check and says the first thing wrong, saving nothing. On success shows the pairing code (eight symbols in two groups of four, such as `B6MQ-DN77`). Option `pair --fresh` starts afresh (after unpairing on the page).
- The command `run` starts the connector and leaves it running; it offers the code every six seconds. `status` runs the connection check without disturbing it.
- The three commands are the whole interface: `pair`, `run`, `status`. `docs/guides/printer-connector.md`, "Before you start".
- Then a user types the code in the printer details of the page ("Pairing code", "Pair"). Any signed-in user of the group may. A second code for a group that already has a printer is refused ("This group already has a printer paired, Shop H2S. Unpair ..."). `docs/guides/how-to-pair-a-printer.md`, "In PenguinSlicer".
- What a connector with a typed address learns: no name or model unless the printer announced itself. PenguinSlicer then calls it "Bambu Lab printer" (the later design asks the printer its model at each connection and names the printer "Bambu Lab H2S" from the serial prefix). `docs/guides/how-to-pair-a-printer.md`, after "Start the printer connector"; `docs/specs/2026-12-07-printer-unreachable-design.md`, "How a printer is named".
- The connector's settings file, beside `connector.py` in a folder named `printer-connector`, holds the printer's access code as plain text; the guide says not to put the folder in a synced cloud directory. `docs/guides/how-to-pair-a-printer.md`, step 2; `delivery/README.md`, table of what the connector keeps.
- What the page can change after pairing: only the access code and the IP address of the paired printer ("Change the access code", "Change the IP address"), through the relay's connection change, held 10 minutes in memory, never in the state bucket, never logged. Not the serial number, not the printer itself. `docs/specs/2026-12-07-printer-unreachable-design.md`, "Changing the access code or the IP address from the page"; `contracts/relay-caller.md`, "The call for a connection change".
- There is no way to name a printer, choose among printers or add a second printer on the page. Plan row "Several printers for a group".

### 2f. How pairing works (mechanics, for a pair-only connector)

Source: `delivery/README.md`, "Pairing" and "How a group and a connector are paired"; `contracts/connector-relay.md`, `POST /printer/connector/pair`; `contracts/relay-caller.md`, "The paired-printer record".

- The connector makes a pairing code (forty random bits, easily misread letters left out) and a connector id (`d` plus sixteen hex digits, kept for good). It offers the code, id, printer name and printer model to the relay every six seconds. The relay remembers offers in memory only (10 offers a minute per address, 60 a minute for the relay; an offer stays 90 s after the last repeat and 15 minutes after the first).
- A user types the code; the relay writes the paired-printer record (connector id, printer name and model, who paired, a hash of the code); the connector's next offer is answered with its token, signed with the relay's secret key; the hash is removed and the code is dead. A record whose token is not collected in 15 minutes is removed. All requests after use the token as a bearer; the token names the connector and the group.
- The connector offers `printer_name` and `printer_model` at pairing and reports `printer {model, name, serial}` in every sync. The relay never asks the connector for the printer's serial before pairing; the serial is only in the sync body. `contracts/connector-relay.md`, sync table.
- A pair-only connector (the owner's plan b) would need: a connector that pairs without learning a printer, a sync that tells the relay "no printer yet", and a way for the page to give the connector a printer's serial, address and access code. Today the nearest thing is the connection change, which carries `access_code` and `address` only for an already-known serial (`"printer": <serial>`), results `not_this_printer` otherwise. Not designed; the plan row says only that it "needs ... a way to name a printer before it has ever connected".
- Access code safety already in the contract: the access code never reaches the server except in a connection change for at most 10 minutes; the connector replaces it in all it passes on; the log withholds any field named `access_code` but a change's result word. `CLAUDE.md`, "Gotchas"; `contracts/connector-relay.md`, row "The access code in the connector".
- Serial check: before any access code is sent on either port, the connector reads the serial in the certificate and goes on only for the paired printer's. This is an existing guard against sending the code to a second printer. `delivery/README.md` (the "Serial check on every connection" paragraph); `docs/specs/2026-12-07-printer-unreachable-design.md`.
- Unpair is refused while a print is going (`delivery.unpair_while_printing`). `contracts/relay-caller.md`, "The calls for a page's requests".

## 3. Known bugs and rough edges from real use, and whether recorded as fixed

Source: `docs/orchestration/printer/records/2026-12-05-first-prints-at-the-h2s.md`, tables "What was done at the printer" and "What the printer taught, and what was changed", unless another is named. Pull request numbers are the record's.

Sat 2026-12-05 first prints:

- Home network addresses change, and development is a trusted network: fixed same day (PR 112; `connector.py` handed out at the address it is asked at in development; a hosted front server always writes its own `https` address).
- The H2S sends its whole report, about 7 kB, about once a second (14 kB as sent): fixed (PR 114; the connector leaves out a message equal to the last of its kind apart from temperatures and signal, passes one at least every 60 s).
- Supports on by default: fixed (PR 115).
- After leaving a wide full screen the Layout step showed empty space: fixed (PR 116).
- The Send step had many styles, a stranded card, and buried the last print's result: changed (PR 117); the owner called it "better than before and good enough for now, with revisions to come". Open in the sense of expected revisions.
- Stop from the page refused by the H2S (`FAIL`, `ERROR COMMAND`) in the library's plain form; the page learned only 40 s later; a stop at the screen called an "end while waiting"; a fault with no sentence; "camera is dirty" meaning something on the plate: fixed (PR 118; Orca's form of the stop at QoS 1, the answer read at once, a stop at the screen read as such, words for a fault with no description, a note under the camera fault). Orca's form seen to stop a print at layer 71 of 74 at 14:21 (PR 120 recorded it).
- The main state reads running through six minutes of preparation; no heating stage; figures withheld while the percent was 0; the external spool misread with no AMS; the printer named only "Bambu Lab printer": fixed (PR 119; stage classes, "Preparing" for "Heating", figures from the first preparing stage, loaded spool from the extruder's `snow`, model from the serial's first characters believed).
- Suites failed their time bounds when other suites ran: fixed at cause (PR 122; no test passes or fails by duration).
- The scenario tool would not run without the printer's access code: fixed (PR 121).
- The connector's restart during a print: the relay missed it for one second; the connector found its own print and went on watching it. Seen, no fix needed.
- The front server's restart during a paused print: the delivery job was restored, the page signed in again, the connector silent four seconds. Seen, no fix needed.

Standing and not fixed (same record, "What is left"):

- A standing "The front door is open." and a health code with no description (0500-0200-0003-000A) before and through every print: open whether the page should show them.
- "The printer has not identified this spool" shown for a hand-set spool: open (words).
- Reading heating from temperatures, merging reports of delta-only printers, model kept in the pairing record: not built by decision that day (the third later built, section 1e).

Sun 2026-12-13 AMS print (`docs/orchestration/printer/h2s-messages.md`, "The first print from the AMS"):

- A file sliced for Generic PETG printed from a slot set to PolyLite PETG with no prompt: not a bug; recorded; the profile never warns by owner's decision.
- The printer unloads the slot during the last layer, so nothing is loaded after a print: recorded; consequence is the G-Flex preselection issue, not fixed (plan row on preselection, "Neither built").
- One report during loading read nothing loaded for a second while loading: recorded, no fix needed.
- The front door's health report appears from five seconds after the start and goes a second before FINISH, with no pause: recorded.
- The G-Flex PETG preselection can pick the wrong spool: workaround (set the slot to another PETG entry; user checks each send); the log's `sends` report shows how often. `delivery/README.md`, "Built: files, the nozzle and the filament source"; `CLAUDE.md`, "Deploying and reading production".

Earlier real-use findings, Thu 2026-12-03 (`docs/orchestration/printer/first-setup-at-the-h2s.md`, not read in full):

- The status after a start showed the previous print's layer and time (fixed as "only this print's figures"); macOS refused the connector the local network until allowed (the connection check now says so); first printed files left on the printer (removal built and seen Sat 2026-12-05).

Records of Sun 2026-11-29 to Mon 2026-11-30 (against the simulated printer; `docs/orchestration/printer/records/printer-closing-leftovers.md`): items 1 to 4 and 6 to 12, 14, 16 fixed; items 5 and the three look targets not fixed (section 1g).

## 4. Printer models other than the H2S

Source for all: `docs/research/2026-12-05-bambu-printer-messages.md`, table "What differs by model" and "What remains unknown", unless named. Marks [src] (Orca or library source), [claim] (community statement), [seen] (on the H2S only) are the research's.

- No other model has been run. The plan's row "Other Bambu Lab models" says "every reading is seen only on [the H2S]", and lists the work for a model-independent reading. `docs/plans/penguin-slicer-plan.md`, Known future work. Printers at users' homes are described as the chance to try other models: each "is a calibration run" (row "Several printers for a group...").
- Whole report versus deltas: the H2S sends the whole report every time (`msg` 0, about 1.2 s apart, [seen]); P1 and A1 send deltas (`msg` 1) [claim]; P2S, X2D, A2L, H3C and P3C unknown. A model-independent reader must merge every report (objects key by key, lists of units and slots by `id`, `msg` 0 as a reset). Not built; the connector merges `print.ams` object by object. `docs/orchestration/printer/records/2026-12-05-first-prints-at-the-h2s.md`, "Not built, by decision that day".
- Idle stage: -1 on the H2S [seen] and X1 [claim]; 255 on the P1 and A1 [claim]. The relay treats both as no stage (`NO_STAGE`), 255 believed. `docs/orchestration/printer/h2s-messages.md`, "Now" table.
- Stage table: one shared table, with stages 36 to 77 and 82 added believed; 65 is P2S-only; 59 to 62 and 64 H2C; 63 H2S and H2D; 82 H3C. Same research.
- Temperatures: flat fields (X1, P1, A1); flat and packed on the H2S; packed on newer [claim].
- Nozzle: plain `nozzle_type` on X1, P1, A1; plain code plus `device.nozzle.info` on the H2 family [seen]; nested on newer [claim]. The H2S reports `HH01` (hardened steel, high flow); another H2S reported `HS01` standard flow [claim].
- Two-nozzle models (H2D, H2D Pro, H2C) and X2D [claim]: `extruder.info[0/1]`; not supported.
- External spool: `vt_tray` on X1, P1 (id 254), A1 [claim]; `vir_slot[]` on the H2 family (255 only on the H2S [seen]; 255 and 254 on the H2D [claim]); 247 to 253 for rack slots on the H3C [claim].
- Loaded source: `ams.tray_now` on X1, P1, A1; on the H2 family `device.extruder.info[].snow` and `tray_now` is misleading [seen]; the relay reads `snow` first. The X1C sends 0xFF for "no tray" [claim], which the relay would read as unit 0 slot 255 (`SNOW_NOTHING` left).
- AMS kinds: AMS, AMS 2 Pro, AMS HT on X1 and P1 [claim]; AMS Lite on the A1 and A1 mini; AMS 3H/3P and AMS Lite mixed on newer [src, claim]. An AMS HT slot's presence is read from `tray_exist_bits` from bit 16, believed (changed from `ams_exist_bits`).
- Print URL and storage: X1 `file:///sdcard/...`; P1 and A1 need an SD card (`ftp_folder` `sdcard/`) [src]; P2S `ftp:///...`, no SD needed [src, claim]; H2 `ftp:///...`, internal or USB stick, `cache/` [claim]. Where the connector uploads and which folders it lists, and the file name form the printer takes: seen for the H2S only (`/data/Metadata/plate_1.gcode` while printing; `250 Delete operation successful`).
- File removal: FTPS DELE on port 990, user `bblp`, password the access code; "same, assumed" for every other model.
- Signing of commands: needed from firmware thresholds [claim] (X1 from 01.08.50.32, P1 from 01.08.02.00, A1 from 01.05.00.00, P2S "always", H2D from 01.01.00.00, newer "always"); the H2S in developer mode needs none [seen] (bit `0x20000000` of `fun` clear, believed to mean no signature). A model that needs signed commands cannot be driven by the connector as built.
- Stop, pause and resume messages: the same for every model [src]. The stop in Orca's form was seen to work on the H2S only.
- Model names: Orca ids (H2S `O1S`, H2D `O1D`, H2D Pro `O1E`, H2C `O1C`/`O1C2`, A1 `N2S`, A1 mini `N1`, P1P `C11`, P1S `C12`, P2S `N7`, X1C `BL-P001`, X1 `BL-P002`, X1E `C13`, X2D `N6`, A2L `N9`). The H2S report carried no `printer_type`; the model comes from `get_version` `product_name` (believed, not seen to answer) or a serial prefix table (believed: 093 H2S, 094 H2D, 00M X1C, 00W X1, 03W X1E, 01S P1P, 01P P1S, 030 A1 mini, 039 A1 [claim]). The mapping is "in no source read" for the official version. Unknown whether the H2S answers `get_version` (open case in section 1b).
- Fault tables: kept for seven serial prefixes taken from Orca at tag `v2.5.3` (093 H2S, 094, 239, 22E, 20P, 26A, 31B); the mapping from prefix to model is in no source read. `delivery/README.md`, "Which printers are supported"; research sections 9 and 4.
- LAN Only Mode and Developer Mode: named only for the H2S. The pairing page and delivery guide say the H2S is expected to refuse prints from other software in any other mode (believed). No document says whether other models have Developer Mode, or whether their LAN-only requirement is the same. Cost of LAN-only mode (Bambu cloud and telephone app go away) is stated on the page; the full cost "is not yet known". `docs/guides/how-to-pair-a-printer.md`, "At the printer", step 1; `delivery/README.md`, "The printer's required mode".
- Which screens hold the access code, address and serial: seen on the H2S (Settings, LAN Only; Settings, Device and Serial Number); other models' screens are not described.
- Behaviours listed as unknown for other models in the research: what `stg_cur` is when idle on the P1 and A1; whether they send deltas with current firmware ("Only a calibration run on those printers can say").
- For other models the pair command, when it learns the model from an announcement, says so and pairs; for a typed address it cannot warn. `delivery/README.md`, "Which printers are supported". Users of an unsupported printer "would see sends refused because its state is not understood, or prints reported wrongly".
- Printer adapters for other makers' printers: separate new design (plan row; first-hardware-test notes in the notes repo, not read).

## Conflicts and open questions

- "Never run on Windows" and "nothing is hosted yet" persist in `delivery/README.md` (opening and "Never done"), `docs/guides/how-to-pair-a-printer.md` ("What has not been tried") and `docs/plans/penguin-slicer-plan.md` (Phase 5 "Risks"), but `docs/orchestration/printer/records/2026-12-05-first-prints-at-the-h2s.md` records a Windows connector paired and printing on Sat 2026-12-05, and `h2s-messages.md` reads a hosted log on Sun 2026-12-13. Treated here as stale text; the Windows checklist items that remain are in 1d.
- `docs/printer-review-guide.md` (Sun 2026-11-29) lists as open: printed files left on the printer (built, seen Sat 2026-12-05), the session walk's Setups A to C (superseded by `session-at-the-h2s.md`), a `record` command (removed), the "daemon" name (renamed "connector"). Not reported as open.
- "Which printers are supported" is built as "H2S only, warn without refusing" in `delivery/README.md`; it also says the pair command can only warn when the model is announced. After Tue 2026-12-08 the connector asks the printer its model at each connection (believed, never seen at the H2S); whether that makes the warning work for a typed address is not stated.
- A pair-only connector with all printer setup on the web (plan b) conflicts with: the access code being typed at the connector and kept in its settings; the printer's serial and model being read at pair time; `connection_change` being defined only for an already-known serial; the paired-printer record keyed by group. None of the documents read designs this. The connection-change path (`printer` id, serial in the answer, results `not_this_printer`, access code held 10 minutes in memory) is the closest existing mechanism.
- Several printers on one connector: contracts take one `state`, one `printer_report`, one `watching` print and one printer object per sync; no document describes a list. The relay's printer `id` and the call parameter `printer` suggest the page's contract (not in my sources, `contracts/wizard-front-server.md`) may already name a printer; not checked.
- The plan's rows "More than one printer for a group" and "One printer connector serving several printers" and "Several printers for a group, some reachable only some of the time" overlap (the second is said to go with the third). Whether they are one piece of work is for the owner.
- Whether the first answer after a delivery job's deadline and the empty-plate refresh bug (1g) are still present: no later record found in the files read; `delivery/README-details.md` mentions the deadline item, not read.
- The Cloudflare challenge question is closed only by a phase 3 trial outside the listed sources (1h).

## Not read

- `docs/orchestration/printer/seam-front-relay.md`, `seam-wizard-front-printer.md`, `changes-to-reviewed-guides.md`: seams between components, checked against the contract-gaps file which lists them closed; not needed for the four questions.
- `docs/orchestration/printer/first-setup-at-the-h2s.md`: only grepped for open items (Thu 2026-12-03 findings, superseded by the Sat 2026-12-05 record).
- All of `docs/orchestration/printer/records/` except `2026-12-05-first-prints-at-the-h2s.md` and `printer-closing-leftovers.md`: records of Sat 2026-11-28 to Mon 2026-11-30 builds against the simulated printer, their open items gathered by the closing-leftovers record and `docs/printer-review-guide.md`.
- `docs/printer-review-guide.md` (1,145 lines): read Part 2 and parts of Part 4; Parts 1, 3 and 5 skipped (an early review, Sun 2026-11-29, mostly overtaken).
- `docs/specs/2026-12-03-printer-after-first-prints-design.md`: read "What it is for", pairing, sending, the nozzle, "What is not yet seen from the H2S" and "Not in this design"; the rest (stopping, files, security, adversarial review) skipped.
- `docs/specs/2026-12-07-printer-unreachable-design.md`: read the naming, the case table, the page-change section and the differences; the text of each case skipped. The reference (`2026-12-07-printer-unreachable-reference.md`) was not in scope.
- `docs/specs/2026-12-07-last-print-and-printer-state-design.md`: not read; its open items taken from the session checklist and the plan.
- `delivery/README.md` (2,850 lines): read the head, administrator and pairing sections, the "Built", "Not built", "undecided" and "waiting for a measurement" sections; the security, telemetry, simulated printer and limits sections were grepped only. No `README-details.md` was read. The README files under `delivery/simulator/scenarios/` and `delivery/connector/tests/fixtures/tools/` were not read.
- `contracts/connector-relay.md` and `contracts/relay-caller.md`: read the opening, the sync, pairing, record, connection-change and outage sections; telemetry (lines 274 to 420), the start and ack routes, the connector's code as served and "The last print's ending" (relay-caller from line 787) skipped.
- `docs/plans/penguin-slicer-plan.md`: read "Where things stand" for the 2026-12-08 builds, Phase 5, and "Known future work"; other phases skipped.
- `contracts/wizard-front-server.md` (the page's printer requests) is outside the listed sources and was not read.
