# PenguinSlicer: notes for agents

Read [README.md](README.md) first: five components, each its own project, depending only
on [contracts/](contracts/README.md), but for the front server, which runs printer
delivery's relay in its own process as [the relay and its caller](contracts/relay-caller.md)
says.

## Working here

- The repository is `6238/PenguinSlicer` on GitHub. Every change reaches `main` through a
  pull request from a branch; never commit or push to `main` directly.
- Start from [the plan](docs/plans/penguin-slicer-plan.md): the terms, the standing
  requirements, where each component stands and the phases of work. Then
  [the architecture](docs/architecture.md): what runs where when hosted, where state
  lives, restarts and deploys, security and the log. The owner's review guides, linked from
  [README.md](README.md), say what each phase left open; phase 3's is
  [the guide for the owner's review of phase 3](docs/phase-3-review-guide.md).
- **There is one backlog:** the plan's section
  [Known future work](docs/plans/penguin-slicer-plan.md#known-future-work). Every idea,
  deferred change or feature the owner asks to have recorded goes there as an entry, with why
  it waits or what it needs, and nowhere else; another document that mentions such work
  links to its entry.
- **Before changing a component, read its `README-details.md`.** A component's `README.md`
  is its guide, written for the person who decides: a product manager and an engineering
  manager at once, who must be able to tell from it whether the component is being built
  correctly. It holds the architectural decisions, the user-interface decisions and the
  requirements, functional and non-functional, with the approach to each hard part, the
  performance and security requirements and each key limit in plain words with its
  figure. It is prose, in plain words, with no line limit, and free of code-level names:
  no make targets, route paths, setting or constant names, error codes, function or class
  names, file paths inside the code or test names. `README-details.md` beside it is the
  builder's document and holds those names, with every figure, rule, error code and
  required test; a detail marked *proposed* there is the builder's to settle while
  building, and is never a name or a shape that passes between components, which the
  contracts fix. In a component that has code, the details file says which of its text is
  true of the code as built. In the slice service's and printer delivery's, that is
  everything outside the section "To be built"; when you build an item of "To be built",
  move its text into the body. In the wizard's and the front server's, which hold the
  design of every phase in their body, it is the sections their opening paragraph names
  as built, the rest being design, with the work of each phase listed under "By phase";
  when you build an item of "By phase", say so there and add its sections to the opening
  paragraph's list. Either way, update the `README.md` to match. Never let the two files
  disagree.
- The project is deployed continuously: a deploy at any moment must interrupt no user.
  Treat a restart at any moment as normal in every design and change (the plan's
  standing requirement "Deploys").
- [docs/specs/2026-11-25-hosted-architecture-design.md](docs/specs/2026-11-25-hosted-architecture-design.md)
  is the record of the design the owner approved on Thu 2026-11-26. It is not edited. A
  change to something decided there is made in the living documents, in a pull request
  whose description names the decision it changes;
  [the map of its decisions](docs/orchestration/hosted-architecture/decision-map.md)
  says where each one lives.
- Specs, plans, research, the mockup and the build records live under `docs/`
  (`docs/plans/`, `docs/research/`, `docs/mockups/`, `docs/handoffs/`,
  `docs/orchestration/`).
- **The contracts** are in [contracts/](contracts/README.md), one file each, with
  examples in `contracts/examples/`:
  [the part set](contracts/part-set.md),
  [the wizard and the front server](contracts/wizard-front-server.md),
  [the configuration](contracts/configuration.md),
  [the table of settings](contracts/settings-table.md),
  [the plate configuration](contracts/plate-configuration.md),
  [the sliced file](contracts/sliced-file.md),
  [the slice service's HTTP interface](contracts/slice-http-interface.md),
  [Claude and PenguinSlicer](contracts/claude.md),
  [the front server and the plate engine](contracts/plate-engine.md),
  [the relay and its caller](contracts/relay-caller.md) (phase 5),
  [the connector and the relay](contracts/connector-relay.md) (phase 5),
  [the Onshape integration and the front server](contracts/onshape-front-server.md) (phase 4),
  [the error report](contracts/error-report.md),
  [the progress report](contracts/progress-report.md) and
  [Sentry's kinds and attributes](contracts/sentry-events.md). Each describes the code as built
  unless it says otherwise; a shape fixed and not yet built is written under a heading
  "To be built" in its contract, with its example under `contracts/examples/to-be-built/`
  ([Shapes not yet built](contracts/README.md#shapes-not-yet-built)). Five scripts beside
  them, standard library only, hold the components to the contracts:
  `python3 contracts/scripts/check_user_words.py` checks the error report's words (the
  service's two sentences for a failure of the service, no word of the inside of the
  service in any other sentence a user reads, none of the printer connector's names of
  before its rename, no retired phrase such as "ask an administrator" and no contraction);
  `python3 contracts/scripts/check_to_be_built.py` holds the examples
  not yet built to their rules; `python3 contracts/scripts/check_no_old_name.py` fails when
  the printer connector's name of before its rename is in any tracked file's text or name,
  but the dated records under `docs/`, the words tests and Python's thread flag;
  `python3 contracts/scripts/make_nesting_plates.py --check` checks the shared plates of
  nested parts that hold the wizard's and the slice service's placement checks in
  agreement (without `--check` it writes them); and
  `python3 contracts/scripts/make_settings_bounds.py --check` checks the shared values of
  every setting of the real table at its bounds, with the contract's verdict on each, which
  hold the wizard's reading of what a user types and the slice service's check of the
  overrides in agreement (without `--check` it writes them; run it again when the table
  changes). The fast suites run all five, the whole-repository checks `check_to_be_built.py`
  and `check_no_old_name.py` in the front server's (`front/tests/test_words.py`) and
  `onshape/`'s alone;
  `check_user_words.py`, `check_to_be_built.py` and `check_no_old_name.py` also have a
  `--self-test` that plants the faults each must find. A sixth,
  `python3 contracts/scripts/check_docs.py [--only <id> …]`, is **the documentation check**: it
  holds the documentation sources under `docs/user/` to the product (words, quoted sentences,
  bold names, links and anchors, every published address, coverage of codes, cases, states,
  standings and screens, figures, the glossary's first uses, the reading order, the help texts'
  budgets, the pictures' scene); the front server's fast suite runs it whole, its
  `--self-test` and `docs/user/render.py --check`, which fails a rendered page or the help texts'
  module edited by hand (`front/tests/test_docs_check.py`), and it imports its word lists from
  `check_user_words.py`, never copying them
  ([docs/user/README.md](docs/user/README.md#the-documentation-check)).
- **A document that quotes sentences a user reads** (a spec, a guide, a mockup) is written
  to two rules its brief names outright, linking [Rules](contracts/error-report.md#rules)
  of the error report's contract: the printer connector's computer is never placed by its
  distance from the printer ("beside", "next to", "near", "by", "at" the printers), only
  by being on the same network as the printer; and "plate" is not the user's word for the
  user's work. Whoever reviews the document checks every quoted sentence against both, since
  no check reads a document's quoted sentences.
- **The screens carry no text that is always shown to explain or advise.** A line is on the screen
  only for a state, for a consequence the user cannot see, or when it is needed; an error may
  say more. Advice belongs in the user documentation (`docs/user/`).
- **PenguinSlicer does not put its own judgement in place of the user's:** for example, no code judges
  whether a camera picture is good enough to let a user answer a printer's warning.
- **The wizard looks like the mockup.**
  [docs/mockups/print-wizard](docs/mockups/print-wizard/index.html), at version 8, is the
  reference for the look and is kept; it is never edited and never thrown away. The
  wizard matches its layout, elements, order, colours and wording at each width,
  taking over its style sheets where that is the cheap way. Type and spacing follow
  `wizard/src/css/type.css` since Tue 2026-12-22, by the owner's request. Its scripts were faked, so
  the wizard's behaviour is built from [its guide](wizard/README.md); for the Layout and
  Preview steps, where the guide and the mockup are silent, Orca's behaviour is the
  model.
- **Reading Orca's source.** An implementer may read Orca's source to understand its
  algorithms and methods, and never copies its code: Orca is AGPL and PenguinSlicer is
  MIT, and the licence covers the code as written, not the idea behind it. The table of
  settings is taken from Orca's source each time an Orca version is integrated, so taking
  a new Orca version needs that version's source as well as its release.
- Each component is its own `uv` project. Run its commands with `make -C <component> ...`.
  The wizard is plain JavaScript: its `uv` project holds its build and its browser tests,
  and its fast suite runs on Node's own test runner, with no npm package
  ([The project and its tools](wizard/README-details.md#the-project-and-its-tools)). How
  the three phase 2 components are started together on one machine is
  [Running phase 2 on one machine](front/README-details.md#running-phase-2-on-one-machine),
  and the connector and the simulated printer beside them
  [The printer on one machine](front/README-details.md#the-printer-on-one-machine-phase-5-against-the-simulated-printer).

| Component | Fast suite | Other targets |
|---|---|---|
| `slice/` (of [G-Flex PETG as a filament](docs/plans/2026-12-14-g-flex-petg-filament-plan.md), built Mon 2026-12-14: own filament profiles in the profile catalog and the G-Flex filament profile, the built-in default's third filament; never printed yet; and of [Sentry](docs/specs/2026-12-15-sentry-design.md), built Wed 2026-12-16, its test error and line sent to the real Sentry and read back that day ([the calibration record](docs/orchestration/sentry/records/2026-12-16-calibration.md)): its own sender `penguin_slice/sentry.py` (the gate, passing only the contract's attributes; the records `sentry/sent.json` and `sentry/running.json` in its work folder; its excepthooks, the failure at start and the restart without a stop; its day's share and line ceilings; the kind of each code from `errors.SERVICE_CODES`), the slice job's start, progress (every `PENGUIN_SLICE_SENTRY_PROGRESS_S`, 5 s, handed to the pool by `web.create_app`) and finish lines with `stage_s`, `failed_stage`, `exit_code`, `signal`, `orca_sentence`, `memory_share` and `time_share`, and `python -m penguin_slice sentry-test`; and of stage 1 of [the plan before other Onshape groups](docs/plans/2026-12-17-before-other-groups-plan.md), built and shipped Thu 2026-12-17: the profile catalog of every single-nozzle Bambu Lab printer type in grouped files with `index.json` (9 printer types, 57 printer types and nozzles, 233 catalog filaments and G-Flex's own, 150 sets of Orca print settings; the two-nozzle models skipped), the offered list (`offered.json`), the table of layers (`layers-table.json`), `nozzle_flow` and `printer_model`, the stored table of settings in format 2 with filament settings and their classification (format 1 served from the kept copy `table-format-1.json`), the routes `POST /catalog/entries`, `GET /catalog/offered`, `GET /filament-values` and `POST /profiles/check`, a plate configuration's `filament_overrides` checked and built into the slice job's own filament profile, the check of a profile's changes with `printer_limits`, and the three new codes; tried with the real Orca: the one-off slice of all 57 printer types and nozzles ([its record](docs/orchestration/catalog/records/2026-12-17-one-off-slice.md)), every built-in default profile's G-code equal to `main`'s but for the lines naming profiles (G-Flex PETG's summary now names "Generic PETG", the filament id PMPE20 unchanged), filament changes reaching the G-code, and every built-in default profile refused on the H2S's 0.8 mm nozzle (supports on, Orca's -51); the start with the whole catalog measured on this machine at about 0.3 s and 79 MB, believed at Railway until the stage 1 deploy's load lines; every other printer type's prints believed; and [the start-up slice](slice/README-details.md#the-start-up-slice), built Thu 2026-12-17 after that day's release crashed on its first real slice, shipped that day: `serve` slices one built-in plate through a slice job's own code (`start_slice.py`, on one of the pool's places by `JobPool.run_beside`, 60 s at most) before `GET /health` answers `200`, answering `503` with `state` and `reason` until then and for good after a failure, whose line `slice_service_start_failed` (`what` `start_slice`) carries Orca's reason to the log and Sentry; `PENGUIN_SLICE_START_SLICE` `0` turns it off, as the fast suite's `conftest.py` and the joined suite's stand-in Orca do; measured with the real Orca on an aarch64 Linux machine at about 0.2 s, healthy 0.5 s after launch; and of [Bed adhesion](docs/specs/2026-12-23-bed-adhesion-design.md), built Wed 2026-12-23: the placement check counts a raft's lift and room, `print_config.raft_lift_mm`, held equal to the page's by the shared plates; and of [Prusa printers](docs/specs/2026-12-29-prusa-printers-design.md), built Tue 2026-12-29: the Prusa MK3S+ 0.4 mm in the catalog with Generic PETG and G-Flex PETG, now 10 printer types and 58 printer types and nozzles, and `printer_file` `gcode` in its sliced files' summary; and of [Claude prints](docs/specs/2027-01-01-claude-prints-design.md), built Sat 2027-01-02, not yet shipped: a part's own `overrides` in the plate configuration, `for_one_part` in the table of settings, taken from Orca's `PrintConfig.hpp`, and the placement check by part) | `make -C slice test` (quiet; prints its seed) | `install` (runs `sync`, the environment, and `install-orca`, the pinned Orca), `test-orca-locked [TESTS=<path relative to slice/>]` (the real-Orca suite under the real-Orca lock, `/var/tmp/penguin-locks/real-orca.lock`, bounded in time and memory, reaching nothing; the only way an agent runs the real Orca in the slice service), `catalog-calibration` (the one-off slice of every printer type and nozzle, under the same lock; run when the catalog is built again), `test-parallel` (the same as `test`), `test-flakes RUNS=20`, `coverage`, `test-upstream` (real Orca Slicer; `test-orca` is the same), `upgrade-orca VERSION=x.y.z`, `orca-source` (the pinned Orca's source, for the table of settings), `settings-table`, `image` (the slice container's image, docker, the repository's root as context), `image-check` (runs the image's checks, docker; not in the fast suite; with no docker, as here, the same checks run in the deployed slice container from `railway ssh`, [The slice container's checks](slice/README-details.md#the-slice-containers-checks)), `previous-release` (copies the HTTP interface's examples for the fast suite's test of the previous release) |
| `delivery/` (built, the front server running its relay, joined against the simulated printer and unproven at the H2S; of [printer delivery after the first prints](docs/plans/2026-12-04-printer-after-first-prints-plan.md), built whole, PR-1 to PR-15: the rename, the contracts, abilities (five then, eleven now, listed by both halves), the printer's messages passed on in telemetry into the front server's log folder with the connector's log file and no `record` command, any address with no redirect followed, an offer every six seconds, the connection check, the connector's screen with everything else in its log file and `note` reports, scenarios of whole messages cut from the log, the printers' fault tables taken from Orca, the connector passing on the printer's report and reading only its main state, the relay's table-driven reading of it (every row believed until a calibration run shows it, [what the H2S sends](docs/orchestration/printer/h2s-messages.md)), a delivery job being its group's, how a print ended, the print stop, printed files removed from the printer, the nozzle and the filament sources in the printer's status with a send refused for the nozzle, and the filament source chosen and started from; first used at the real H2S on Sat 2026-12-05, [the record of the first prints](docs/orchestration/printer/records/2026-12-05-first-prints-at-the-h2s.md), where "unproven at the H2S" in this table now means only what [the checklist](docs/guides/session-at-the-h2s.md) still lists as unseen: a print that fails by itself, a stop while the printer prepares or waits for a person, and of an AMS everything but a print from its first slot, seen Sun 2026-12-13 ([what the H2S sends](docs/orchestration/printer/h2s-messages.md#the-first-print-from-the-ams-read-on-sun-2026-12-13)): a print from another slot, a change of filament during a print, a slot run out, a tagged spool, an AMS HT, a print refused because its slot was emptied before the start; the command that prints the connectors still on the relay's previous key is the front server's; and [a printer that cannot be connected to](docs/plans/2026-12-08-printer-unreachable-plan.md), built Tue 2026-12-08 against fakes and the simulated printer, not yet seen at the H2S: the connector's probe of the network and its eight cases, the file of the last connection, the search of its own network and following the printer to a new IP address, the serial check before any access code is sent, the printer's model asked, a connection change taken from a sync answer, and the relay's outage, time of loss, printer object fields and the change held in memory only; every reading of a system's tools, of the certificate and of the model answer believed, [the session at the H2S](docs/guides/session-at-the-h2s.md#a-printer-that-cannot-be-connected-to); and [the last print's ending](docs/plans/2026-12-08-last-print-ending-plan.md), built Tue 2026-12-08 against fakes and four scenarios of the simulated printer (`stopped_then_idle` and `idle_prompt` written by hand, to be cut from the log), not yet seen at the H2S: an idle printer `free` whatever its last print did, the last ending by three rules (a delivery job, a print seen at the printer, the printer's word alone) with `fail_reason` read for an ending only, its exact, span or bound times, kept in the paired-printer record's `last_ending`, the printer notice after `printer_notice_after_s` in memory, and the lines `printer_ending` and `printer_notice`; a print that fails by itself never seen, [the session at the H2S](docs/guides/session-at-the-h2s.md#the-last-prints-ending-and-the-printers-state)); and of G-Flex PETG as a filament, built Mon 2026-12-14: the `send` line's six choice fields; and of [Sentry](docs/specs/2026-12-15-sentry-design.md), built Wed 2026-12-16, the relay's lines only (the relay sends nothing itself; the front server's sender routes them): `error_kind` beside every `code`, the exception fields `exception_class`, `exception_message` and `frames` on each line written from an exception, `delivery_progress` lines every 60 s while transferring and every 600 s while printing, `printer_messages_near_ceiling`, `values_in_hand()` and `last_tick_at`, and `errors.kind_of`; and of stage 2 of [the plan before other Onshape groups](docs/plans/2026-12-17-before-other-groups-plan.md), built Thu 2026-12-17 against fakes and the simulated printer, shipped Sat 2026-12-19: several printers (the relay's printer connector records and printer records in `printer_records.py`, keyed `(group, printer)`, 20 printer connectors, 10 printers, 5 additions waiting, ended records kept 24 hours; pairing a printer connector with `pairing`, `kept` and `earlier_removed`; additions checked by the connector off its sync loop; renames, removals, `forget` and `assign`; the upgrade of the paired-printer record at `start()` and its removal at the end of the overlap; a connector without `several_printers` given no job, its printer the case `connector_needs_restart`; the connector's settings file as `[[printers]]` with one writer, `run.lock`, `pair` asking nothing), the three values (`printer_values.py`, `values_wait_s` 15 s, held only while they pass), the day's ceiling per printer with `printer_messages_day`, other Bambu Lab models (`model_families.py`: the family table with each cell's mark, the standings, the refusals and the signed-commands warning at Send, `printer_model_not_yet_seen`; the readings and fault tables keyed by model, the X1, P1 and A1 fault tables not fetched), and one reading for every model in the connector (the merge in `printer_report.py`, the gate on whole reports, the report before a start, the start as the connector's own message, the notes for a believed model); the printer connector as released (`delivery/tests/previous_connector/`, main's 6f717fb5) run against the new relay: it keeps its token and its printer and needs only a restart; every model's every cell but the H2S's believed; and of [the printer's camera](docs/specs/2026-12-22-printer-camera-design.md), built Wed 2026-12-23 against the simulated printer (`--camera`), its reader and light seen working at the H2S that day, and pictures taken with the page's button inside Onshape showing about the back two thirds of the build plate: the ability `camera_picture`, the relay's `camera_pictures.py` (`Relay.pictures`, pictures in memory only, `can_take` for the picture offered beside a warning, which no answer waits for) and the connector's `camera_reader.rs`, `chamber_light.rs` and `camera_pictures.rs`, their believed values in few places; and of [Prusa printers](docs/specs/2026-12-29-prusa-printers-design.md), built Tue 2026-12-29 against the simulated PrusaLink (`simulator/prusalink.py`): the abilities `prusa_link` (the MK3S+) and `prusa_models` ([seven more models](docs/specs/2026-12-29-prusa-filaments-and-models-models.md)) in the relay and the connector, [A Prusa printer](delivery/README-details.md#a-prusa-printer)) | `make -C delivery test` (builds the connector's test build and runs it; needs `cargo` and `released-connector` once in each checkout) | `install`, `released-connector COMMIT=3717e64c` and then `COMMIT=4be4975b` (the connector as released, built from git into `delivery/.released/` for the test of it against the relay of now; needs `cargo` with the Rust of `delivery/connector-rust/rust-toolchain.toml`, 1.100.1), `test-parallel`, `test-repeat`, `slowest`, `coverage`, `test-properties`, `fault-tables` (takes the printers' fault tables from Orca's repository at the tag in `relay/pyproject.toml` over HTTPS; commit what it writes), `printer-messages LOG=<folder>` (a summary of the printer messages in a log folder, by connector, key path and hour), `scenario-from-log LOG= CONNECTOR= FROM= TO= OUT= [SERIAL=]` (a stretch of one connector's printer messages as a scenario of the simulated printer), `previous-connector COMMIT=` (copies the connector's package at a commit into `delivery/tests/previous_connector/`, the printer connector as released, for the test of it against the new relay) |
| `wizard/` (phase 2 built but for the previous release's page against the new front server, which waits for a second release: its project, build, trials, geometry, retrying, the panel as a whole, who the user is and the configuration, the browser's storage, the worker's part pictures, the Parts step, the Layout step, the Settings step with advanced settings, the Preview step's submitting, following and failures, the layer preview with the result around it, a sliced plate that expires, the Send step with Download, coming back, reloading for a new version and the reports about itself; and of phase 5, every item but the paired printer's name on the Layout step's figures line (not built): the printer-status icon and its details, pairing, Send, the print card, the last-print note and coming back to the Send step, joined with the real front server and relay against the simulated printer and unproven at the H2S; and of phase 3, built and joined with the real front server and a stand-in for Onshape: signing in by the page's own trip, a page back from a failed trip, Sign out (no trip while leaving), the wizard's mark, and the measurement of progress through the hosts; and of phase 4, built against the fake front servers and the fake Onshape's page, joined on one machine and first used in real Onshape on Sun 2026-12-06: the page in Onshape's panel beside the tab's, the trip by Connect with its small window and a blocked window, no Sign out there, the loop guard, the panel's headers, the page id as the reports' `page`, the Parts step's prompt with picks arriving as rows and merging, a failed pick's notification, a page opened without a document, the page's lines, and the build taking `onshape/src/`; and of a printer that cannot be connected to, built Tue 2026-12-08 against the fake front servers and joined with the real front server, relay and printer connector against the simulated printer: each case's text and steps, Not connected on the icon, the Send step's four lines, the troubleshooting details, the followed printer's notice, the fields to change the access code or the IP address kept in the tab's memory only, and the links to the documentation page on the printer connector; and of [the last print's ending](docs/plans/2026-12-08-last-print-ending-plan.md), built Tue 2026-12-08 against the fake front servers and joined with the real front server and relay against the simulated printer, not yet seen at the H2S: the icon never reading Failed (a `failed` from a front server of before read as Free), the badge on the glyph while an ending is news (12 hours on the page's clock, `NEWS_WINDOW_H`) and not seen, seen kept per browser in the storage's `seen_endings`, the printer details' lines of the last ending, the plate-clear line led by a fresh ending, the printer notice in amber with Send on, the honest time forms (exact, span, bound) on every surface and on the sender's card and note, the page's lines `last_ending_badge_shown` and `last_ending_seen`, and no flicker of the badge during a deploy; its new screens in `look-printer`; and of G-Flex PETG as a filament, built Mon 2026-12-14: the page's line `source_chosen`; and of stage 1 of [the plan before other Onshape groups](docs/plans/2026-12-17-before-other-groups-plan.md), built Thu 2026-12-17 against the fake front servers, its browser suite run on the merged branch, shipped that day: the page reads `GET /api/configuration?shape=new`, the table's format 2 and the catalog entries, works each profile out for the H2S's 0.6 mm High Flow nozzle (`DEFAULT_TARGET`, the only target in stage 1) with `process` from the table of layers and the profile's Layers, sends `nozzle_flow`, `filament_overrides`, `config_filament_id` and `config_profile_id`, keeps the ids in the stored plate, lists filaments by name, starts a new plate on PETG · Structural by the built-in default's ids, ignores or quietly retries an answer in format 1 or older than one heard, reads again at a step's move, a menu's opening (at most once a second) and the tab's return, and says "The parts now use …"; and of its stage 2, built Thu 2026-12-17 against the fake front servers and joined with the real front server, relay and printer connector against the simulated printer, its browser suite run on the merged branch, shipped Sat 2026-12-19: the gear `#config-open` and the configuration area (`src/config/`: the band, list and menu, one form at a time with its guard, the save with its identifier and three conflict messages, For download and its task) with the Printers section (`src/config/printers/`: the rows, a printer's screen with its three values fetched once and its nozzles, a printer connector's screen, Add a printer connector, Add a printer with its addition id resent for 600 s, removals); the printers list from `GET /api/printers` (`printer.js`, the printer's status following the plate's target printer, `GET /api/printer` read only from a front server of before); the plate's target and nozzle chosen (`plate-target.js`), the Settings step's Printer, Nozzle, Filament and Profile with the check through `POST /api/profiles/check`, the summary's third line, the Layout step's line of figures and the centre move; the Send step's printer choice (`send-choice.js`, `sending.js`: the four outcomes with Go back, the nozzle's lines, a change to a printer type lacking the nozzle chosen held with Change settings); the printer-status icon for several printers (`several-printers.js`); the page lines `printer_chosen`, `catalog_lost_shown` and `printer_type_none` through `reports.pageLine`; and of its stage 3, built Sun 2026-12-20 against the fake front servers and the fake host, the History joined with the real front server, its browser suite run on the merged branch, shipped Sun 2026-12-20: the sections registered by `src/config/stage-3.js` with the provider `registerEach`, `host.groups`, the keeping back `host.back(…, {keep: true})`, `configuration.reload()`, a form's `buttonOff()` and a `held` conflict; a filament's section and Add a filament (`src/config/filaments/`); a profile's screen, its advanced settings with a field for each flow, Add a profile and Remove this profile (`src/config/profiles/`, the rows of advanced settings lifted into `src/panel/setting-rows.js`); the History with Download, Put back and Put back from a file (`src/config/history/`) and the page line `config_file_chosen`; advanced settings' tabs, the Filament tab and Save as profile (`src/panel/advanced-settings.js`, `save-as-profile.js`), `filament_overrides` sent only when not empty and a profile the Onshape group added that holds a lost setting refused as `wizard.plate_not_ready`; the waiting configuration (`waitsForSlice`, `takesWaiting`, `sliceRunning`) with the line and Slice again on the Preview and Send steps, and `filament_overrides_flows`; the navigation test over every configuration screen of the three stages and the walk `tests_browser/test_stage3_walk.py`; the file chooser and Download inside real Onshape's panel believed, the page line `config_history_downloaded` recording each Download's press; and its review's fixes, Sun 2026-12-20: a filament setting the table lacks held at a value of the built-in default is not lost (`heldByBuiltIn` over `src/config/built-in-held.js`), the High Flow line only for this Onshape group's High Flow nozzles, typed names through `src/panel/typed-names.js`, What it changes named apart (`changeName`); and of [the user documentation](docs/plans/2026-12-21-documentation-plan.md), built Mon 2026-12-21, not yet shipped: the help icon in the header, advanced settings and the configuration area (`#screen-help-open`, `#adv-screen-help-open`, `#cfg-screen-help-open`) and the help overlay `#screen-help` (`src/help/screen-help-overlay.js`, `screen-help-choice.js`, `css/screen-help.css`; the store's `configScreen` and `screenHelpOpen`, the reload waiting while it is open, Tab wrapped by the overlay itself), the nineteen help texts of `src/help/screen-help-texts.js`, written only by `docs/user/render.py`, the help lines `screen_help_opened` and `screen_help_link_followed` through `reports.screenHelpLine` on their own budget (`SCREEN_HELP_LINES_PER_MIN`, 4) and family, every link to a documentation page in `src/docs-links.js` (`DOCS_LINKS`, `FAMILY_LINKS`, whole `/docs/...` literals the renderer reads into `docs/user/published.json`), and the pictures command `docs-pictures` with its scene `tests_browser/docs_scene.py`; the help overlay and its new tab first used inside real Onshape's panel on Tue 2026-12-22, the help lines and `docs_page` with `from` `help` in the log; and of [the printer's camera](docs/specs/2026-12-22-printer-camera-design.md), built Wed 2026-12-23: Show the camera in the printer details and on the Send step (`src/camera.js`, `src/picture-decoding.js`, `src/panel/camera-view.js`), the picture decoded by the browser's own `VideoDecoder`, and the page's line `camera_picture_not_shown`; and of [Bed adhesion](docs/specs/2026-12-23-bed-adhesion-design.md), built Wed 2026-12-23: the quick change `adhesion` over `brim_type` and `raft_layers` (`src/bed-adhesion.js`, `setAdhesion`), the raft lift and 8 mm between rafts on the Layout step; no raft printed yet; and of [Prusa printers](docs/specs/2026-12-29-prusa-printers-design.md), built Tue 2026-12-29: `src/printer-kind.js` holds what differs by kind; and of [choosing a printer](docs/specs/2027-01-01-printer-choice-design.md), built Fri 2027-01-01 ([its plan](docs/plans/2027-01-01-printer-choice-plan.md)): the printers of every configuration in one menu, the printer chosen deciding the configuration in use, the configuration area's own menu of configurations (`src/config/view.js`), and a printer connector moved with its printers; the page half in `src/configurations.js`, the front server's in `last_printer.py` and `groups_again.py`; and of [the import from Bambu Studio or Orca Slicer](docs/specs/2027-01-01-slicer-import-design.md), built Fri 2027-01-01, `src/config/slicer-import/`; and of [the build plate](docs/specs/2027-01-01-build-plate-design.md), built Fri 2027-01-01: the Build plate menu (`src/build-plate.js`), its word `build_plate` carried by the slice service (`build_plates.py`), the relay and both printer connectors (the ability `build_plate`); only Textured PEI ever printed on; and of [Claude prints](docs/specs/2027-01-01-claude-prints-design.md), built Sat 2027-01-02, not yet shipped: the plate engine `engine/` with its tools, the Claude screen `src/config/claude/`, a part's own changes in `src/settings.js`, which no screen sets, and "with Claude" beside a name) | `make -C wizard test` (runs `check-node`, `test-page`, the page's tests on Node, and `test-tools`, the tools' tests in pytest) | `install` (runs `check-node`, `sync` and `install-browser`), `test-browser`, `build` (writes `wizard/dist/`), `docs-pictures [CHECK=1] [ONLY="<name> …"]` (the documentation's pictures of `docs/user/pictures.json`, taken in Chromium against the fake front server with a scene of made-up data, each picture's text checked, written only when it shows something else (`same_picture`: more than 16 pixels with a channel more than `PIXEL_TOLERANCE`, 8, apart); `CHECK=1` into a scratch folder, naming those pictures and writing nothing in the checkout; needs `DISPLAY=:99`; about a minute for 45 pictures), `look` (the panel's pictures beside the mockup's), `look-parts` (the kept parts' pictures), `look-parts-step` (the Parts step's pictures beside the mockup's), `look-layout-step` (the Layout step's), `look-settings-step` (the Settings step's and advanced settings' pictures beside the mockup's), `look-preview-step` (the slicing card's and the failures' pictures beside the mockup's; broken, as is `look-final-fixes`: each stops before its last picture, cause not found, [the closing record](docs/orchestration/printer/records/printer-closing-leftovers.md#targets-missed)), `look-result-send` (the result's, the expired message's and the Send step's pictures beside the mockup's), `look-printer` (the printer-status icon's and the printer details' pictures beside the mockup's), `look-pairing-send` (the Send step with a printer, pairing and unpairing, beside the mockup's), `look-print-card` (the print card after Send in each stage, and the screens the mockup never drew), `look-final-fixes` (the screens the final review's fixes changed, beside the mockup's nearest), `look-panel-feedback` (the Parts step's, the Settings step's and advanced settings' screens the owner's phase 2 review changed), `look-panel-2` (the slicing card, the sizes, a failure of the service and the Send step with no printer paired, as the same review changed them), `look-invalidation` (the screens item 22's review changed: a part waited for on the Preview step, the Send tab held after a slice that ended out of date, the configuration read again on the Send step), `look-final-slice` (two Preview failures and an instance beside the plate in the words "print the rest later", as the final review's round 1 changed them), `look-wizard-r1` (the Layout step's status line at the top and messages under the view, and the Parts step's red message kept in sight, as the same round changed them), `look-wizard-r2` (a slice still waiting when the slice service stops, without the line that it began again, and the Layout step after one of two too-close parts was removed, as round 2 changed them), `look-wizard-r3` (the Layout step with a tab held, the panel line drawn over the top of the step, as round 3 changed it), `look-layout-selection` (the Layout step's selection colour, one and several selected, a selected instance breaking a rule, and a lay carried to every instance of a part, items 29 and 30), `look-configuration` (each configuration screen at 320 and 640 px beside the mockup's of before other groups, each unit's list in `tests_browser/look_configuration_<unit>.py`), `look-printer-choice` (the Settings step, the Send step's printer choice and lines, and the icon and its details for several printers, beside the mockup's nearest; `look-settings-step` and `look-panel-feedback` still choose the filament as a list box and are believed broken), `measure-layout` (the Layout view's frame rate at 150 instances), `measure-preview` (the layer preview's figures and test renders on the first trial's plates), `measure-progress-hosted BASE=` (whether progress reaches the page unheld through Cloudflare and Railway; by hand against the hosted address, with a signed-in cookie in `PENGUINSLICER_COOKIE`, never by a suite), `offered-faces` (the poses the slice service's real-Orca suite slices), `trials` (runs `trials-preview` and `trials-geometry`), `trials-parts`, `trials-serve` |
| `onshape/` (the Onshape integration's browser half, built for phase 4 and joined on one machine against a fake Onshape, first used in real Onshape on Sun 2026-12-06: the panel context, the messages with Onshape's page, picks sent one at a time, the page's lines, the trip by Connect and the two small scripts in `src/open/`, which the wizard's build writes to `wizard/dist/open/`; the fake Onshape's page in `fake/`, static files any file server serves, never built into the wizard; plain JavaScript, no npm package, [its guide](onshape/README.md)) | `make -C onshape test` (Node's own test runner through a quiet reporter, then the contracts' five check scripts) | none: the wizard's build takes `src/`, and the wizard's browser tests and the joined suite serve `fake/` |
| `front/` (phase 2 built but for the tests that run the previous release's page and the previous slice service against the new front server, which wait for a second release: the project, the buckets' folder form, the rules for every request, the log's writer, the development identity and the cookie, the pages, the current group's check, the configuration, the table of settings, the user key, uploading a part, submitting a plate configuration, following every slice job to its stored sliced file, asking about a slice job, progress streams, the sliced file and its details, the two-hour rule with its sweep, collecting at start, the log's gathering of the slice service's lines, the page's reports about itself and the tests across the whole; and of phase 5, against a stand-in relay only, items 1 to 9 of its details' list: the stand-in, the store for the relay's records, the relay's keys and its start and stop, routing the connector's requests, the page's printer requests, the description and SHA-256 with the send's checks, the sliced file's second rule, delivery jobs' progress streams, and the relay's lines and the connectors' telemetry in the log; and item 10, printer delivery's real relay joined, which the command now runs, built and tested against the simulated printer only, unproven at the H2S; and item 11, the command `python -m penguin_front previous-key-connectors` that prints the connectors still to be given a new token, with the development identity's warning on an address other than loopback; and of phase 3, built, joined on one machine and hosted since Sat 2026-12-05: signing in with Onshape against a stand-in for Onshape only (the approval page and token exchange at `cad.onshape.com`, seen working in PenguinCAM; the documented `oauth.onshape.com` by setting), signing out, the second cookie key, the defences against requests from other sites (hosted only), the development identity's refusal when hosted, the limit on failed sign-ins, the stated reduced form without the owner's values, the R2 form of the buckets against a fake of R2, `GET /health` and the report of the joints `GET /health/joints`, the client's address from Railway's `X-Real-IP` (never `CF-Connecting-IP`), finishing work in flight at a stop, the image `front/Dockerfile` (never built here: docker cannot run in the agent container), the command that reads the log bucket, the check after each deploy and the hosted measurements as commands; and of phase 4, every item of its details' list, built against the fake Onshape's interface, joined on one machine and first used in real Onshape on Sun 2026-12-06: `GET /` with `in=onshape` (the page id, `panel_page`, the Connect page), `GET /open/<file>` (a hosted front server does not start without the two small scripts), the small window's trip, the framing rule for Onshape's hosts, a different person, renewing the tokens, `POST /api/onshape/parts` with every refusal and its lines, `POST /api/onshape/lines` with its four limits, the log's report `panel`, the fake Onshape's interface, and the deploy check's `onshape` step; and item 19 of phase 5, a printer that cannot be connected to: `POST /api/printer/connection-change` with its checks, the page's line `printer_case_shown`, and the log writing a change's result word under the name `access_code`; and of the last print's ending, built Tue 2026-12-08: the printer object's `last_ending` and `printer_notice` passed through as the relay gives them, and the page's lines `last_ending_badge_shown` and `last_ending_seen` with their `ending_id` and `ended`; and of G-Flex PETG as a filament, built Mon 2026-12-14: the log's report `sends` and the page's line `source_chosen`; and of [Sentry](docs/specs/2026-12-15-sentry-design.md), built Wed 2026-12-16, its test error and line sent to the real Sentry and read back that day ([the calibration record](docs/orchestration/sentry/records/2026-12-16-calibration.md)): the sender `penguin_front/sentry.py` for itself, the relay, the page and the connectors (the gate, passing every field it does not drop; the record `sentry/sent.json` in the state bucket; the routing from `Log.write_as`, never from `Log.gather`; titles, fingerprints and the incident id; the excepthooks; `python -m penguin_front sentry-test`), the restart without a stop (`stopped_at` and `stops_marked` in the newest front server's record), the lost slice job with its mark `sliced/sentry/lost/<job>.json`, the accepted line `slice_accepted` with the profile's name, sign-in failing, the failure check every minute with the joints report's `failing` (the relay's rounds judged late only), slow-request and summary lines, early warnings, the sweep's run lines, the log's reports `errors` and `near-limit` retired for `--incident` and `--code`, and `GET /favicon.ico` and `GET /robots.txt`; and of stage 1 of [the plan before other Onshape groups](docs/plans/2026-12-17-before-other-groups-plan.md), built Thu 2026-12-17 against the fake slice service and joined with the real one, shipped that day: the configuration's format 2 (the built-in default `default_configuration_2.json`, an Onshape group's differences under `config-2/<group>.json`, the merge, rules 7 to 12), `GET /api/configuration?shape=new` with the conversion of a format 1 document written once `if_absent` (`config/<group>.json` never written again; its result held to format 2's rules, its one line `configuration_converted_left_out` written only when it left an entry out), the save `PUT /api/configuration` with `save`, `put_back` and `from_file`, `POST /api/configuration/file-preview`, `POST /api/profiles/check`, the history under `config-history/<group>/` (newest 100) with its three routes, the pass-throughs `GET /api/settings-table?format=2`, `POST /api/catalog/entries`, `GET /api/catalog/offered` and `GET /api/filament-values`, the slice job's line with the configuration's ids, names and Layers, the line `kept_route_request` and the log's reports `kept-routes` and `sends` naming the filament and profile, and `python -m penguin_front profile-to-default`; the first conversion in production unproven; and of its stage 2, built Thu 2026-12-17 against the stand-in relay and joined with printer delivery's real relay, shipped Sat 2026-12-19: `GET /api/printers` (`?slice=`), `POST /api/printer/connectors`, `PATCH` and `DELETE /api/printer/connectors/<id>`, `POST /api/printer/printers`, `PATCH` and `DELETE /api/printer/printers/<id>`, `GET /api/printer/printers/<id>/values` (`no-store`), each body of another shape `400 front.bad_request` before the relay is called; the send's `printer`; `GET /api/printer` kept and counted by the report `kept-routes`; `POST` and `DELETE /api/printer/pairing` answering `404 front.no_such_request`; the log's withholding of `serial`, of a `values` object and of every typed value in any line of its request's thread (`log.withholding`, Sentry's `holding`), and the connector's telemetry printed only for `relaying.PRINTED_CONNECTOR_EVENTS`; `history_writer` as the relay's `history`; `PlateNeeds.printer_model` from the summary; the test of the models list against `MODEL_FAMILIES`; and of its stage 3, built Sun 2026-12-20, shipped that day: the page lines `config_file_chosen` and `config_history_downloaded` (a Download's press, with the entry's id; `GET /api/configuration/history/<entry>/file` itself writes no line), notes sending nothing to Sentry, and a date alone taken in `from_file.at`, as the file of PenguinSlicer's own entry carries it; and of [the user documentation](docs/plans/2026-12-21-documentation-plan.md), built Mon 2026-12-21, not yet shipped: the documentation site, `penguin_front/docs.py` serving the rendered `docs_pages/` read once per process (`GET /docs`, `/docs/`, `/docs/<page>` and `/docs/assets/<name>.<hash>.<ext>`, the page policy `docs.CSP`, `no-cache` with an ETag and `304`, an asset only under its 12-character SHA-256 prefix of this release with a year's cache, the missing page with `docs_not_found`, `docs_page` with `from`, both held to 600 an hour with `docs_lines_dropped`), `guides.py` as the four permanent redirects of `/guides/<guide>`, their rows in the code as well as in `docs/user/redirects.json` and held equal by a test, since the hosted image holds only `front/`; `front/scripts/render_guide.py`, `guide_pages/`, `test_guides.py` and `test_guide_models.py` removed (their tests in `test_docs.py`, with each page's recorded inputs held to its sources); the help lines on their own limits (40 a page and 200 a user an hour); and the deploy check's step `docs`; and of [Claude prints](docs/specs/2027-01-01-claude-prints-design.md), built Sat 2027-01-02, not yet shipped, tested against the fake Claude `tests/claude_standin.py` and never met by the real one: the `claude_*.py` modules, `acting.py` and `camera_still.py` ([Claude](front/README-details.md#claude)); nobody is let in while `PENGUIN_CLAUDE_USERS` has no value) | `make -C front test` (quiet; prints its seed; runs the whole documentation check, its self-test and the render check in `docs/user/`'s environment, `tests/test_docs_check.py`, so it needs `make -C docs/user install` once) | `install`, `test-parallel`, `coverage`, `profile-to-default ARGS=` (writes a profile of an Onshape group's into the built-in default and its contract example), `onshape-calibration` (one real sign-in, recorded for the stand-in, on port 6238 with the app's identifier from `deploy/settings.toml` and its secret from `PENGUINSLICER_ONSHAPE_CLIENT_SECRET`); outside every suite, of phase 3: `test-r2` (the bucket interface's tests against a real, empty R2 bucket), `test-hosted URL= EXPECT= EXPECT_SLICE=` (the check after each deploy), `log ARGS=` (reads the log bucket), `image`, `image-check`, `image-check-local` (the front server's image) and `measure-hosted ARGS=` |
| `together/` (a smoke run of twenty-four tests, each for what only real processes show; of [Claude prints](docs/specs/2027-01-01-claude-prints-design.md), built Sat 2027-01-02, not yet shipped: `tests/test_claude_prints.py`, a design from the fake Claude to a finished print on the simulated printer across a restart of the front server, the plate engine run by `unhurried.engine_without_limits`; of [choosing a printer](docs/specs/2027-01-01-printer-choice-design.md), Fri 2027-01-01: the fourth test of `tests/test_browser_printer.py`, a printer connector moved to Only me that prints; of [Prusa printers](docs/specs/2026-12-29-prusa-printers-design.md), Tue 2026-12-29: `tests/test_browser_prusa.py`, a Prusa added on the page, sent to, followed and stopped, run only with `CONNECTOR`; of [the printer connector as one executable](delivery/connector-rust/README.md), Wed 2026-12-23: `make -C together test CONNECTOR=<the file of make -C delivery/connector-rust for-joined>` gives every printer test that connector, without its limits of time, and only then runs `tests/test_browser_prusa.py` and `tests/test_connector_executable.py`, the executable downloaded from the real front server, updated, paired and printing; of [the camera](docs/specs/2026-12-22-printer-camera-design.md), Wed 2026-12-23: the nineteenth, `tests/test_browser_camera.py` (marker `printer_camera`, `SimulatedPrinter(camera=True)`): the browser decodes the picture the real printer connector took from the simulated camera, the light on for it and off again; of [the user documentation](docs/plans/2026-12-21-documentation-plan.md), Mon 2026-12-21: the eighteenth, `tests/test_browser_docs.py`, on the shared servers: the built wizard's help link from the Parts step's help text opens a new tab on the real front server's documentation page, its page policy lets the stylesheet and both pictures load under their hashed names, and the front server prints `docs_page` with `from` `help`; of stage 3 of [the plan before other Onshape groups](docs/plans/2026-12-17-before-other-groups-plan.md), Sun 2026-12-20: the seventeenth, `tests/test_browser_history.py`, with servers of its own since it saves the Onshape group's configuration, which the shared walks read as the built-in default: a save from a filament's section, its entry in the real history list, its file downloaded under the name the History shows and put back through the real preview and the save with `from_file`; of stage 2 of [the plan before other Onshape groups](docs/plans/2026-12-17-before-other-groups-plan.md), Thu 2026-12-17: every printer test pairs a printer connector and adds the simulated printer (address `127.0.0.1:<mqtt>,<ftps>`, its own serial number by `SimulatedPrinter(serial=)`), the browser tests through the Printers section in Chromium with the scenario `nozzle_new_form`, and `tests/test_browser_printer.py`'s third test adds a second simulated printer from the page and sends to it while the first prints, with the serial number typed in no front server line or state bucket record and no access code in the log folder or on the connector's screen (its failures, with another printer test's, in about two runs of three were the page's: a plate set up while the newly added printer had not yet reported its nozzle kept the 0.2 mm nozzle preselected then, so Send stayed off; fixed Mon 2026-12-21 by a preselected nozzle following the printer's report, `wizard/src/plate-target.js`); the fifteenth, `tests/test_browser_printer_unreachable.py`: the simulated printer started again with another access code, its case shown on the real page through the real relay, and the code typed there reaching the real printer connector, with no access code in the log folder or on the connector's screen; the twelfth, phase 3's, `tests/test_browser_onshape_sign_in.py`: signing in with a stand-in for Onshape, Sign out and a refused trip in Chromium; the thirteenth, `tests/test_deploy_walk.py`: the deploy command's walk against a real front server in the reduced hosted form, the test identity's cookie made by the front server's own code; the fourteenth, phase 4's, `tests/test_browser_onshape_panel.py`: the wizard in Chromium inside the fake Onshape's page, Connect through a real small window, a click on a part to the Parts step, and the panel's story in the log folder with no secret; waiting on no real interval, [its README](together/README.md); phase 2, built: the front server and the slice service run together over HTTP, and the wizard's build driven in Chromium over them, with a walk of each with the real Orca; and of phase 5, built and joined against the simulated printer, unproven at the H2S: the front server running the real relay beside the real connector and the simulated printer, over HTTP, `tests/test_printer.py`, the connector's story in the front server's log folder with no secret, with the wizard in Chromium from pairing to a finished print, ending on the real relay's last ending as the page shows it (the finish's badge, the printer details' sentence and the badge gone once seen), and across a restart of the front server during a print, `tests/test_browser_printer.py`; the joined test of a connector of the previous version against the real front server was retired with the connector's rename, since the names on the wire changed with no old form kept and no version had been released, and old and new together are tested again with abilities, in printer delivery's suite and through the front server, a joined test against the real front server not being built ([the design of Thu 2026-12-03](docs/specs/2026-12-03-printer-after-first-prints-design.md), "Old and new together"); and of stage 1 of [the plan before other Onshape groups](docs/plans/2026-12-17-before-other-groups-plan.md), Thu 2026-12-17: the walks `tests/test_walk.py` and `tests/test_browser_walk.py` read the table in format 2, the configuration with `shape=new` and the catalog entries, and `test_walk.py` slices G-Flex PETG · Standard worked out as the page does, its summary's filament id PMPE20 and the front server's slice line naming the configuration's ids: what only the real front server and slice service together show, that they agree on the new routes) | `make -C together test-guard` (the Makefile's guard on `TESTS`, no server); the joined suite is `make -C together test` (runs `test-guard` and builds the wizard first; eighteen tests in 85.6 s on a machine shared with other work, Mon 2026-12-21, where two other runs that day failed the two printer walks of `test_browser_printer.py` for a fault of the page, a plate's nozzle chosen before the printer's first report, [the plan's entry](docs/plans/penguin-slicer-plan.md#a-plates-nozzle-chosen-before-the-printers-first-report); the ten slowest printed, and each test over its target of 10 s named at the end as a finding, not a failure) | `install`, `wizard-build`, `test-orca` (the three walks and the deploy command's walk with the real Orca; it takes the real-Orca lock itself) |
| `deploy/` (the hosting, built Sat 2026-12-05: `settings.toml`, every non-secret setting of the one hosted environment, the Railway project's `production`, and the folders each image is built from; `python -m penguin_deploy release --pr` (the only way to release, [its README](deploy/README.md#the-release-command)), `setup`, `deploy --commit`, `check`, `check-credentials`, `r2-calibration`, `walk` (the walk after every deploy, as the test identity, [its README](deploy/README.md#the-walk)), on Python's standard library, refusing every project, environment, service, bucket and DNS name but PenguinSlicer's (the zone and DNS names constants of the code); a value the owner makes that is absent leaves the front server in its stated reduced form; [the hosting guide](docs/guides/hosting.md); and of [Sentry](docs/specs/2026-12-15-sentry-design.md), built Wed 2026-12-16 and tried against the real Sentry that day, up to the calibration run's step 3 ([the calibration record](docs/orchestration/sentry/records/2026-12-16-calibration.md)): `[sentry]` with `org` and `host` left empty (found in `SENTRY_ORG`, `SENTRY_HOST` or what `SENTRY_AUTH_TOKEN` names) and `sentry_dsn` under each service, `setup` writing `PENGUIN_SENTRY_DSN` before `PENGUIN_SENTRY_REQUIRED` and the one off state, the deploy command's own run lines and failed-step error and the month's use at its end, and the Sentry commands, [its README](deploy/README.md#sentry); the deploy check it runs, the front server's, gained the step `docs` with the user documentation, Mon 2026-12-21) | `make -C deploy test` (random order, seed printed; stand-ins for Railway, Cloudflare and Sentry (`FakeSentry`) in `tests/fakes.py` and for the hosted front server in `tests/front_standin.py`, each behaviour marked SEEN or BELIEVED; `tests/conftest.py` keeps every test from the real Sentry) | `install`, `coverage`; outside every suite, reaching Railway, Cloudflare and the hosted address: `release PR= [ARGS=--dry-run]` (GitHub and Sentry too), `setup`, `deploy COMMIT=`, `check`, `check-credentials` (the owner's R2 credential tried), `r2-calibration` (an agent's run of the bucket tests on a throwaway bucket of its own), `walk`; reaching Sentry with `SENTRY_AUTH_TOKEN`: `sentry-setup [ARGS=--new-key]`, `sentry-repeating HOURS=`, `sentry-recent MIN=`, `sentry-logs MIN= [QUERY=]`, `runs HOURS=`, `requests HOURS=`, `failures HOURS=`, `sentry-usage`, `sentry-resolve ISSUE=`, `sentry-test MARK=`, `sentry-key-disable`, `sentry-key-enable`, `sentry-revoke-key KEY=` (also Railway), `sentry-calibration` (shapes only, read by a second agent before they are committed); reaching the containers through `railway ssh`: `sentry-hosted-test MARK=`, `sentry-workfolder-check` |
| `docs/user/` (not a component: the user documentation's sources and its renderer, built Mon 2026-12-21 with [its design](docs/specs/2026-12-21-documentation-design.md), shipped that day, [its README](docs/user/README.md): `pages/<page>.md`, the contents page, seven how-to pages and nineteen reference pages plus the missing-page page, and `help/<id>.md`, the nineteen help texts; `render.py` writes the pages into `front/src/penguin_front/docs_pages/` with `assets/docs.css` from the wizard's `type.css` (the type scale) and `panel.css` (the colours), every page carrying the site's navigation, its section list and its tables laid out by `render._lay_tables` (Tue 2026-12-22), and the help texts' module `wizard/src/help/screen-help-texts.js`, every output committed and nothing rendered at deploy; the shared data `order.json`, `redirects.json`, `published.json` (every address ever linked, only growing) and `pictures.json`; markdown-it-py 3.0.0 and mdit-py-plugins 0.4.0 pinned by `render.py` itself and taken from the system Python, which `install` makes visible) | `make -C docs/user test` (the renderer's and the export's tests, random order, seed printed; under a second) | `install`, `render` (writes only the outputs whose bytes changed), `render-check` (exits 1 naming each output that differs from its sources), `stub-pictures`, `export OUT=<folder>` (every page as plain files with `READING-ORDER.txt` and `help-texts.txt`, for a reader outside the checkout); the documentation check is `python3 contracts/scripts/check_docs.py [--only <id> …]` and the pictures `make -C wizard docs-pictures` |

## Limits at Railway and Cloudflare

PenguinSlicer is hosted in accounts it shares with things that are not PenguinSlicer's, and
the tokens an agent holds reach all of them. `RAILWAY_API_TOKEN` is the owner's account
token: it reaches every service of the Railway project "Popcorn Penguins", which belongs to
a co-lead of FRC Team 6238 and also runs the Popcorn Penguins' website, PenguinCAM,
qualscharts and VibeScout. The agents' Cloudflare token
(`POPCORNPENGUINS_CLOUDFLARE_API_TOKEN`) can edit every DNS record of the zone
`popcornpenguins.com` and every R2 bucket of the account. The owner's instruction about the
Railway project (Sat 2026-12-05): "just don't mess up one of the other services".

The commands in `deploy/` refuse every name but PenguinSlicer's own. The limits below hold
for everything done outside them too: the `railway` tool run by hand, a direct call to
either interface, a dashboard.

- **At Railway, in the Railway project "Popcorn Penguins", touch only the services
  `penguinslicer-front` and `penguinslicer-slice`, and only in the environment
  `production`.** Never the other services, nor their variables, volumes, domains or
  deployments; never the Railway project's own settings, members, shared variables or
  environments. Reading the list of services to find PenguinSlicer's two is fine. Name the
  service and the environment in every Railway command, never relying on a default. Leave
  the two services' empty entries in `staging` alone
  ([the hosting guide](docs/guides/hosting.md#the-two-empty-entries-in-staging)).
- **Spend Railway's requests sparingly:** 1,000 an hour for the token, shared with every
  other agent using it (the figure and the floor are under
  [Gotchas learned the hard way](#gotchas-learned-the-hard-way)).
- **In the owner's own Railway workspace, touch only a project named `penguinslicer-trial`,**
  made for a trial and deleted after it. None exists now.
- **In Cloudflare's zone `popcornpenguins.com`, touch only the two DNS records of the
  hosted address:** the CNAME `penguinslicer` and the TXT `_railway-verify.penguinslicer`.
  Never another record (the zone serves the Popcorn Penguins' website and other services),
  and never a zone setting: none has been changed for PenguinSlicer.
- **At Cloudflare R2, touch only buckets whose names begin `penguinslicer-`:**
  `penguinslicer-state`, `penguinslicer-log`, a trial's own bucket and the throwaway bucket
  the R2 calibration run makes and deletes. Never another bucket of the account, and never an
  account setting.
- When work seems to need anything beyond these limits, stop and ask the owner.

## Deploying and reading production

[The hosting guide](docs/guides/hosting.md) is the procedure; these are what a session needs
at hand.

- **Release:** `make -C deploy release PR=<number>`, run from a clean checkout of `main` once the
  change is reviewed and its suites passed. It is the only way to release: it reads GitHub's checks,
  merges, deploys and verifies ([the release command](deploy/README.md#the-release-command)). Never
  type those steps by hand, and never merge a pull request that should reach users any other way.
  - It needs Railway's tool on the path, `make -C front install` once, and every credential it
    names when one is missing. `ARGS=--dry-run` looks at everything and changes nothing.
  - It can take over an hour when GitHub has no Mac free: run it in the background and wait for its
    end, never with a time limit of your own.
  - When GitHub has no Mac free after a few tries, and everything else passed, it goes on without the new
    printer connector, and its last line says so. **Run the same command again later** to bring it out.
  - **A new printer connector reaches nobody until the owner signs it.** The release does not wait: its last
    line says `WAITS FOR A SIGNATURE`. Tell the owner, who runs
    [the signing script](deploy/README.md#signing-a-connector-version); an agent cannot sign, and never makes
    or holds the key.
  - Believe its last line alone: `release: ok ...`, or `release: STOPPED at <step>: ...`, which says
    where the release stands and what to do. Then run the same command again: it goes on from there.
  - `make -C deploy deploy COMMIT=<earlier commit> ARGS=--every-service` is for putting an earlier
    release back, and for the cases [the hosting guide](docs/guides/hosting.md) names.
- **The log** is `make -C front log ARGS="--since 30m"`, in Pacific time. It reads the log
  bucket, which runs a minute or two behind; for what happened in the last minutes read the
  service's own log at Railway (`railway logs -p <project id> -e production -s
  penguinslicer-front --since 5m --json`, the project id in `deploy/settings.toml`).
- **The regular look for errors.** At the start of a session, read the newest entry of
  [the ledger of looks](docs/error-looks.md): when its span ended more than a day ago (or
  there is none), say so to the owner in one line and offer to run
  [the regular look for errors](.claude/commands/error-look.md) (`/error-look`). Never start
  it unasked. It reads Sentry with the commands below for the span since the last look,
  resolves the issues whose fix has shipped, and reads `--report slicing` (whether slicing
  queued) from the log bucket.
- **Reading Sentry.** Both services send their errors and the lines of long work to the
  Sentry project `penguinslicer`; the log bucket still keeps every line whole. With
  `SENTRY_AUTH_TOKEN` in the shell: `make -C deploy sentry-repeating HOURS=24` (faults that
  keep happening, read first), `sentry-recent MIN=60` (issues with an error in the span, an
  open one with an error after the last deploy marked `reopened after deploy, not
  resolved`), `sentry-logs MIN=60 QUERY=kind:early_warning` (log lines; every line carries
  `kind`), `runs HOURS=24` (slice jobs, delivery jobs, sweeps and deploys by outcome),
  `sentry-usage` (the month's errors, of the 5,000 shared with the statbotics mirror) and
  `sentry-resolve ISSUE=<issue>`, which the agent who deploys a fix runs for its issue, since
  Sentry mails again only for a resolved issue (seen; an issue resolved within a couple of
  minutes of its error may never mail, so resolve a test's issue only after its mail came).
  An error's incident id finds its whole line:
  `make -C front log ARGS="--incident <id> --since 7d"`. `[sentry] org` and `host` are empty in
  `deploy/settings.toml` (the repository is public): the commands take them from
  `SENTRY_ORG` and `SENTRY_HOST`, else from what the token names, else by asking Sentry which
  one organisation the token can see (the owner's token is a user token, which names none:
  seen Wed 2026-12-16), and stop saying what is missing. The project was created and the
  deploy command's test error and line were sent and read back on Wed 2026-12-16, and the
  calibration run's step 3 sent and read back every sender's test error and line that day
  ([the record](docs/orchestration/sentry/records/2026-12-16-calibration.md),
  [the hosting guide's "Sentry"](docs/guides/hosting.md#sentry)). Sentry's month's use runs
  behind what it accepted: never wait on it or read it as current.
- **A page in Onshape's panel** is read by its story:
  `make -C front log ARGS="--report panel --since 2h"` (or `--folder <log folder>` for a
  folder on this machine) prints, for each page id, its lines of the front server's and of
  the page's in order, one line each, the calls to Onshape counted; `--event <name> --json`
  prints a line the story cuts. Never call real Onshape to find out: there is a yearly cap.
- **The sends to a printer** are read with `make -C front log ARGS="--report sends --since 7d"`:
  one line a send with the plate's filament profile, the place preselected, the place sent
  and whether it was changed ("choice not known" when the relay could not work it out), then
  the counts; places count from 0 (unit 0 slot 1 is the
  slot users call slot 2), and `--event send --json` prints the whole lines with the sources
  the printer reported ([the line of a send](contracts/relay-caller.md#the-line-of-a-send)).
- **Who runs which printer connector** is read with `make -C front log ARGS="--report connectors --since 7d"`:
  one line for each printer connector heard, with its code, its system and when it was last heard.
- **What Claude did for a user** is read with `make -C front log ARGS="--report claude --since 2h"`: the tool calls
  of each Claude connection in order, then the codes and sign-ins that made none. A design file that never
  arrived shows as `claude_file` `never_arrived`: that user's Claude may not reach the website yet.
- **The wizard's decisions run on the server too,** in the plate engine (`wizard/engine/`), for Claude's tools
  ([its details](wizard/README-details.md#the-plate-engine)). A file of `wizard/src/` that the engine loads
  touches no page element, and a sentence changed there changes what Claude is told.
- **The printer connector is one Rust program,** [delivery/connector-rust/](delivery/connector-rust/README.md). The tests of
  the relay and the connector together (`delivery/tests/`) run its test build as a process, in `make -C delivery test` and,
  on GitHub, in `delivery/connector-rust/scripts/harness.sh`.
- **Every reading of Onshape is a believed table:** the reader's rows and the units, kind,
  parts and definition readers in `front/src/penguin_front/pick_reading.py`, the export's
  values in `picks.py`, the fake's answers in `contracts/examples/onshape-interface/` and
  the messages in `onshape/src/onshape-panel.js`. A calibration run from the log changes a
  row and the fake's file together, never the code around them
  ([the front server's details, "Reading a page's story"](front/README-details.md#reading-a-pages-story)).
- **A value of the owner's that fails its check:** look at its shape before anything else,
  without printing it (its length, its character set, whether two values are equal). The
  first R2 credential stored was the variable's own name in both values.
- **The landing page** is `docs/user/landing/landing.html` (its words and its drawing) and
  `landing.css`, in the colours of www.popcornpenguins.com (the app and the documentation keep the app's); change them, run `make -C docs/user render` and commit both sources and outputs. The
  words of the documentation check do not apply to it: it may say "team". The bar across the landing
  page, the documentation and the app in a tab is one: its markup is the `nav.site-bar` of
  `wizard/src/index.html` and its style `wizard/src/css/site-bar.css`, and the renderer takes both.
- **A documentation page or a help text** (the documentation site,
  `https://penguinslicer.popcornpenguins.com/docs`, open to anyone, and the help overlay's
  texts) is written to [the writers' brief](docs/specs/2026-12-21-documentation-design-details.md#the-writers-brief),
  which carries the owner's writing prompt and the wording rules under
  [Rules](contracts/error-report.md#rules) of the error report's contract: say it as a support
  engineer would say it aloud, name who does what, say what was seen and not a guessed cause,
  one action a step saying where, a list of steps ending with what the reader sees when it
  worked, and only what is true as built, saying plainly where an unproven item touches what
  the reader does. Change it in `docs/user/pages/<page>.md` or `docs/user/help/<id>.md`, then
  `make -C docs/user render` and `python3 contracts/scripts/check_docs.py --only <id>`, and
  commit the source with every output the render changed; the front server's suite fails while
  a page differs from its sources or the check finds a fault, and the wizard's while the help
  texts' module differs from its sources. A deploy of the front server ships it, and the deploy
  check's step `docs` reads it. A page id or a linked anchor is never just renamed: it gets a
  row in `docs/user/redirects.json` ([docs/user/README.md](docs/user/README.md#changing-a-documentation-page-or-a-help-text)).
- **The documentation's pictures** are retaken with `DISPLAY=:99 make -C wizard docs-pictures`
  by the change that alters a pictured screen, and every picture by a change to the header,
  which every picture holds; then render the pages again, since each picture is a recorded
  input of the pages that show it. `make -C wizard docs-pictures CHECK=1` lists the pictures that
  differ without writing, and runs only in the agent container with the pinned Chromium; the
  review of a change that touches the wizard's screens runs it
  ([docs/user/README.md](docs/user/README.md#the-pictures)).
- **A guide for the owner** (`docs/guides/`: the hosting guide, setting up the Onshape panel, the
  session at the H2S and the review guides) is written to the same wording rules, as longer
  prose that also explains why a step matters where that helps the reader decide. It is no
  documentation page and nothing serves it; [how-to-pair-a-printer.md](docs/guides/how-to-pair-a-printer.md) stays only as
  a pointer to the documentation page, since pages of before link to it on GitHub.

## Terms

One name per thing, in code, documents and the sentences users read: the **user** is the
person using PenguinSlicer, and an **administrator** is whoever edits a configuration and pairs the printer, which is
every user of it
(never "student", "mentor" or "team" for either; FRC Team 6238, the Popcorn Penguins, is
named as such); a **configuration** holds filaments, profiles and printers, one for each of the
user's Onshape groups and the user's own, **Only me**; the configuration **in use** is that of the
chosen printer, the one **shown** is that of the configuration area; an **instance** is
one placement of a part on the plate (a part printed once has one instance); a **plate
configuration** is what to slice (the parts, where each instance sits, the profiles and
settings), a description, not work; a **slice job** is one plate configuration being
sliced by the slice service; the **wizard** is the code in the browser and the **front server** is everything
behind its address (never "the wizard's server side"); a **slice service process** is one running slice service,
holding its slice jobs in its memory (never called an "instance"); the **HTTP interface**
is the slice service's web routes;
a **Claude connection** is the link of one user's Claude account with PenguinSlicer, made with a **connection code**
told to Claude in a chat (never "pairing code", which is a printer connector's); the **plate engine** is the program that runs the wizard's
code on the server for Claude, and a **Claude plate** the plate it works on;
**PenguinSlicer** is the repository and the product. "Copy" means duplicating bytes or a
file, nothing else.

## The quality bar

- A test never sleeps to see whether something has happened: time passes through a fake
  clock that the test moves, and a test waits on an event, never on a duration.
- No test's length is set by a production timer. An interval a joined test would wait
  through (a component's poll, hold, offer, sync or step) is a setting of that component,
  given the way it already takes settings, with its default unchanged and a fast test of the
  setting; the joined suite sets it to a small fraction of a second
  ([together/README.md, "No real waits"](together/README.md#no-real-waits)). A short real
  wait here and there in the few tests that run real processes is fine.
- **No test's result depends on how fast the machine is,** or on anything the wall clock does. On a
  slow or busy machine a test is slow and passes; it never fails for that. Raising a limit or
  running a test again is no fix. What it asks of a test:
  - A wait is for an event that must come, with no limit of time: no `timeout=` on a wait, no
    deadline in a loop, no limit on a test or on a run.
  - Time the product measures is moved by the test (a fake clock), or is out of the test's way.
    Beside a joined test every limit of time of the components and of the page is taken out
    (`together/joined/unhurried.py`), since the parts' own suites hold each on a clock they move. A
    new limit in a component goes into its list.
  - Two processes in a race are put in order by the test: it holds one (`hold_end` of the
    simulated printer, a gate in a fake) until it has seen what the other must do first.
  - A test in which nothing can move any more is found by `test_support/slow_and_stuck.py`: for a
    minute added up, no thread of the test's processes ran or waited for a processor. A slow
    machine never looks like that. It ends the test and says what was waited for. An endless loop
    is found by the processor time it used, the one limit left, which a busy machine does not
    use up.
  - The machine's clock may step back while a test runs: lines and files are read in the order they
    were written, never sorted by a time in them.
  - `make -C front|slice|delivery test-late [TESTS=<files>]` runs a fast suite with its threads
    late on purpose: a test that reads something before it is done fails there at once.
  - A slow test is named at the end of the run (`SLOW: …`) and passes. It is a finding: confirm it
    on a quiet machine, and if it holds there, fix the slowness.
- A failure's reason is written when it happens (`test_support/failures_at_once.py`), so a run that
  is cut off keeps every reason it had found.
- A passing run prints under a hundred lines.
- Each behaviour is tested once, at the lowest level that can show it. The joined suite is
  a smoke run of what only real processes show (the real parts agree, start, and survive a
  stop or a restart); before adding a joined test, name what it shows that no fast test can,
  and otherwise write the fast test in the component that owns the behaviour.
- Code that talks over a network or depends on the order of events is tested with fakes
  that let the test put the events in an exact order.
- The fast suites use no real Orca, no real printer and no fixed ports, and must pass in
  any order, any number of times. A test that fails once is fixed at its cause, never
  retried or skipped.
- Every failure a caller can see is an error report
  ([contracts/error-report.md](contracts/error-report.md)) with a test that produces it on
  purpose. Every long job sends progress reports and can be stopped by the component
  that runs it; a slice job is never cancelled by hand (the plan's standing requirement
  "Cancellation").
- A change is checked once, as a finished whole before it merges, by someone who did not
  write it: the suites rerun in random order, the riskiest changed checks mutated by hand,
  and hostile inputs tried wherever the change reads something from outside. This is the
  review before integration that the build process already asks for, held to this
  standard. It is not a second review, and it is not done for each task.
- **One retry policy** (the plan's standing requirement "Retrying"): waits from 1 s growing by
  1.414 to 60 s, spread a tenth either way, at most 12 attempts a minute by one failing
  request, three tries of a request that spends a call to Onshape. Its figures live once per
  language: `wizard/src/page-constants.js`, `front/src/penguin_front/retrying.py` and
  `delivery/connector-rust/src/retrying.rs`; a new retry takes them from there.
  Below it, a loop guard at the page's three primitives that send (`wizard/src/loop-guard.js`)
  and at the front server's one call to Onshape (`retrying.LoopGuard`) stops any kind of call
  repeated past a ceiling far above honest use, writes `loop_guard_tripped` once a trip, and
  the log's report `panel` puts it first.
- One interface per component is the default, not a hard rule. The slice service has one,
  its HTTP interface. The wizard may exist both inside Onshape and as a page reached
  directly from a browser, and the Onshape integration (the component that makes
  PenguinSlicer work inside Onshape) may likewise have two homes.

## Gotchas learned the hard way

- **One real Orca at a time.** A slice can take 1 to 2 GB; never run the real-Orca suite
  in parallel workers. Across agents on one machine the real Orca runs only under the lock
  `/var/tmp/penguin-locks/real-orca.lock`, taken by `make -C slice test-orca-locked`,
  `make -C slice catalog-calibration` and `make -C together test-orca`. A second worktree
  gets Orca by linking its `slice/tools` to the main checkout's (Orca 2.4.2 and its four
  source files, `PrintConfig.hpp` among them; `orca-source/VERSION` holds 2.4.2 and the source's hash), never by
  `make -C slice install`, `install-orca` or `orca-source`, which reach GitHub.
- **A slice's event stream sends `: keep-alive` comments when Orca is quiet for a while,**
  which happens under load. A reader of the stream skips a line that begins with `:`; the
  real-Orca helper that read it as a report failed only on a busy machine.
- **Flask answers the first route registered for a path.** A route that a later module
  must answer differently is moved into that module, never registered twice (the slice
  service's `GET /settings-table` lives in `catalog_routes.py` for that reason).
- **Bound the memory of anything that might grow, on the right process.** Run pytest directly
  from the project's environment under a memory limit: a test that loops on a fake clock can grow
  to gigabytes. A limit placed on a wrapper such as `uv run` kills the wrapper and leaves pytest
  running. A test that hangs needs no limit of time (`test_support/slow_and_stuck.py`, "The quality
  bar").
- **A main thread that waits for a signal's handler never waits without a bound.** A signal
  arriving in the instant before an unbounded queue or lock wait blocks is taken by Python's
  C-level handler, but its Python handler runs only when the main thread runs Python again,
  so the wait can never end; it showed only on a busy machine. Wait in short bounded waits and
  wait again (`slice/src/penguin_slice/__main__.py`, `SIGNAL_CHECK_S`).
- **Chromium cannot start under an address-space limit** (`prlimit --as`, 4 GB): it dies on
  `SIGTRAP` at launch and leaves a core file in the working folder. A suite that drives a
  browser puts the limit on the servers it starts, not on pytest (`together/`,
  `JOINED_SERVER_AS_BYTES`).
- **Orca reports progress through its `--pipe` option**, one message per stage with a
  percentage. Its real reason for a failed slice is in `result.json` (`error_string`,
  `warning_message`), which must be read before the scratch folder is removed; the
  warnings it reported while slicing are only in its debug log (`--debug 3 --logfile`),
  and some reasons reach no file at all.
- **Orca's peak memory is a spike shorter than a tenth of a second.** Sampling current
  memory misses it; the kernel's high-water mark (`VmHWM`) does not. The kernel's
  `ru_maxrss` of a child counts the parent's memory at the fork, so it is not Orca's own.
- **Orca 2.5.x packs the Bambu profiles in `BBL.opc`,** which the profile catalog script
  cannot read yet. The pin stays at 2.4.2 until it can.
- **A running slice service is one slice service process.** Its slice jobs live in that
  process's memory; a client keeps talking to the process that accepted its slice job,
  and a server with several worker processes behind one address loses slice jobs.
- **A pairing across real processes takes up to six seconds by default.** The connector
  offers its code at once when `run` starts and then every six seconds; the code typed in
  between is collected only at the next offer. A joined test waits for the offer's line in the
  front server's log before it types the code, then for `token_collected`. The page's tab that
  paired asks the printer's status every second for up to thirty seconds, so its icon turns
  within a second of the connector's first report. The joined suite gives the connector
  `run --pairing-offer-seconds 0.2`; an idle connector offering that often meets the relay's
  ten offers a minute from one address within a second, so the run raises that count with the
  front server's `PENGUIN_RELAY_RATE_LIMITS`, as it does the relay's 120 syncs and 120 asks of
  the status a minute. A near-zero interval in a joined run needs every count a minute it
  drives past raised the same way, never a longer interval.
- **The connector's intervals are settings its help does not show.** Every person's connector
  runs at the defaults (an offer every six seconds, as the design says). `run` takes
  `--pairing-offer-seconds`, `--tick-seconds`, `--sync-taking-seconds`,
  `--sync-printing-seconds`, `--start-poll-seconds`, `--restart-jitter-seconds` and
  `--retry-seconds` for the suites only, which wait on no real time, and the outage's
  `--probe-seconds`, `--search-after-seconds`, `--search-every-seconds`,
  `--no-status-seconds`, `--last-connection-seconds`, `--port-seconds`,
  `--search-port-seconds` and `--address-try-seconds`; `--help` names none of them, and a
  fast test holds that. A new interval of the connector's is added the same way, never
  hard-coded.
- **The front server's log withholds every field named `access_code` or `serial`, at any
  depth, and a field `values` holding an object, but a connection change's or an addition's
  result word.** The relay's `connection_change` lines name each value by its name
  (`results: {"access_code": "rejected"}`), so `relaying.RESULT_WORDS` (with `already_added`,
  `not_accepting`, `not_added` and `removed`) and `null` are written as they are there; any
  other value is withheld. Only the joined suite showed it: the fast suites read the relay's
  lines before the front server's log writes them. A request that carries typed values (an
  addition, a connection change, the fetch of the three values) holds them for its thread
  (`log.withholding`, Sentry's `holding`), and every line that thread writes has each value
  of 4 characters or more (the relay's shortest access code) replaced in any text, a trace
  included. The connector's telemetry
  is printed only for `relaying.PRINTED_CONNECTOR_EVENTS`; every other connector line,
  printer messages and `printer_certificate` among them, goes to the log files only, so a
  test that looks for a connector line reads the log folder, not the printed output.
- **The ignore rule `tools/` (Orca's folder) matches any folder of that name.** The
  connector's recorded tool output, `delivery/connector-rust/tests/fixtures/tools/`, is let back in
  by its own `!` line in `.gitignore`; a new fixture folder named `tools` needs the same, or it
  passes in its worktree and is missing from every checkout.
- **Every printer object field is in every printer example.** A field added to the printer
  object is added to each `contracts/examples/wizard-front/printer-*.json` that carries one
  (as the relay gives it, `null` where it does not apply), and to the bodies of
  `wizard/tests/fakes/printer-cases.json`; the relay's and the fakes' suites compare whole
  objects with them. An example a change retires from the contract but a page must still read
  from a front server of before (the state `failed`, retired with the last print's ending) is
  kept for the page's tests in `wizard/tests/fakes/before/`, read through `printerExample`.
  The fields of stage 2 before other Onshape groups, `model_standing` and `printer_warnings`
  (a list of whole error reports), are in every one, and the printers of
  `contracts/examples/wizard-front/printers*.json` carry the same object with `id`, `name`,
  `printer_connector`, `serial_end`, `nozzles` and `revision` beside it.
- **The connector's screen holds only what a person needs; everything else is in its log
  file.** `run` writes each try, wait and step of a delivery job to `logs/connector.log` in
  its home, not to the screen, and sends each as a `note` report. A joined test waits on the
  screen (`Connector.wait_for`) only for the lines the screen has: paired, unpaired, the
  server or the printer silent and back, a print arrived, started and ended, stopping.
- **The printer connector has no version number.** Its code id (`code_of`) and build time say
  which code runs.
- **A fast suite's time goes into set-up paid for every test, not into the tests.** Look for it
  with a profile of many small tests (`python -m cProfile -m pytest <a few files>`), not in the
  list of the slowest tests, which holds little of it. What it found on Wed 2026-12-23: the web
  framework compiling a function for each route of each new application (now shared for a run by
  `test_support/routes_once.py`), a TLS context for each client, a key made with `openssl` for
  each simulated printer, a server's `serve_forever` waited out for its default half second at
  every stop, and folders written alike for every test. Compare two versions only side by side
  at the same moment: on a loaded machine even the processor's seconds of one run double.
- **A passing run is quiet.** A suite whose passing run prints a line per test or a warning
  summary fills an agent's context: the wizard's Node suite prints one line through its own
  reporter (`wizard/scripts/quiet-reporter.mjs`), and a warning is fixed at its source or
  filtered by its exact category, message and module with the reason beside it (printer
  delivery's `pyproject.toml`).
- **An upload over loopback is over before anything can see it.** The kernel's buffers take a
  whole small sliced file at once, so the share sent jumps to 100. To see it rise, the
  simulated printer reads at a pace (`--upload-bytes-per-second`) and the file must be larger
  than the buffers (the joined suite pads it to 8 MB). The page asks the printer's status
  every ten seconds (every 50 ms in the joined suite, `PENGUIN_PRINTER_POLL_S`), so the icon
  shows a share only for an upload longer than that.
- **A front server environment made before the relay joined cannot collect its tests.**
  The front server depends on `delivery/relay/` as a path dependency; a worktree whose
  `front/` environment was installed before that fails `make -C front test` at collection
  until `make -C front install` is run again.
- **The simulated printer's sequences are invented; the H2S's real messages are in the front
  server's log folder,** read with `make -C delivery printer-messages LOG=<folder>`.
  Comparing the two, and correcting a reader's table or a scenario where the printer differs,
  is a **calibration run**; every reading of the printer's messages is a table in the relay
  (`printer_reading.py`), each row marked believed until a calibration run shows it, so a
  calibration run changes data, never code. A
  paired, running connector passes on the printer's messages, each whole, but leaves out one
  that equals the last of its kind once the relay's ignored paths are set aside (the sync
  answer's `printer_messages_filter`, from the relay's table `printer_reading.UNCHANGED_IGNORED`:
  the idle H2S repeats its 14 kB status about once a second with only a temperature moving),
  passing one of each kind on at least every 60 s; the next line's `unchanged_left_out` says
  how many it left out. A test that hears the same message twice and expects two lines gives
  the store no filter. There is no `record` command. The front server keeps those lines in its log files and prints none of
  them, so a joined test reads them from the log folder after the front server's stop, and
  waits on the printed `connector_request` line of the telemetry route
  (`printer_messages_through`) to know they arrived. A scenario is cut from them with
  `make -C delivery scenario-from-log`, which replaces by their place in the message the
  serial (found where the printer gives its own), the print's name and ids, unit and spool
  numbers, addresses, masks, names, dates and values of unknown meaning, by its tables, and
  prints every key path it replaced and every value it left but known harmless figures:
  **before the scenario is committed, an agent who did not cut it reads that output and the
  scenario and confirms nothing in it identifies a person, says anything about the network,
  or identifies one of the owner's machines; the owner is not a step**
  ([the scenarios' README](delivery/simulator/scenarios/README.md), step 3, says what each
  covers). Nothing outside the
  connector needs or looks for the printer's access code: the printer does not send it
  back, and the connector replaces it in every message before passing it on and marks the
  message `access_code_found`, which the tool reports.
  On the H2S the main state (`gcode_state`) reads `RUNNING` through the whole preparation and
  the layers alike: whether a print is preparing or printing comes from the class of its stage
  in `printer_reading.STAGES`, never from the main state.
- **In an agent container, Chromium for the wizard may sit outside `PLAYWRIGHT_BROWSERS_PATH`.**
  When that folder is read-only and holds an older build than the wizard's pinned Playwright
  wants, `make -C wizard install` fails at `install-browser`; run the wizard's and the joined
  suite's browser targets with `PLAYWRIGHT_BROWSERS_PATH` set to the folder that holds the
  pinned build (`~/.cache/ms-playwright` there).
- **Railway's interface allows 1,000 requests an hour for a token, shared by every agent
  using it;** polling deployment states once locked the token out for forty minutes. Ask for
  a deploy's state no more often than every ten seconds (`railway up --ci` itself waits
  through the build and the health check), and let `deploy/`'s commands stop below their
  floor of 100 requests left rather than run dry. `railway ssh` needs a registered key: hold
  a throwaway one in an `ssh-agent` in the scratch folder, keep the host's key there through
  an `ssh` wrapper, and remove the key from Railway afterwards
  (`railway ssh keys remove <fingerprint>`); nothing under `$HOME`. `railway ssh keys add`
  registers a key the agent holds, named by its comment or fingerprint, with `SSH_AUTH_SOCK`
  set; given a path to a `.pub` file (`--key <path>`) it answers `Key not found` (seen Wed
  2026-12-16). `railway ssh` then prints two extra lines on stderr, `Using SSH key from
  agent: <name>` and, at first contact, the known-hosts warning.
- **A Railway service is one object across the project's environments,** and the owner's
  account cannot delete one. A service with no instance in an environment is given one by an
  environment patch naming only it (`environmentPatchCommit`); `serviceInstanceUpdate`
  answers true and makes none.
- **A printer message may be written twice across a restart of the front server.** The
  relay's mark of what it took (and the day's ceiling) is in memory; a reader tells two
  lines of one message by `boot` and `seq`.
- **A printer of the joined tests must report a real model, its own serial number and its
  nozzle.** The relay refuses a send to a printer whose model is not known or not sent to,
  so every stand-in printer of `delivery/tests/` reports an H2S (`delivery/together/stand_in.py`,
  `link_faults.py`'s model answer). Two simulated printers added to one printer connector need different serial
  numbers (`--serial`, `SimulatedPrinter(serial=)`), or the second is `already_added`. A
  printer that reports no nozzle reads "Nozzle not known" with Send off on the page, so the
  joined browser tests play `nozzle_new_form`. A joined connector must list
  `several_printers`, or the relay gives it no job.
- **A test whose fake clock never moves keeps the relay in its start's overlap.** For
  `overlap_s` (120 s) after its start a relay reads each Onshape group's records again at
  every need, so a test with many Onshape groups on a clock that never moves spends its time
  re-reading; move the clock past the overlap first unless the overlap is what the test is
  about (`front/tests/test_real_relay.py`'s fifty held syncs).
- **The wizard's text table merges sentence files with `export *`, which drops a name two
  files export.** Each unit's sentences live in their own `src/sentences/*-sentences.js`
  (the build names assets by base name, hence the suffix); a generic key is prefixed
  (`PRINTERS_…`), and a sentence two files need is re-exported from one, never defined twice.
  `src/css/panel.css` stays the version 8 mockup's but for type and spacing, which follow
  `src/css/type.css` since Tue 2026-12-22 by the owner's request (the mockup is still never
  edited); the style of new screens goes in `src/css/config.css`, taken from the fourth round's mockup, or, for screens
  built side by side, in a style sheet of the screen's own linked from `index.html` (stage 3's
  `filaments.css`, `advanced.css`, `profiles.css`, `history.css`, `open-plate.css`), so parallel
  units never append to one file.
- **Playwright's `wait_for_event("close")` on a window already closed waits its whole time
  out.** The small window of the Connect trip may close before the wait begins; the browser
  tests wait only while it is open (`until_closed`). And the browser's `innerText` puts each
  flex item of a line on a line of its own, so a test of a header's text joins those lines.
- **In the hosted slice container Orca can read only the slice job's scratch folder and
  `/app`.** `/tmp` and `/var/tmp` are `root:penguin` with mode 1770 (`slice/Dockerfile`), the
  slice service's alone, and Orca runs as its own user with no other group. Every file Orca is
  given, a profile assembled for a slice job included, is written inside the slice job's scratch
  folder (`plate_configuration.run_plate_configuration`, held by a fast test). Every suite on a
  machine of one user passes either way: the first stage 1 release crashed on its first real
  slice for this (Thu 2026-12-17, Orca's `SIGABRT` on a permission denied), and the start-up slice
  and the container's smoke slice now catch it before `GET /health` answers healthy.
- **`git checkout --ours <file>` during a merge drops the other side's whole file,** not only
  its conflicting hunks. Take `git checkout -m <file>` to put the conflict markers back, and edit
  the hunks by hand.
- **A sub-agent that reports it is waiting on its own background run has not finished,** and
  one that says it finished with files left uncommitted has not either. Resume it with a message
  (it keeps its context) rather than taking its work over or starting another.
- **The joined browser tests need a virtual display** (`Xvfb :99` with `DISPLAY=:99`), and a
  restart of the machine removes it: start it again before `make -C together test` or
  `make -C wizard test-browser`. Without one the joined browser tests fail in a way that looks
  like a flaky test of the page (the second printer's test of stage 2 among them).
- **`wait_for_function` given an async function waits for nothing** (Playwright, in a browser
  test): its promise counts as true, so the wait returns at once and the test is flaky. Wait with
  the suite's own `until` (`wizard/tests_browser/conftest.py`), whose condition is a plain
  function's body.
- **A step draws what its model tells on the next animation frame.** A browser test that waits for
  the model and reads the page at once sees the old state on a busy machine. `Wizard.until` returns
  only once the next frame is drawn on a page with the browser's own clock (`fake_clock=False`); a
  wait written past it does the same.
- **A browser test that looks at what a 3D view draws carries `@pytest.mark.draws`;** in every
  other one WebGL's draw calls do nothing, since Chromium draws in software here at about two
  seconds of a processor a page. Look at several widths or states of a screen in one test on one
  load of the page (`Wizard.width`): a load is about 200 requests, the dearest thing in the suite.
- **An interval a joined test shortens is no shorter than the test needs.** One that repeats all
  through a test (a poll, a hold) at 50 ms kept the processors busy with requests that carried
  nothing new and more than doubled the tests' processor time.
- **A program started in the background of a shell (`&`) ignores Ctrl-C's signal, and so does
  every process it starts.** The joined suite gives its servers the signal back
  (`together/joined/processes.py`); a new way of starting a server does the same.
- **The secret scan on a pull request flags a contract example of a token for its entropy.** An
  example token's signature part is written in plain words so that it reads as made up; when the
  scan still flags one, say on the pull request why it is no secret (an example of a contract,
  never issued) rather than changing the example's shape. It also flags a literal beside the word
  password or username: a made-up login is written as one pair,
  `LOGIN = ("maker", "made up words")`, and used as `LOGIN[1]`.
- **Every asset of the wizard's build is named by its file's base name,** so a new file under
  `wizard/src/` takes a base name no other file there has (`config/printers/section.js` exists,
  so no other `section.js`), and a sentence file ends in `-sentences.js`.
- **The wizard's fakes are a sample of the real answers; two defects of stage 3 hid in the gap.**
  The fake table of settings holds five filament settings where the real one holds 101, and the
  real `POST /catalog/entries` gives each filament's fits on all 107 printer types and nozzles
  whatever printers were asked. A page rule over the built-in default's settings is tested against
  the real table (`slice/src/penguin_slice/settings/table.json`, as
  `plate-configuration-filament.test.js` reads it), and a rule over fits picks out the Onshape
  group's own printer types (the fakes now carry a P1S fit nobody asked for, its High Flow fit
  marked). The 14 filament settings the built-in default sets outside the table are held by two
  copies, the slice service's `default_profile_values.json` and the page's
  `src/config/built-in-held.js`, each held to `contracts/examples/configuration-default-2.json` by
  its own test: change all three together.
- **A joined test that changes shared state gets servers of its own.** The joined suite's shared
  front server and slice service serve the walks, which read the Onshape group's configuration
  as the built-in default (`revision` null); stage 3's History round trip, first added at the end
  of the shared browser walk, saved a configuration there and broke `test_walk.py`, so it runs on
  its own servers (`together/tests/test_browser_history.py`).
- **The agent container's global gitignore ignores every folder named `build/`,** so a build
  record under `docs/orchestration/<feature>/build/` is invisible to `git status` and is
  committed with `git add -f <path>`. Look for it with `git ls-files` before reporting it
  committed.
- **Chromium does not keep Tab inside a modal `<dialog>`** opened with `showModal()`: from the
  last control Tab leaves the page. The help overlay wraps Tab and Shift+Tab itself in its own
  `keydown`; a new modal dialog does the same, with a browser test that tabs past its last control.
- **The panel turns every `title` into its own tooltip's `data-tip`** (`panel/tooltips.js`), so
  a test or a check that reads the panel's text reads `data-tip` beside `title`, `aria-label`,
  `placeholder` and the values; the pictures command missed the tooltips until it did.
- **The hosted front server's image holds only `front/`** (with the relay, the connector and the
  wizard's build): it cannot read `docs/user/` or any other folder of the checkout at start. What
  the front server needs from elsewhere is rendered into `front/src/` or written in its code and
  held equal by a test, as the redirect rows of `docs/user/redirects.json` are in `guides.py`.
- **A change to the wizard's header changes every documentation picture,** and a change to a
  screen the pictures of that screen: retake them in the same change, then render the pages,
  since the front server's suite holds each page's recorded inputs, its pictures among them, to
  its sources. Pictures merged without a render leave every page that shows one stale.
- **The documentation check finds its sources by rule where a rule exists** (every
  `*-sentences.js`, `errors.js` and `*-errors.js` under `wizard/src`, every `.js` under
  `onshape/src`), so a new sentence file needs no entry; a file with no naming rule is listed in
  `SENTENCE_FILES`, and one gone is a `sources` fault. A sentence the code builds from pieces, or a
  quote with fewer than three literal words, is described in a page, never quoted.
- **The error report's placing words hold a bare "beside it"**, right for one error sentence but
  not for a page that says "the caret beside it": the documentation check refuses a bare "beside
  it" only in a sentence that names a computer or the printer connector. `check_user_words.py`
  keeps the stricter rule for the sentences the product shows.
- **A jump of the page's fake clock fires the time limit of every request still on its way.** On a
  loaded machine a request of the opening timed out so, and the page took it as lost: a report
  refused, which ends that kind of report for the page load, or a printer's status never read.
  Waiting first until no request is on its way is not enough: one can start between the look and
  the jump. So the clock of the browser suite's `Wizard` (and the pictures command's `Panel`)
  stands from before the page loads, and moves to its place once the page has opened in steps
  under an attempt's 15 s, each once the page's requests are answered (`Wizard.move`).
  A test moves the clock 10 s or more with `Wizard.move`, and to something the page comes to with
  `Wizard.move_until`: a count of steps is a limit of time, since the geometry worker and the
  answers take what they take meanwhile. A request that nothing on the page waits for (a report, a
  list read again, a press whose button changes at once) is waited for at the fake front server
  (`until_asked`, `until_body`), never counted at once.
- **Two takes of one screen are not always the same bytes.** Under load Chromium rasterises a
  blurred shadow a level apart from take to take, so the pictures command compares pixels with a
  tolerance (`docs_pictures.same_picture`), never bytes alone; and under a load of 14 the layer
  preview's worker outran a count of clock steps, so a wait on the page's own work is bounded by
  the machine's time (`HANG_GUARD_S`), never by a number of steps.
- **The documentation's Markdown library is pinned by `render.py`, not by `uv.lock`:** the
  shared uv cache holds no usable wheel of markdown-it-py or mdit-py-plugins, and installing
  either would reach the package index. `make -C docs/user install` makes `.venv` see the system
  Python's packages (3.0.0 and 0.4.0 in the agent container) and `render.py` refuses any other
  version; a machine without them installs those two versions into `.venv`.
