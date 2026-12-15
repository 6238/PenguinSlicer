# Code brief: four features before other teams

Read-only reading of the code as it stands on the branch `before-other-teams-specs`, Tue
2026-12-15. Paths are from the repository's root; `L` numbers are lines in that file.
Facts only: no design is proposed here.

## Short answer

- **One printer per group, one connector per group, one printer per connector.** One
  paired-printer record per group (`printer/paired/<group>.json`, one `connector` field); a
  second pairing is `409 delivery.already_paired`; a connector paired into another group
  leaves the first. `config.toml` holds one IP, serial, access code, name and model; `run`
  opens one printer link.
- **The relay keys everything for a printer by `(group, connector id)`** (job slot, sync,
  abilities, telemetry, outage, last ending); the connection change by group alone. The serial
  is a recorded field and the `printer` a connection change names to the connector.
- **The wizard holds one `printerStatus`**; `GET /api/printer` answers one printer object; a
  send names no printer (`{"slice", "print_from"}`). Nothing chooses among printers.
- **`pair` asks** for a menu number or an IP address, the serial (only after a typed
  address) and the LAN access code; never the name or model. **The page already changes the
  access code and the IP address** (`POST /api/printer/connection-change`), carried in the
  relay's memory and the sync answer and stored only in the connector's `config.toml`.
  Discovery at `pair` lists serial, model, name, IP; the outage search finds one known serial.
- **The profile catalog** (Orca 2.4.2) holds the four H2S printers only, all forced to High
  Flow: 4 printers, 137 filaments (136 + 1 own), 16 processes; 27 skipped. The installed Orca
  (main checkout only) ships 48 BBL machine profiles (12 models x 4 nozzles), 198 process,
  1,997 filament. 2.5.x packs them in `BBL.opc`, unreadable by the script.
- **The configuration** names one `printer` and filaments with profiles (three Orca names and
  process overrides), at `config/<group>.json`. `PUT /api/configuration` exists, unused by the
  wizard. **No administrator page, route or check exists**; a group is an Onshape company or
  classroom, or the user alone.
- **Advanced settings change process settings only**; overrides live per plate in the
  browser's storage (12 h) and travel as `overrides`. An own filament profile is a repository
  file of filament-setting differences built by script. A configuration profile (name,
  purpose, three Orca names, `overrides`) is already the shape plate overrides would take.

## A. A connector that holds several printers, managed from the web

**How one connector holds its printer today.**

- `delivery/connector/penguin_delivery_connector/config.py` L29-30: the file fields, in
  order: `backend_url`, `connector_id`, `printer_ip`, `printer_serial`, `access_code`,
  `printer_name`, `printer_model`, `token`; plus, when set, `former_token`, `printer_found_by`
  (`entered`/`searched`), `printer_found_at`, `printer_mqtt_port`, `printer_ftps_port`
  (L50-71). One scalar each: no list. Written whole, mode 600 (L165-191).
- The home's files (`paths.py` L45-66): `config.toml`, `pairing-code.json`, `start.json`
  (note of a start), `downloads/`, `logs/`, the running mark; and the file of the last
  connection (`last_connection.py`). `connector.py` puts the home in `printer-connector/`
  beside itself (`delivery/connector/connector.py` L28, L45).
- `__main__.py` L666-715: `run` builds one `PrinterMessages`, one `PrinterLink(config.printer_ip,
  config.printer_serial, config.access_code, ...)`, one `Looking` (outage, probe, search) and
  one `RunLoop(config, relay, printer, ...)`. `SUPPORTED_MODEL = 'H2S'` (L61; pairing another
  model only warns, L355-357).

**Pairing, end to end.**

1. `pair` (`__main__.py` L224-399): refuses when already paired unless `--fresh`; makes or
   keeps the connector id (`d` + 16 hex, `pairing.py` L41-43); asks the printer
   (below, B); connects and identifies; writes `config.toml` and `pairing-code.json`; shows
   the code (8 Crockford symbols, 15 minutes, `pairing.py` L28-32).
2. `run` offers the code at once and every 6 s: `POST /printer/connector/pair` with
   `{"code", "connector", "printer_name", "printer_model"}` (`contracts/connector-relay.md`
   L105-133; `contracts/examples/connector-relay/offer.json`). No serial is sent.
3. A user types the code in the printer details: `POST /api/printer/pairing` `{"code": ...}`
   (`front/src/penguin_front/printer.py` L65, L247ff) to `Relay.pair`
   (`delivery/relay/penguin_delivery_relay/service.py` L3086-3191): exactly one connector
   must be offering it; a group with a record is refused `delivery.already_paired` (L3141-3143);
   a connector named by another group's record is taken from it (L3144-3151,
   `_end_pairing_elsewhere` L3193-3229); then writes the record with `if_absent` (L3152-3162).
4. The next offer collects the token: `issue_token` signs
   `{"connector", "group", "paired": paired_at}` (L3667-3673). Every later request carries it;
   the relay finds connector and group in it, and no body names the group
   (`connector-relay.md` L60-64).

**Identifiers in each record and shape.**

| Where | Connector | Printer |
|---|---|---|
| Paired-printer record `printer/paired/<group>.json` (`contracts/relay-caller.md` L452-487, L740-747) | `connector` | `printer_name`, `printer_model`, later `printer_serial`, `connector_os`, `printer_lost_at`, `address_entered`, `last_ending`, `print_stop`; one per group |
| Delivery job record `printer/deliveries/<group>/<delivery>.json` (L489ff; `examples/relay-caller/delivery-record.json`) | `connector` | none (the group's printer is implied) |
| Relay memory (`service.py` L470-511) | `_heard[(group, connector)]`, `_holds[(group, connector)]`, `_offers[(connector, code_hash)]`, `_connectors[connector] -> group` ("a connector id belongs to at most one group", L480-482) | `_changes[group]` (one connection change per group), `_endings_due[group]`, `_cases[(group, connector)]` |
| Engine key `printer_key` (`service.py` L126-137) | `(group, connector id)` is "the engine's key for one printer" | same tuple |
| Token | `connector`, `group`, `paired` | none |
| Sync body (`connector-relay.md` L151, L569) | from the token | `printer: {"model", "name", "serial", "address", "found_by", "found_age_s"}`, one object |
| Sync answer `connection_change` (L574) | | `"printer": <serial>`; the connector answers `not_this_printer` for another serial |
| Telemetry request (`examples/connector-relay/telemetry-request.json`) | `connector`, `boot` | none |
| Printer object (`contracts/wizard-front-server.md` L1263-1281, L2307-2322) | `connector: {code_of, build_time, outdated}` | `id` = `p` + 16 hex of SHA-256 of `group connector paired_at` (`relay-caller.md` L752-754; "Nothing assumes one printer for each printer connector", `wizard-front-server.md` L2314), `name`, `serial_end`, `address` |
| `previous_key_connectors()` (`relay-caller.md` L363) | `{"group", "connector", "printer_name"}` | |

Example printer object: `contracts/examples/wizard-front/printer-paired.json` (every field
present, `null` where it does not apply; CLAUDE.md requires each new field in every
`printer-*.json` and in `wizard/tests/fakes/printer-cases.json`).

**Where one-printer/one-connector is assumed.**

- Sync loop: one snapshot per sync, one `printer` object, one `job_progress`, one `watching`
  (`connector-relay.md` L135-160); `RunLoop` drives one link (`__main__.py` L703-715).
- Delivery jobs: `Relay.send` (`service.py` L3286-3362) takes `paired['connector']` and
  claims the job on `(group, connector)`; `_live(group)` returns "the group's delivery job
  that has not ended ... there is at most one" (L1477-1485); a second send is
  `delivery.job_in_flight` (L3437-3440). The send request names no printer
  (`examples/wizard-front/printer-send-request.json`: `{"slice": "5e2b8c19"}`).
- Telemetry: one key per verified connector (`delivery/relay/penguin_delivery_relay/telemetry.py`
  L17-37); the connector's reports carry no printer.
- Outage probe and search: `Looking` holds one `config.printer_serial` and one link;
  `observe.search(tools, addresses, serial)` looks for that one serial (`looking.py` L258-278,
  `observe.py` L519-551); following writes `config.printer_ip` (`looking.py` L339-359).
- Last ending: one `last_ending` in the group's paired-printer record (`relay-caller.md`
  L787-842; `service.py` L1583); printer notice keyed `(group, connector)` (L1584).
- Printer object: `_printer_object(asker, group)` builds one object from `group.paired`
  (`service.py` L1570-1587); `printer(asker, plate)` answers `{"printer": ...}` (L2950-2971).
- Wizard: `state.printerStatus` is "the current group's printer as GET /api/printer last gave
  it" (`wizard/src/state.js` L28-33); read in `printer.js`, `panel/printer-icon.js`,
  `pairing.js`, `connection-change.js`, `printing.js`, `sending.js`, `panel/send-step.js`,
  `main.js`. Send posts `{slice, print_from}` (`sending.js` L255).
- Configuration: one `printer` per group (`contracts/configuration.md` L23; L5 "the users who
  share one configuration and one printer").
- Tests that pin the rule: `delivery/relay/tests/test_relay_one_group_per_connector.py`,
  `test_relay_two_groups.py`.

**How many printers a group can have:** one. The wizard does not choose; the relay sends to
the group's only paired connector. The plan's backlog already holds "More than one printer
for a group", "One printer connector serving several printers, each added and changed from
the page" and "Several printers for a group, some reachable only some of the time"
(`docs/plans/penguin-slicer-plan.md` L1068, L1069, L1074).

## B. The connector only pairs; all further setup on the web

**Every prompt, command, flag and screen that takes printer facts** (`__main__.py`):

- `pair` (subcommand, L911): `_choose_printer` (L172-208) listens 5 s for announcements
  (`DISCOVERY_SECONDS`, L65), prints "Printers heard on the network:" with `model name serial
  at ip`, and asks `printer: ` (a number, or an IP address). With nothing heard:
  `printer IP address: `. After a typed address: the connection check's first two steps
  (L301-310), then `printer serial: ` (L208). Then always `printer LAN access code: `
  (L322). Every answer is required (`_ask_until_answered`, L163-169).
- `pair --fresh` (L913) starts over; `--printer-ports MQTT,FTPS` (L919, simulated printer
  only) asks `printer IP address: ` and `printer serial: ` with no discovery (L312-316).
  `--backend` and `--home`/`--config` are hidden.
- The name and model are never typed: taken from the announcement or the printer's own report
  (L348-352).
- `status` (L768-822) prints `printer IP`, `serial`, `printer` (name), the connector id, the
  pairing code and whether a token is set, and runs the six-step connection check.
- `run` takes no printer facts; its screen names the printer (`_printer_named`, L211-217).
- `connector.py` as served (`delivery/connector/connector.py`): fetches the code with
  `uv sync --script` and hands over to `penguin_delivery_connector.entry`; the front server
  writes its own address into `__PENGUINSLICER_ADDRESS__` (`front/src/penguin_front/connector_files.py`
  L42, L127-152; routes `GET /connector.py`, `GET /connector/<wheel>` L118-119). The same file
  for every group: the group comes only from the code typed in the page.
- Words that tell a person to type these: `docs/guides/how-to-pair-a-printer.md`,
  `docs/guides/printer-connector.md` (guide page `front/src/penguin_front/guide_pages/`),
  `delivery/README.md`, and the connector's own sentences in `__main__.py`.

**What the page can already change remotely.**

- `POST /api/printer/connection-change` (`contracts/wizard-front-server.md` L2374-2425): body
  `{"printer": <printer id>, "values": {"access_code"?, "address"?}, "id"?, "entered_age_s"?}`,
  each value at most 256 characters; front checks shape (`400 front.bad_request`) and never
  logs `values`. Relay `connection_change` (`relay-caller.md` L665-702): 10 a minute per user,
  `404 delivery.printer_unknown` when `printer` is not the group's printer's `id`, `422`
  for an access code not 4-32 printable ASCII or an address not IPv4/IPv6/host name, `409`
  when the connector lacks the abilities, else holds the change and answers `202`.
- Travel and storage: the relay holds at most one change per printer **in memory only, never
  in a record, a line or an answer to a page** (L706-724); it is given in every sync answer
  as `{"id", "printer": <serial>, "values"}` until a sync names its `id`
  (`connector-relay.md` L574), then the relay forgets the values. The connector tries an
  address by certificate serial check within 15 s and an access code by a login of its own
  (`looking.py` L380-409), and writes the accepted value to `config.toml`
  (`config.access_code` L406, `printer_ip`/`printer_found_by = entered` L341-344). Results
  (`applied`, `rejected`, `pending`, `address_silent`, `address_other_serial`,
  `not_this_printer`) return in the sync body (`connector-relay.md` L576-577). The front
  server's log withholds any field named `access_code` but a result word (CLAUDE.md). The
  wizard keeps the typed values in the tab's memory only, never the browser's storage
  (`wizard-front-server.md` L2413-2415). The serial, the name and the model cannot be changed
  from the page; nothing adds a printer from the page.

**What the connector's own network search finds.** Discovery at `pair` (`printer.py`
`discover` L1178-1226, `_announcement` L1230-1241): `{'serial', 'model', 'name', 'ip'}` from
the SSDP headers. During `run`, the announcement listener (`looking.py` L303-330) takes a new
name or model, or follows an address, only for the paired serial after a certificate check.
The search (`observe.py` L507-551) opens the status port (8883) on every host of the
computer's private IPv4 network of at most 254 hosts, reads each TLS certificate and keeps
the address whose certificate names the paired serial (`found`) and the last 4 characters of
others (`others`); no login, no access code, no model or name.

## C. More models, nozzles and filaments, with an administrator's page

**The catalog script** `slice/scripts/flatten_orca_profiles.py`:

- Reads the BBL tree of the installed Orca, `tools/orca/squashfs-root/resources/profiles/BBL`
  (or the macOS layout) and its sibling `OrcaFilamentLibrary` (L134-147); version from
  `slice/tools/orca/VERSION` (L300-302).
- Printers: `H2S_PRINTERS`, the four H2S nozzles, hard-coded ("Another family is one more list
  here", L74-80). Every flattened printer and profile is forced to `nozzle_volume_type
  ["High Flow"]` and `curr_bed_type "Textured PEI Plate"` (L96-119, L227-238); a filament or
  process without a `Direct Drive High Flow` variant is skipped (L447-451). So even the 0.4
  catalog printer is High Flow.
- Output: `slice/src/penguin_slice/profiles/catalog/index.json` with `orca_version`,
  `printers`, `filaments`, `processes` (each `{"name", "file", "compatible_printers"}`),
  `skipped`, `dropped`, and one flattened file per profile (L405-480); also the three default
  files `profiles/printer.json`, `filament.json`, `process.json` (`PROFILE_SOURCES` L90-94:
  H2S 0.6, Generic PETG @BBL H2S, 0.24mm Balanced Quality @BBL H2S 0.6 nozzle).
- Today's catalog: Orca `2.4.2`; 4 printers; 137 filaments (136 from Orca, 1 own:
  `Polymaker G-Flex PETG @BBL H2S`); 16 processes; 27 filaments skipped (Standard-only
  variant); 0 dropped.
- What Orca ships (installed only in the main checkout, `/repos/popcornpenguins/penguin-slicer/slice/tools/orca`,
  `2.4.2 linux-aarch64`; not installed in this worktree): BBL `machine/` 63 JSON files, 48
  instantiable, 4 nozzles each for A1, A1 mini, H2D, H2D Pro, H2S, P1P, P1S, P2S, X1, X1
  Carbon, X1E, X2D; `process/` 243 files, 198 instantiable (29 per A1/P1/X1 model, 16 per
  H2/P2S/X2D model); `filament/` 2,198 files, 1,997 instantiable; 163 instantiable filament
  names list an H2S printer in their own file (= 136 kept + 27 skipped).
- 2.5.x: profiles packed in `BBL.opc`; the script finds no printer and stops; the pin stays at
  2.4.2 (`slice/README-details.md` L3104-3112, L3185-3190; CLAUDE.md gotcha).

**How the configuration names what a group offers** (`contracts/configuration.md`): document
`{format, printer, upload_units, filaments[1..20], note?}`; filament `{name, colour,
profiles[1..20], note?}`; profile `{name, purpose, printer, filament, process, overrides?,
note?}`, each Orca name exact. Rule 5: a profile's `printer` must equal the document's.
Overrides replace process settings only.

- Stored at `config/<group>.json` in the state bucket (`front/src/penguin_front/configuration.py`
  L64-65); `GET /api/configuration` answers `{configuration, source: group|default, name,
  revision}` (L68-89); `PUT /api/configuration` `{based_on, configuration}` writes
  conditionally and logs `configuration_edited` (L97-140; contract
  `wizard-front-server.md` L784-811: "For: the configuration's edit screens, which are in no
  phase yet ... nothing in the wizard using it"). The wizard never sends `PUT`.
- Edited today only by the owner placing a file by hand through Cloudflare's console
  (`configuration.md` L113-117). No administrator page or route exists.
- The built-in default: `front/src/penguin_front/default_configuration.json`, byte for byte
  `contracts/examples/configuration-default.json`: H2S 0.6 nozzle, `mm`, filaments PETG (4
  profiles: Structural, Pulley, Mount, Draft), PLA (Standard), G-Flex PETG (Standard); every
  profile `enable_support` 1 (`configuration.md` L119-160). Served for a group with no
  document or an invalid one (`configuration.py` L79-87, L92-94).

**Fit checks.**

- Front: only the six document rules, rule 5 among them; no Orca name and no override is
  checked against the catalog (`configuration.md` L92-99; `configuration.py` L18-19).
- Wizard Settings step: offers the configuration's filaments and their profiles by name
  (`wizard/src/configuration.js` L8-27), plate size from the table's catalog entry for the
  configuration's printer (L30-35); it checks no fit.
- Slice service: `choose_profiles` (`slice/src/penguin_slice/print_config.py` L105-121):
  printer must be in the catalog (`slice.unknown_printer`), filament and process must list that
  printer in `compatible_printers` (`slice.profiles_not_offered`); overrides checked against
  the table of settings (`slice.bad_overrides`).
- The table of settings (`contracts/settings-table.md`) carries `catalog.printers` (with
  printable area and height), `catalog.filaments`/`processes` (`name`, `printers`) and
  `process_values` per process; front passes it on (`GET /api/settings-table`).

**Own filament profiles** (G-Flex PETG): one hand-written file in
`slice/src/penguin_slice/profiles/own/filament/` with exactly `name`, `parent`,
`compatible_printers`, `settings`, `source` (`flatten_orca_profiles.py` L21-33, L323-380); the
build writes it into the catalog as the parent's flattened profile with `settings` over it.
It fails on a setting the parent lacks, another form, a value equal to the parent's, an Orca
name or `filament_id`, a missing parent or a printer the parent does not fit. Then the table
of filament profile names is regenerated (`slice/scripts/write_filament_profile_names.py`;
copies in `contracts/examples/filament-profile-names.json` and
`delivery/relay/penguin_delivery_relay/filament_profile_names.json`), and a configuration
names it like any catalog filament. It ships with a slice service release.

**The relay's checks at Send use the same names.** The sliced file's summary carries
`material` (filament `filament_type[0]`), `nozzle_diameter_mm`, `nozzle_flow`
(`nozzle_volume_type[0]`), `filament_id`, `filament_profile` (name before ` @`)
(`print_config.py` L200-212). The front turns them into `PlateNeeds` (`front/src/penguin_front/printer.py`
L161-203). The relay refuses a send for a nozzle diameter (to 0.01 mm) or flow that differs
from the printer's report (`delivery.nozzle_mismatch`, `plate_fit.py` L76-96); material
against a source's `tray_type` only warns; `filament_id` against the spool's profile id only
orders the preselection; names shown come from the filament profile names table
(`plate_fit.py` L38-47, L117-158). Model is read from model id or serial prefix
(`printer_reading.py` L267-305; `093` H2S, `094` H2D); fault tables exist for seven serial
prefixes (`delivery/relay/penguin_delivery_relay/fault_tables/`).

## D. Saving advanced settings on a filament as a new profile

- **What advanced settings are:** every process setting of the table of settings (334 at Orca
  2.4.2), drawn from the table (`contracts/settings-table.md` L7-21, L133-135). Filament and
  printer settings are not in the table and may not be replaced (L31-35;
  `contracts/plate-configuration.md` L205-214: "Only the process profile's values are ever
  replaced"). The four quick changes are ordinary settings: `sparse_infill_density`,
  `wall_loops`, `enable_support` (+ `support_type tree(auto)`), `brim_type`
  (`wizard/src/settings.js` L21-30; `plate-configuration.md` L233-235).
- **Which belong where:** filament profile (temperatures, flow ratio, retraction, fans,
  `filament_type`, `filament_id`), process profile (walls, infill, supports, speeds; the only
  ones overridable), printer profile (nozzle, plate, `nozzle_volume_type`). The configuration
  attaches profiles to a filament entry (`filaments[].profiles[]`), but each profile's
  overrides are process settings.
- **How overrides travel:** the wizard keeps a change as Orca's name and value string,
  a departure from "the profile's value" (the configuration profile's override, else the
  table's `process_values[process]`); changing filament or profile clears every change
  (`settings.js` L6-16). The plate configuration's `overrides` = the profile's own overrides,
  then the user's changes on top (`plate-configuration.md` L237-252). The slice service checks
  them (`settings_table.validate_overrides`) and writes them over a copy of the process
  profile, one value for every variant when per-variant (`print_config.py` L224-235). The
  slice service never sees the configuration or the group's names.
- **Where things are remembered between visits:** only the browser's storage
  (`wizard/src/storage.js` L6-26): `plates/<plate_id>` holds `settings: {filament, profile,
  changes}` and `advanced`, dropped when no tab holds it and unused for 12 h
  (`PLATE_UNUSED_H`); also `uploadUnits`, `currentGroup`, `seen_endings`. On the server the
  only lasting per-group setting is `config/<group>.json`; nothing per user.
- **What an own filament profile file contains:** see C; filament-setting differences over an
  Orca parent, with a source note, in the repository, built by script and released with the
  slice service. It is not a configuration object and holds no process settings.
- **The distance:** a configuration profile `{name, purpose, printer, filament, process,
  overrides}` already holds exactly a plate's process overrides under a name; writing one
  needs `GET` then `PUT /api/configuration` with `based_on` (built, unused by the wizard,
  `409` on a concurrent edit, `422` on an invalid document). Front checks only shape (names 1
  to 40 characters, unique within the filament, at most 20 profiles; override names 1 to 100
  characters, values strings); the slice service checks names and override values only at
  slice time. Saving filament settings (as the G-Flex file does) has no server-side path
  today. Backlog entry: "Profiles made and edited from advanced settings, and advanced
  settings turned off for some users" (`docs/plans/penguin-slicer-plan.md` L1073).

## Groups and administrators

- **A group** is an Onshape company or classroom the user belongs to, as `(id, name)`
  (`front/src/penguin_front/onshape.py` `groups_of` L211-224, `groups` L457-462); a user in
  none is a group of one, their own user id (`signing_in.py` L210-231). The groups ride in
  the cookie; `current_group` accepts `X-PenguinSlicer-Group` (or `?group=` on a `GET`) only
  when the cookie lists it, else `403 front.group_not_allowed` (`identity.py` L160-189). The
  development identity has `dev-group` (L32). No setting lists or limits groups
  (`front/src/penguin_front/settings.py`, `deploy/settings.toml`: none found).
- **Administrator checks:** none. No code in `front/src/` or `wizard/src/` names an
  administrator; the only check on configuration writes, pairing, unpairing, connection
  changes and print stops is the signed-in user and the current group (`@acts_for_group`).
  CLAUDE.md "Terms": the administrator "is every user of a group"; the plan's backlog
  "Permissions inside a group" (L1067). `contracts/scripts/check_user_words.py` refuses the
  phrase "ask an administrator" in user sentences.
