# Several printers: details for the builders

The builder's companion of [the design](2026-12-15-several-printers-design.md), sectioned like
it. Not needed to approve the design. Everything here is "To be built": when a shape below is
built, its text moves into the named contract's body, as
[Shapes not yet built](../../contracts/README.md#shapes-not-yet-built) says. A detail marked
*proposed* is the builder's to settle while building; a name or a shape that passes between
components is fixed here and in the contracts.

## Terms, in code

| Design's term | In code and contracts |
|---|---|
| printer connector | the connector, id `connector` (`d` + 16 lowercase hex, unchanged, `pairing.py`) |
| printer | the printer, id `printer` (`p` + 16 lowercase hex) |
| the printer connector record | `printer/connectors/<group>/<connector>.json` |
| the printer record | `printer/printers/<group>/<printer>.json` |
| an addition | a connection change with `add: true` whose `values` hold `serial`, `address` and `access_code`, under the printer's id; its own id `addition`, `c` + 16 lowercase hex, made by the page at the press of Add printer and sent with every repeat |
| supported | `supported(printer)`, the one function below; the definition is [other Bambu Lab models](2026-12-15-other-bambu-models-design.md#terms)' |
| printer type | a model, as `model` names it ("Bambu Lab H2S"); never a nozzle |
| a printer type and nozzle (what is sliced for) | `{"printer": <the name of Orca's printer profile>, "nozzle_flow": "standard" or "high_flow"}`, the catalog design's two fields (Orca's printer profile's name carries the model and the nozzle's size) |
| a printer type for download | an entry of the configuration's `download_printers`: the two fields above, the nozzle being the one a new plate starts with; at most one entry for each printer type |
| nozzle | `{"diameter_mm": 0.4, "flow": "standard" or "high_flow"}`; `flow` `null` only in a report from a printer that does not report it |
| a printer's list of nozzles | the printer record's `nozzles`, a list of nozzles, unique by `(diameter_mm, flow)`, in the order added; never a `null` flow (a reported nozzle with no flow is written as standard) |
| fitted | the printer record's and the printer object's `nozzle`, the last reported, or `null`; for a printer not connected the page marks it "last reported by <name>", grey, never "now" |
| the plate's target | the page's `plates/<plate_id>.target` in the browser's storage: `{"printer": <id>, "name": <the name it last showed>}` or `{"printer_type": {...}}` |
| the nozzle chosen | the page's `plates/<plate_id>.nozzle`, a nozzle; with the target's printer type it makes the plate configuration's two fields |
| model | the printer object's and the printer record's `model`: "Bambu Lab " and the relay's model name ("Bambu Lab H2S", "Bambu Lab X1 Carbon"), the profile catalog's words, or `null` |
| not connected | the printer object's `state` `offline` or `unreachable`, as built |

## Which printer a plate starts on (the wizard)

- **The rule** is one pure function of the printers list, the configuration's printer types
  for download, the built-in default and `lastPrinter/<group>` (the printer id of the user's
  last accepted send in that Onshape group). Steps in the design's order; "by name" compares after
  Unicode case folding; "connected" is `state` neither `offline`, `unreachable` nor
  `not_heard_from`. A printer for which `supported` (below) is false is skipped at every step;
  a supported printer whose `nozzle` is `null` is kept in the rule's steps. Tested by table.
  The editing design's and the catalog design's details call it and keep no rule of their own.
- **The nozzle chosen** is set whenever `target` is set, by one pure function
  (*proposed* `defaultNozzle(target)`): the printer's fitted `nozzle` when it is one the
  catalog holds for its printer type (with a `flow` of `null` read as standard), whether the
  printer is connected or not; else the first of its `nozzles` the catalog holds; else, for a
  printer with an empty list, the first of the catalog's sizes and flows for its printer type;
  for a printer type for download, its entry's nozzle; for the built-in default, 0.6 mm High
  Flow. The user's choice on the Nozzle menu then stands until the target
  changes. Tested by table, a printer that does not report its flow among the rows.
- **A stored plate** keeps `target` and `nozzle`. A target printer removed from the Onshape
  group, no longer supported, or a printer type for download removed or lost, falls back by the rule at
  the next read of `GET /api/printers` (each poll). The page then shows the design's sentence:
  on the Layout step before a slice, "<remover> removed <name>. The parts are now laid out for
  <new target>." (the remover from `GET /api/printers`'s `removed`, below); at the Send step
  with a slice, "<remover> removed <name>. <new target> is chosen in its place.", then the
  change goes by the table of changes. A printer that went with no `ended` record (aged out)
  gives "<name> is no longer among this Onshape group's printers." in place of the first
  sentence, the name taken from the stored target's `name`.
- **No supported printer:** the icon shows its built "No printer"; the Settings step shows
  **Printer type**, every printer type the catalog offers a nozzle for ("Bambu Lab <model>",
  the nine models on Orca 2.4.2, those under For download among them, the target preselected
  by the rule), with "For a download. This Onshape group has no printer yet."; the Send step
  shows the built heading "Sliced file cannot be sent directly to printer." with the two lines
  "This Onshape group has no printer yet." and "To add one, press No printer at the top of the
  panel.", and no link. **When the Onshape group has printers and none is supported**, the
  Settings step's line is "For a download. PenguinSlicer cannot send to this Onshape group's
  printers yet."; the Send step's two lines are "PenguinSlicer cannot send to this Onshape
  group's printers yet." and "Each printer's line in the configuration says why."; the icon
  keeps "No printer", and its details show "PenguinSlicer cannot send to this Onshape group's
  printers yet." above How to pair a printer. A fast test of each sentence in both cases.
- **The Settings step's menus** (`settings-step.js`), in the order Filament, Printer, Nozzle,
  Profile, each the wizard's own menu of rows as the mockup draws it (`PS.pickMenu`): Printer's
  rows are the printer choice's, each with its state on the right and the line "Has a <nozzle>
  nozzle." under it when the printer is connected and has reported one, then under "For
  download" each printer type for download, the row reading the model alone ("Bambu Lab X1
  Carbon"); with one supported printer and no printer type for download it is a plain line.
  Nozzle's rows are `nozzles` in list order, plus the fitted nozzle at the end when it is not
  among them, each "0.6 mm High Flow" (a 0.2 mm nozzle reads "0.2 mm standard"), the fitted one
  marked "on <name> now" in green, or "last reported by <name>" in grey when the printer is not
  connected; when a printer does not report its flow, only the first row of its size is
  marked. For a printer type for download, the catalog's sizes and flows for it, its entry's
  nozzle preselected. A printer with `nozzle` `null` adds the line "<name> has not reported its
  nozzle yet." A fitted nozzle the catalog does not hold for the printer type is not a row. The
  quiet line under Profile is [the profiles design's](2026-12-15-group-profiles-design-details.md#the-table-of-layers);
  under it, the sentence of a change the slice service's check refuses for this printer type
  and nozzle, with Next off (the check and its sentence: [the printer choice at the Send step](#the-printer-choice-at-the-send-step)).
- **The summary** (`#wiz-summary`) on the Settings, Layout, Preview and Send steps: "5 parts,
  16 instances", then "<filament> · <profile>" with the chip "+<n> changes", then "<target
  name> · <nozzle> nozzle", where the target name is the printer's `name` or "Bambu Lab
  <model>" for a printer type. One line each, cut with "…" at 320 px, never wrapping.
- **Plate size** comes from the target's printer type with the nozzle chosen, from the
  catalog's entry ([the wider profile catalog](2026-12-15-wider-profile-catalog-design-details.md));
  this design holds no table of its own.
- **The line of figures** on the Layout step holds the sizes only, "340 × 320 mm, up to 340 mm
  tall, 12 mm apart", the built label before them dropped. The target is changed on the
  Settings and Send steps only; a change on the Settings step sets `target` and `nozzle`,
  applies the centre move below and redraws the plate.

## The printer choice at the Send step

- **Entries.** The supported printers from `GET /api/printers` by name, then the
  configuration's printer types for download under "For download", each row the model alone
  ("Bambu Lab X1 Carbon"). Two or more entries: a menu; one: plain text. Under the menu,
  "Nozzle chosen: <nozzle>" and, for a connected printer, "On <name> now: <fitted>" (amber
  when it differs) or "On <name> now: not reported yet"; for a printer not connected, "Last
  reported by <name>: <fitted>". In the Send step's menu a row whose fitted nozzle differs
  reads "Has a <fitted> nozzle, not the <chosen> chosen."
- **`supported(printer)`**, the one pure function, shared by the plate's target, the printer
  choice on both steps, the icon and the printer details, stated here once: true when
  `model_standing` is `seen` or `believed` and `model` is a printer type the catalog holds and
  offers at least one nozzle for; false otherwise (`model_standing` `model_not_known`,
  `not_in_catalog`, `two_nozzles` or `slicing_only`, or a model with no offered nozzle).
  The fitted nozzle never makes a printer unsupported. A printer that is not supported is left
  out of all four and shown only in the Printers section, on its screen and in the addition's result, with
  its line. Tested by a table with a row for every standing.
- **States** of a supported printer map from the printer object, first match wins, and the
  table names every `state` the printer object can hold: `nozzle` `null` ("Nozzle not known",
  can be chosen, Send off; the icon counts it as not free); `state` `not_heard_from` (Send off with the built
  line "Waiting to hear from Shop H2S.", the grey dot and "…"; counted neither free nor
  connected); `state` `offline` or `unreachable` (Not connected); `state` `sending`,
  `starting`, `preparing`, `printing` or `waiting_for_person` (Printing, with the built word of
  each, "Waiting for a person" in amber); `state` `not_understood` (the built grey dot and "?",
  Send off as built); `state` `free` (Free). `no_printer` never reaches the list. The mapping
  is a table test that fails on any `state` value of the contract it does not name. `model_standing` is
  [other Bambu Lab models](2026-12-15-other-bambu-models-design-details.md)' field, which
  owns its values; the words are its and the catalog's, copied into the page's text table,
  never rebuilt. A `model_standing` of `believed` changes nothing at the Send step; that design's
  first-prints line shows in the addition's result and on the printer's screen.
- **The Printing line** reads "<name> can take a new print once this one ends. PenguinSlicer
  does not queue prints." A user with a print on one printer may send another plate to
  another at once.
- **A filament that does not fit:** when the plate's catalog filament has no filament profile
  for the other printer's printer type with the nozzle chosen, that printer's row
  is greyed for this plate, reading "<printer name> · Not for <filament name>", with the
  catalog's tooltip sentence as the line; the plate's filament is never changed.
- **Takes the plate as it is:** the other printer's printer type with the nozzle chosen gives
  the plate configuration's two fields, its fitted `nozzle` matches the nozzle chosen (by diameter
  alone when it reports no flow), and its `for_plate.refusal` is `null` (filament sources).
  Then the page sends the same `slice` with the other `printer`.
- **The nozzle chosen across a change of printer** stays. When the catalog holds no such nozzle
  for the other printer's printer type (High Flow on an A1 or A1 mini), the change line is "A
  Bambu Lab <model> has no High Flow nozzle. Choose a nozzle for <name> on the Settings step."
  with Change settings, and nothing is sliced.
- **Slice for** reads the configuration again (as entering the Preview step does), writes a new
  plate configuration with the other printer type and nozzle and the Orca print settings the
  profile's Layers gives there, the same parts, placements and overrides, and opens the
  Preview step.
- **A change the other printer type and nozzle do not allow.** Before offering Slice for, the
  page asks the slice service's check of a profile's changes (the one the profiles design's
  details name, through the front server) for the other printer type and nozzle with the
  profile's changes and the plate's overrides; the table of settings' static bounds, already
  checked as typed, cannot tell printer types apart. Each refusal gives **Change settings**
  and one line, "<profile> sets <setting> to <value>. A <model> takes at most <limit>. Choose
  another nozzle or profile." (the setting's name from the table of settings, the limit from
  the check's refusal), the same sentence the Settings step shows. This check for one printer
  type and nozzle is the only place a printer's limit is checked before slicing; a save of the
  configuration never checks one (the profiles design's details, "Where a printer's limits are
  checked"). Which limits the check holds for each of Orca's printer profiles is settled while
  building (Orca's printer profiles hold machine limits such as the A1's 12,000 mm/s² acceleration, seen in Orca 2.4.2's files;
  none holds a bed temperature, so the mockup's "Bed temperature 120 °C is more than Alex's
  X1C heats, at most 110 °C." has no source and is not used). A fast wizard test with a fake
  check's refusal; a slice service test of each limit the build settles.
- **Fit.** The page's own placement check against the other plate, each instance moved by the
  difference of the two centres (`new = old − old_centre + new_centre`, plate millimetres). Any
  broken rule gives Lay out for. The check is the existing one
  (`contracts/scripts/make_nesting_plates.py`); no new rule.
- **Sliced plates per printer type and nozzle.** The stored plate gains `slices`, a map from
  the key of the two fields (`<printer>|<nozzle_flow>`) to the slice id, each kept under the
  two-hour rule as any sliced plate. Choosing an entry whose printer type and nozzle have a
  live slice uses it.
- **Go back to <previous name>** stands beside every change line that asks for work (Change
  settings, Slice for, Lay out for, and the nozzle the other printer type lacks), on the Send
  step itself, and restores the previous target and its slice from `slices`.
- **Lay out for** sets the target, applies the centre move and opens the Layout step. The status
  line adds "Laid out for <name>, chosen on the Send step." and **Go back to <previous name>**,
  which stay until a slice is accepted for the plate; Go back restores the previous target and
  placements. A new slice reads the configuration again first.
- **A failed slice** for the other printer type and nozzle: the Preview step's failure as built, with
  **Go back to <name>** restoring the previous target and its slice from `slices`.
- **The nozzle's line** (`send-step.js`), only once `slices` holds a slice for the target's
  printer type and the nozzle chosen: fitted `null`, "PenguinSlicer cannot check the nozzle until <name>
  reports it." / "Send turns on when it does. You can download the file now."; fitted
  differing, "<name> has a <fitted> nozzle. Fit the <chosen> nozzle." with **Slice for the
  <fitted> nozzle instead** when the catalog holds the fitted nozzle for the printer type (it
  sets `nozzle`, clears nothing else and opens the Preview step); fitted matching by diameter
  with `flow` `null`, the grey line "<name> does not report its nozzle flow. Check that it has
  a <chosen> nozzle." under the plate-clear line. Send turns on at the first status poll whose
  `nozzle` matches; the poll is the built one (every ten seconds), so the swap shows within
  about ten seconds of the printer's report. The relay's refusal `delivery.nozzle_mismatch`
  stays as the backstop and is shown, should it arrive, as the same amber line.
- **The free-printer line** shows when the chosen printer's `state` is not `free` and another
  printer that takes the plate as it is has `state` `free`; the first such by name.
- **The order of lines**, one table in the page (`send-step.js`), rows in the design's order:
  the nozzle's line, refusal (`for_plate.refusal`, the other-models design's storage-card
  refusals), state line, change line, free line, that design's signed-commands warning,
  plate-clear line (only while Send is on), the nozzle's grey line. Each row tested present
  and absent, and the order tested with all present.
- **The plate-clear line** is the built line, naming the printer: "Check that
  the plate of <printer name> is clear and <material> is loaded.", gaining
  ` (printer connector <connector name>)` after the printer's name when `GET /api/printers`
  lists more than one printer connector, then the built "Send starts the print at once." It
  keeps the word "plate", which there names the printer's own plate, not the user's work, and
  never places the printer "at" its printer connector. No sentence a user reads puts a printer
  connector's name in quotation marks; a fast test of the page's text table holds that.
- **The page's line `printer_chosen`** (new `what` of `POST /api/reports/failure`): sent when a
  user picks another entry, with `where` (`settings`, `send`), `from`, `to` (printer ids or
  `download`), `nozzle` (the nozzle chosen), `fitted` (the target's, or `null`), `outcome`
  (`same_slice`, `slice_again`, `lay_out`, `change_settings`, `kept_slice`, `download_only`,
  `redrawn`, `wait_for_swap`, `slice_instead`) and `slice`. It counts how often changing
  printers happens, how often the parts fit, and how often a swap is waited for. Not an error.

## The printer-status icon

- **The rules,** in the design's order, in a pure function of the supported printers and the
  user key, tested by table, with a printer that is not supported in every row's input and a
  supported printer whose `nozzle` is `null` (counted, never free). With one supported printer
  the icon is the built one, plus the word "Nozzle not known", grey, while its `nozzle` is
  `null` and its state would otherwise read Free. "The user's own print" is `current.sender.you` true on a printer whose
  `current` is not `null`. The latest sent is the largest `current.sent_at`.
- **The badge** shows when any printer's `last_ending` is news by the rule as built (12 hours,
  `NEWS_WINDOW_H`, exact time, not seen). `seen_endings` is keyed by ending id, so several
  printers need no change there.
- **The screen reader's sentence:** the summary ("2 of 3 printers are free."), then one sentence
  for each printer that is not free, then the news of any ending. A word up to "99 of 99
  free" is no longer than "Not connected", which fits the narrowest panel.
- **The printer details:** rows of the supported printers from `GET /api/printers`; a row opens
  the printer details for that printer object, less the pairing form, Unpair and the two
  connection fields, with the second line "<model> with a <fitted> nozzle · Printer connector:
  <name> · Serial number ending <serial_end>" ("with a … nozzle" left out while `nozzle` is
  `null`) in place of the built serial number's end and address. The details' foot has no
  link; with no supported printer, the built "How to pair a printer" opens the configuration
  area on the task Add a printer connector.
  A printer whose `serial_end` is `null` (the printer of the upgrade whose paired-printer
  record held no serial) shows no "Serial number ending" part, here and on the printers'
  screen, and the warning of one printer on two printer connectors cannot compare it; removing
  it and adding it again gives it one.

## The Printers section

The frame, the entry point and the section **Printers** are
[editing an Onshape group's configuration](2026-12-15-editing-a-groups-configuration-design-details.md)'s.
This screen reads `GET /api/printers` and writes through the routes below; it is not part of the
configuration document and does not go through the configuration's save.

- **Names.** 1 to 40 characters after trimming, none a control, format or direction character;
  unique among the Onshape group's printer connectors in state `paired` (for a connector) or
  printers in state `adding` or `added` (for a printer), compared after trimming and Unicode
  case folding. A record `removing` or `ended`, and a connector record `removed`, count toward
  no name and no limit. The relay checks against the records it holds, in one process; two
  relays during a deploy's overlap can each accept one name, and nothing repairs it (the id is
  the identifier).
- **The addition's fields** keep their values in the tab's memory only, never the browser's
  storage, until the result `applied` or the tab closes. At the press the page makes the
  addition id (`c` + 16 lowercase hex from the browser's cryptographic generator) and sends it
  with the first request and every repeat. A lost answer, a lost request or a repeat therefore
  reaches the same addition: the relay answers it with the same printer id. A result other
  than `applied` ends the addition but leaves the fields, so Add printer again makes a new
  addition id and sends the same values. While an addition has no result, the tab resends it
  (same `addition`, the values) when its first answer did not arrive, or when two status
  answers in a row lack it, by the one retry policy's waits, until 10 minutes after the press.
- **Result sentences** name no value, so they read the same after a reload and for another user
  looking at the screen. A result shows in the tab that asked until it closes, and to every
  user of the Onshape group in `GET /api/printers`'s `additions` for 10 minutes *proposed* from
  the moment the result was written (`result_at`), whatever the record's state, so a reload
  within that time still shows it, even while its printer connector is away.
- **A printer that may be on two printer connectors:** the page compares every pair of the
  Onshape group's printers in `GET /api/printers` and shows the design's amber line under both
  when `model` is equal and not `null` and `serial_end` is equal and not `null`. Nothing is
  refused and the relay checks nothing. An addition's record has no `model` until its printer
  connector's first sync lists the printer, so the line after "Added" appears once the model is
  known, which may be a poll after the result `applied`. Tested by table in the page's fast
  suite.
- **What `GET /api/printers` lists:** `printers` holds records `added` only; `additions` holds
  records `adding`, and every record whose `result_at` is within the last 10 minutes, whatever
  its state (`removing` included); `removed` holds the
  id, name and remover of each record `removing` or `ended` by removal in its lifetime, for the
  page's sentences; a record `removing` or `ended` is never in `printers`.
- **A sender's name only when PenguinSlicer knows one.** The Printing row, the removal
  question's line for a print going and the connector removal's lines use `current.sender.name`
  when the print is a delivery job of PenguinSlicer's; for a print seen at the printer with no
  delivery job (`current.sender` `null`), the row reads "<name> · Printing 61%" and the line
  "The print on it keeps printing, but PenguinSlicer stops following it." (or "The print on
  <name> keeps printing, …" under a connector's removal). Tested by table with both.
- **A printer that is not supported** shows its line from the page's text table under its row;
  the addition's result `applied` for it replaces "Everyone in <group> can now send to it." with
  that line. For a `model_standing` of `believed`, other Bambu Lab models' first-prints line
  follows the result and stands under the row.
- **Above and beside the fields**, [other Bambu Lab models](2026-12-15-other-bambu-models-design-details.md#the-guide-pages)'
  sentence and its links to the guide page, which says where each value is on each family's
  screen (the H2S's places seen: Settings, then LAN Only, Thu 2026-12-03; Settings, then
  Device, believed). The page itself explains nothing of the printer.
- **The Printers section's rows** (as the mockup's `renderPrinters`): a connector row "<name>"
  with "Printer connector · Online" or "Printer connector · Offline since <time>"; under it each
  printer, "<name>" with "Bambu Lab <model> · <state word> · <n> nozzles" ("1 nozzle"), or the
  amber line of a printer not supported, and the amber line of one printer on two printer
  connectors. A supported printer whose fitted nozzle the catalog does not hold keeps its
  model, state and count of nozzles here (the line is on its screen); the mockup's rows for
  such a printer come from an earlier text. Then "Add a printer to <connector>"; then "Add a
  printer connector"; then "For download", its rows (the model and the nozzle a new plate
  starts with, "Bambu Lab X1 Carbon, 0.4 mm standard nozzle", as the mockup and the history
  line read it; the Settings and Send steps' menus name the model alone) or "None. Add a
  printer type to slice for a printer PenguinSlicer does not send to.", each row's Remove
  opening "Remove Bambu Lab <model> from For download?" in the row; "Add a printer type for
  download", off once For download holds every printer type the catalog offers, with the
  tooltip "For download already holds every printer type PenguinSlicer offers." (*proposed*
  `DOWNLOAD_ALL_ADDED`; a wizard test with the fake catalog's printer types all added). The
  document's bound of 10 is never reached from the page: the catalog offers nine.
- **A printer's line under its title** (as the mockup's `renderPrinter`): "Printer on
  <connector>", then " (offline since <time>)" while its printer connector is offline (the
  connector row's "Offline since <time>", lower case), then " · Bambu Lab <model>", " · <state
  word>" for a supported printer, and " · Serial number ending <serial_end>" until the three
  values show. A wizard test for the connector online and offline.
- **A printer's form** (`printer-screen.js` *proposed*): the draft is `{name, nozzles,
  access_code: null, address: null}`; `dirty()` when the name differs, `nozzles` differs from
  the record's in content or order, or a non-blank access code or address is typed. Save
  sends one `PATCH /api/printer/printers/<id>` with only what changed (`name`;
  `nozzles_added` and `nozzles_removed`, each a list of nozzles, never the whole list) and,
  when typed, one connection change (`access_code`, `address`) as built, under the same press;
  the record's write answers at once, the change's result word later. The `PATCH` carries the
  press's id (*proposed* `save`, the editing design's save identifier's form), so a repeat
  after a lost answer is recognised and writes nothing twice; the connection change carries
  its built `id` on a repeat, as built. Idle note: "Only <connector> keeps it."; while typing:
  "PenguinSlicer passes it to <connector> and does not keep it."

  **The second part's sentences**, under the field, from the built change's state and result
  words and the route's refusals (`contracts/wizard-front-server.md`, `connection_change`;
  `contracts/relay-caller.md`, a connection change in the relay's memory), each the built
  sentence of `wizard/src/outage-sentences.js` with "the printer" replaced by the printer's
  name and "the printer connector" by the connector's name, never in quotation marks. "Stays
  dirty" means the field keeps what was typed, "Changes not saved" shows and Save is on for
  that field alone; the name and nozzles, once written, stay saved in every row.

  | Built word | Sentence (access code; the IP address's as built, with the names) | Field |
  |---|---|---|
  | state `sending`, connector online | "Sending the new access code to <connector>." | Clean, waiting |
  | state `sending`, connector offline | "<connector> is offline. PenguinSlicer will keep trying to send the new access code for 10 minutes. Start <connector> on its computer to send it sooner." | Clean, waiting |
  | state `collected` | as `sending` online, until a result | Clean, waiting |
  | state `done`, result `applied` | "<name> accepted the new access code." / "<name> is connected at <address>." | Clean |
  | result `rejected` | "<name> rejected that access code. Read the access code on the printer's screen again and enter it." | Stays dirty |
  | result `pending` | "PenguinSlicer cannot connect to <name> right now. It will try the new access code as soon as the printer responds." | Clean, waiting |
  | result `address_silent` | "PenguinSlicer could not find a printer at <entered>." "It is still using <address>." "Read the IP address on the printer's screen again and enter it." | Stays dirty |
  | result `address_other_serial` | "The printer at <entered> has a different serial number, ending in <other>." "PenguinSlicer is still using <address>." "Read the IP address on the screen of the printer whose serial number ends in <other> and enter it." | Stays dirty |
  | result `not_this_printer` | as `address_other_serial`, without the other serial's end | Stays dirty |
  | state `not_collected` | "<connector> stayed offline, and the new access code was not sent. Start <connector> on its computer. Then enter the access code again." | Stays dirty |
  | state `forgotten` | "<connector> restarted before it could try the new access code. Enter the access code again." | Stays dirty |
  | state `too_old` | "<connector> is too old to take changes from this page. Restart it on its computer, then enter the change again." | Stays dirty |
  | another user's change replaced this one | "<user> entered a new access code at <time>, after yours. Yours was not sent." | Stays dirty |
  | refusal `404 delivery.printer_unknown` | the built sentence, "This printer is no longer in this Onshape group." "Choose another printer." | Form closes to the Printers section |
  | refusal `409 delivery.connection_change_unavailable` | as `too_old` | Stays dirty |
  | refusal `422 delivery.access_code_invalid` / `delivery.address_invalid` | the built sentence under that field | Stays dirty |
  | refusal `429 delivery.rate_limited` | the built sentence, with its wait | Stays dirty |

  The `<address>` and `<entered>` of the IP address's rows are the values the page holds in
  the form's memory (the fetched one and the one typed), never values from the server, which
  sends no address. **A wizard test** saves a form whose name and nozzles are written and whose
  access code is refused (`422`) and then rejected (`rejected`): the green message and the
  history lines show, the field keeps its value with its sentence, "Changes not saved" shows,
  and a second Save sends only the connection change. Each row above is a table test of the
  page's text table.
- **The list of nozzles.** `nozzles` in the printer record (1 to 8 *proposed*; an empty list
  only before the first report): the relay writes the first report's nozzle into an empty
  list, and the upgrade writes the paired-printer record's last reported nozzle, or nothing;
  a reported nozzle whose `flow` is `null` is written as standard, as `defaultNozzle` reads
  it. A `PATCH` applies its removals and then its additions to the list as the record holds
  it at that write (conditional on the record's marker, read again on a lost race): a nozzle
  added that the list already holds, or removed that it no longer holds, changes nothing and
  writes no history line, so two users adding at once both keep their nozzle and a retried
  `PATCH` is harmless. It is refused `422 delivery.nozzles_invalid` when the result would be
  empty, a diameter is not 0.2, 0.4, 0.6 or 0.8, or a flow is `high_flow` at 0.2 mm: the
  relay checks only what it can know without the catalog, and which flows a printer type has
  is the page's, from the catalog's entries (a 0.2 mm nozzle standard only rests on Orca's
  `Plater.cpp`, read on the web, believed; Orca's files carry both flows for it). The page
  prevents each (Size and Flow menus from the catalog's entries for the printer type; Remove
  off on the last row with "A printer has at least one nozzle."; a repeated row refused with
  "<name> already has a <nozzle> nozzle."). The lines above the rows: `nozzle` `null`, "<name> has not reported the nozzle
  fitted now. PenguinSlicer reads it when <connector> reaches the printer."; a fitted nozzle
  not in the list, "<name> reports a <nozzle> nozzle fitted now. It is not in this list."
  (for a printer not connected, "<name> last reported a <nozzle> nozzle. It is not in this
  list."); a fitted nozzle the catalog does not hold for the printer type, the catalog's line
  ([the wider profile catalog](2026-12-15-wider-profile-catalog-design.md#rows-for-the-printer-choice));
  the fitted row is marked "On <name> now", or "Last reported by <name>" when not connected; a
  row matching a fitted nozzle with no flow adds ". It does not report the flow." to the mark.
  Each nozzle the write actually added or removed is a history line `{"what": "nozzle", "how":
  "added" | "removed", "name": <printer name>, "nozzle": {...}}`, read "Added a 0.4 mm
  standard nozzle to Shop H2S." and "Removed the 0.6 mm standard nozzle from Shop H2S.", so
  each line is true of what that user did. A rename is "Renamed the printer Shop H2S to Garage
  H2S." and is last write wins.
- **The three values fetched for a printer's screen.** Each time the screen opens (not again
  after its own Save), the page sends `GET /api/printer/printers/<id>/values`,
  marked as every printer request. The relay checks the printer record is `added` in the
  asker's Onshape group, writes the line `printer_values_asked` (`group`, `printer`,
  `connector`, `user_key`, `user_name`; then `outcome`, one of `shown`, `not_connected`,
  `no_answer`), and with the printer connector online and holding the ability
  `printer_values` puts `{"ask": <id>, "printer": <id>}` in the connector's next sync answer's
  `values_asked` (the one name, here and in the contract below). The ask id is the relay's,
  `v` + 16 lowercase hex *proposed*, held in that relay's memory only. **The wait** is until the
  connector's next sync, at the built rhythms (`delivery/README-details.md`, the connector's
  rhythms): an idle connector's held sync is answered at once, so about a second; while it
  takes a delivery job, a sync each second; while one of its printers prints or holds a paused
  print, every 10 s (`SYNC_PRINTING_SECONDS`); with a relay that does not hold, every 5 s. The
  connector answers on its next request, `POST /api/connector/printer-values`,
  `{"ask", "printer", "values": {"serial", "address", "access_code"}}` read from its settings
  file, or `{"ask", "printer", "missing": true}` for a printer it does not hold. The relay
  hands the values to the waiting page request, held at most 15 s *proposed*
  (`RelaySettings.values_wait_s`), and keeps nothing: no store, no line field, no Sentry
  attribute. **An answer reaching a relay that holds no such ask** (the other relay of a
  deploy's overlap, a relay started since, a request already gone) is answered `404` and
  dropped, with the line `printer_values_dropped` (`group`, `connector`, `printer`, `ask`,
  `why` `no_ask`), never a value. The page answer is `200 {"serial", "address",
  "access_code"}`; `409 delivery.connector_offline`; `409 delivery.connector_needs_restart` at
  once for a connector without `printer_values` (an older connector: the relay puts no ask);
  `504 delivery.values_no_answer` after the wait. **Five cases on the page:** asking, "Asking
  <connector>…"; shown; not connected, "These cannot be shown while <connector> is not
  connected."; needs a restart, "<connector> needs a restart to take PenguinSlicer's update.
  Restart it on its computer, then try again." with **Try again**; no answer, "<connector> did
  not answer." with **Try again**, which sends a new request. No answer covers a front server
  that stopped while the request waited (the page's request ends without an answer, read as no
  answer) and the two relays of a deploy each holding half the exchange. The request lives only in the relay's memory; neither the relay nor the front server
  retries it, and the page does not either until Try again.

  **What holds "never kept, logged or sent to Sentry":** (1) the front server's log withholds
  the whole body of both routes (not only fields named `access_code` or `serial`, since
  `address` is not otherwise withheld), and its request lines for them carry no body;
  (2) Sentry's never list drops fields named `serial`, `address` and `access_code` at any
  depth, and the relay counts the fetched values, and an addition's or a change's typed
  values, among `values_in_hand()` while they pass, so the gate replaces them in any free
  text (an exception's message among it); `values_in_hand()` no longer takes a paired-printer
  record's whole serial (the records hold none): it takes what passes through memory, the
  typed and fetched values, and nothing from the store, which this design amends in
  `contracts/relay-caller.md`'s "What the front server's Sentry sender reads"; (3) a test
  plants made-up values in the connector's answer and in an addition, has the relay raise an
  exception whose message holds them while they pass, and searches the store, every line
  written, the printed output and the Sentry stand-in's records for them. The page holds the
  three in the form's memory only, drops them when the screen closes or the Onshape group
  changes, never writes them to storage, a report or a line.
- **The tasks' words** (as the mockup's `renderPair` and `renderAddPrinter`): Add a printer
  connector, under "A new printer connector for <Onshape group>", the steps "On a computer on
  the same network as the printer, run the printer connector. How to run it" and "Type the
  code the printer connector shows.", the fields **Code** and **Name for this printer
  connector**, Pair; a taken name "Another printer connector of this Onshape group is named
  <name>." / "Choose another name."; paired: "The printer connector <name> is paired. Add its
  printers next." Add a printer, under "A new printer on <connector>": the other-models
  design's sentence and its two links, **Name**, **Serial number** ("A serial number has 8 to
  32 letters and digits." under it while it does not), **IP address**, **Access code**, Add
  printer ("Adding…" while it runs), "<connector> is connecting to the printer." with the
  spinner; the results below with the connector named without quotation marks, as the
  mockup's configuration screens name it; the added printer's success lines: "<name> is
  added. Everyone in <Onshape group> can now send to it.", the first-prints line for a
  believed model, "It reports a <nozzle> nozzle, now in its list of nozzles. Add its other
  nozzles on its screen.", and the warning of one printer on two printer connectors.
- **Moving a printer connector to another computer:** the printer connector's screen in the
  Printers section links the guide
  page [the printer connector](../guides/printer-connector.md) at a new section, "Moving the
  printer connector to another computer", to be written: stop the printer connector on the
  old computer; copy its folder's settings file to the same place on the new computer; start
  it there; pair it again from Add a printer connector with the same name. Its id travels in
  the file, so the pairing keeps its printers by the rule for pairing the same id again
  (rule 9 below); nothing is typed again. The old copy is then deleted, since it holds the
  access codes.
- **History.** On a pairing, a rename, a removal of a connector or a printer, and an addition
  reaching `added`, the relay calls the caller's history writer (below), and the front server
  writes an entry in the configuration's history: `document` `null`, `revision` `null`,
  `put_back` `null`, `lines` `[{"what": "printer" or "printer_connector", "how": "added",
  "renamed" or "removed", "name", "old_name"?, "connector_name"?}]`. Never offered for Put back;
  counted in the 100 kept. **Written once (*proposed*):** the write that makes the change also
  stores, in the record, the entry to be written, `history_due` (its identifier, made by the
  relay in the editing design's save identifier's form, 20 characters of `[a-z0-9]` from a
  cryptographic generator, so the history routes accept it and every entry has Download; its
  user and its lines, `old_name` included); the relay calls the writer with it
  at once and again at any repeat of the change and every tick until the writer answered, then
  clears the field. The writer recognises an identifier already written and writes nothing, as
  it does for a save repeated, so a restart between the record's write and the entry's loses
  nothing and two relays write one entry. A record with nothing in `history_due` gets no
  entry: printer records ended by a connector's removal (the connector record's entry names
  them), and records ended by expiry or a failed result (never added). Two changes in a row each
  store their own entry; a change made while one is due adds its entry beside it. Removing a
  printer connector is one entry: a line for it and one for each of its printers. Removing a
  printer still `adding` is an entry "removed". A failure to write is the editing design's
  `configuration_history_failed` line, fails nothing, and is tried again as above.

## When things fail: error codes and results

New codes, each with its example under `contracts/examples/to-be-built/wizard-front/` and a test
that produces it on purpose; each passes `check_user_words.py`
([the error report](../../contracts/error-report.md#printer-deliverys)).

| Code | Status | On | `retryable` | Sentence (message, then remedy) |
|---|---|---|---|---|
| `delivery.connector_name_taken` | `409` | pair, rename connector | false | "Another printer connector of this Onshape group is named Shop." "Choose another name." |
| `delivery.printer_name_taken` | `409` | add, rename printer | false | "Another printer of this Onshape group is named Garage H2S." "Choose another name." |
| `delivery.name_invalid` | `422` | pair, add, renames | false | By the rule broken: "A name has 1 to 40 characters." "Type a shorter name." / "A name cannot be empty." "Type a name." / "A name cannot hold that character." "Type the name again without it." |
| `delivery.serial_invalid` | `422` | add | false | "A serial number has 8 to 32 letters and digits." "Copy it again from the printer's screen." |
| `delivery.connector_unknown` | `404` | add, rename connector | false | "This printer connector is no longer in this Onshape group." "Look at the list of printers again." |
| `delivery.connector_offline` | `409` | add, a printer's three values | true | "The printer connector Shop is offline." "Start it, then press Add printer again." (for the three values, the page's own sentence "Shop is not connected, so these cannot be shown.") |
| `delivery.nozzles_invalid` | `422` | a printer's form | false | "A printer has at least one nozzle, each of a size and flow PenguinSlicer slices for." "Look at the list of nozzles again." (the page prevents every case) |
| `delivery.values_no_answer` | `504` | a printer's three values | true | "Shop did not answer." with Try again on the page (remedy "Try again in a moment.") |
| `delivery.printer_removed` | final report of a delivery job | its printer, or its printer's connector, removed | false | By how far the job had gone, from the job's record at the ending's own conditional write: no start granted at the gate, "Sam Rivera removed Garage H2S before the print started." "Choose another printer, then send again."; a start granted and the print not yet seen, "Sam Rivera removed Garage H2S as the print was starting." "Check the printer's screen to see whether it started."; the print seen, "Sam Rivera removed Garage H2S, and PenguinSlicer no longer follows this print." "Check the printer's screen to see how it ends." `detail` names which (`not_started`, `starting`, `printing`). For a removed connector, "Sam Rivera removed the printer connector Alex's house" stands for "Sam Rivera removed Garage H2S" |
| `delivery.stop_after_removal` | the print stop's result | a print stop not yet taken by the connector when its printer was removed | false | "Sam Rivera removed Garage H2S before the stop reached it." "Stop the print on the printer's screen." |
| `delivery.printer_was_removed` | `404` | send, rename printer, add (a repeat whose record is `removing` or `ended` by removal) | false | "Sam Rivera removed Garage H2S." "Choose another printer, then send." (for a rename or add, "Look at the list of printers again."); carries the printer's id so the page drops it from its menu at once |
| `delivery.too_many_printers` | `409` | add | false | "The printer connector Shop already serves 10 printers." "Remove one before adding another." |
| `delivery.too_many_connectors` | `409` | pair | false | "This Onshape group already has 20 printer connectors." "Remove one before pairing another." |
| `delivery.printer_not_named` | `409` | send without `printer`, several printers | false | "This Onshape group has several printers, and this page did not say which." "Reload the page to choose a printer." |
| `delivery.connector_needs_restart` | final report of a delivery job; `409` of a send to such a printer connector's printer; `409` of a printer's three values, at once, from a printer connector without `printer_values` (variant `values`) | not started at the upgrade; the printer connector cannot be asked | false | "The print did not start, because the printer connector needs a restart to take PenguinSlicer's update." "Restart the printer connector on its computer, then send again."; for the three values "The printer connector Shop needs a restart to take PenguinSlicer's update." "Restart it on its computer, then try again." |

`delivery.printer_unknown` (`404`) gains the routes that name a printer it has no record of
(send, rename), and its built sentence, which uses the retired word "paired" and the printer
details' remedy, becomes "This printer is no longer in this Onshape group." "Choose another
printer." `delivery.not_paired` keeps its meaning, its sentence reworded to "No printer is
paired with this Onshape group yet." (the editing design's list of built sentences).
No removal answers `404`: an unknown or already removed printer or printer connector answers
`200` (below). `delivery.already_paired` and `delivery.unpair_while_printing` are retired
with their routes. `delivery.not_paired` stays for a send when the Onshape group has no printer
at all. No removal is ever refused for a print: a removal ends each live delivery job on the
printer (or on each printer of the connector) with the final report `delivery.printer_removed`,
an ending of its own beside `given_up`, and writes no last ending for that printer. A removal
whose write the store refuses is `StoreUnavailable`, answered as every relay call (the
service's two sentences for a failure of the service); the printer stays on the page, which
drops it only once the server answered `200`.

**No refusal of an addition holds any part of a typed value:** no error report, `detail` or
line of `delivery.serial_invalid` or of a `422` for an IP address or an access code names the
value, its length or its characters.

**An addition's results**, in the sync body's `connection_changes[].results.add`, then in the
page's `additions[].result`:

| Result | When | Sentence |
|---|---|---|
| `applied` | added, or this addition's printer id already held with this serial | "Garage H2S is added. Everyone in <group> can now send to it." |
| `rejected` | the printer refused the login | "The printer rejected the access code." "Check the access code on the printer's screen, then press Add printer again." |
| `address_silent` | nothing passed the serial check within 15 s and no certificate was read | "Nothing answered at that IP address within 15 seconds." "Check the IP address on the printer's screen, and that the printer is on." |
| `address_other_serial` | a certificate with another serial was read | "The printer at that IP address has another serial number." "Check the serial number and the IP address on the printer's screen." |
| `already_added` | this serial is held under another printer id | "The printer connector Shop already has this printer, as Garage H2S." (`existing`, that id) |
| `not_accepting` | the typed serial's certificate was read, then the status port refused or no first status came within 20 s | "The printer answered, but the printer connector could not connect to it." "Check that LAN Only Mode and Developer Mode are on." |
| `not_added` | 10 minutes from the press (the addition's `asked_at`, never moved by a repeat), with no result | "The printer connector Shop did not finish adding Garage H2S within 10 minutes." "Press Add printer again." |
| `removed` | the record became `removing` before a result (a user pressed Remove) | "Sam Rivera removed Garage H2S before it was added." "Add it again to send to it." |

No `pending` for an addition (`pending` stays a result word of a connection change, as built).
No other serial's characters travel for an addition (the outage's `other_serial_end` is
retired; a connection change keeps its built `other_serial_end`, four characters, which the
page may show). The relay drops an
addition's `values` when the connector collects it (as it does for a change,
`service.py:2806`), so "at most 10 minutes" means "until collected, at most 10 minutes".
Every result is written into the printer record (`result`) by whichever relay hears it, so the
page learns a `rejected` reported to the relay that does not hold the addition.

**The outage case `connector_needs_restart`**, the tenth: the printer's connector synced without
the ability `several_printers`. The relay sends it with the state `offline` while the printer
connector is online. "The printer connector <name> needs a restart to take PenguinSlicer's
update." "It keeps its pairing and its printers. Until it restarts, PenguinSlicer cannot send to
<printer> or show its state."; its one step, "At the computer running the printer connector
<name>, restart it.", links "How to restart the printer connector" to the guide page's section
"After the update: getting your printer back"; the Send step says "Send is off until the printer
connector is restarted on its computer."

**The steps of a printer of the list** point to the printer's screen in the configuration's
Printers section wherever the steps of a printer that cannot be connected to say "below" (the
fields to change the access code or the IP address, and Unpair this printer, which the printer
details of the list do not draw): for example "Enter it in the configuration's Printers section:
open it with the gear and choose Shop H2S. Press Change beside the access code, type it and press
Save.", and a printer whose serial number is gone is removed there and the printer at hand added.

## Two users at once

- Records carry `revision` (an integer, from 1, one more at each write), for the relay's own
  conditional writes only (`if_marker`, `if_absent`, as built). **A rename is last write wins:**
  it sends no `based_on`, is never refused because the record changed, and the record keeps
  `renamed_by` and `renamed_at`; each rename is a history entry, and the page shows the name
  the server answers. This is simpler than a refusal and cannot refuse a rename because of an
  unrelated write (a print ending, a mark of the relay's own). `delivery.record_changed` is not
  used.
- Additions are held per connector, at most 5 at once *proposed*; two additions are independent.
  The connector checks them one at a time, off its sync loop; the second of one serial gets
  `already_added`.
- A connection change stays one per printer, the later replacing the earlier. As built
  `_changes` is keyed by the Onshape group alone (`service.py:2938`); it becomes keyed by
  `(group, printer)`.

## Adding and removing across a restart

**The printer record's `state`:** `adding`, `added`, `removing`, `ended`. The connector
record's `state`: `paired`, `removed`. The store is the one truth both relays of a deploy's
overlap share: every check below that decides a write, a hand-out, a start or a refusal reads
the record from the store at that moment, whichever relay acts, never a yes kept in memory
(as built, `paired_connector` answers from memory while no other relay may write; that
shortcut is not used for these records). Memory holds only the typed values passing through.
Every change of `state` is a write conditional on the record's marker; a write that loses
reads the record again and acts on what it finds, so of two transitions decided at once,
exactly one wins.

**What is fixed and what is the builder's.** The design's requirements ("Adding and removing
hold through restarts and a network that comes and goes") and the table of required orderings
below are the fixed part: the build is held to them. The rules 1 to 11 are *proposed*: the
simplest technique found that meets them, the builder's to settle while building, provided
every ordering of the table passes. The names and shapes that pass between components (sync
fields, answers, record fields) are fixed in the contracts at build time, not here.

1. **`add_printer(asker, connector, name, values, addition)`.** The printer id is made from the
   page's addition id: `p` + the first 16 hex of SHA-256 of `<group> <addition>`, so a repeat
   of the same press names the same record. The relay reads that record **first**; when it
   exists, the answer comes from it alone, the request's name and connector are ignored, and
   its values are held only if none are held:
   - **`adding`, same addition:** holds the values if it does not already and answers `202`
     with the same ids; `asked_at` is not moved (one id is one press: the 10 minutes run from
     the first request, so a repeat can never stretch them);
   - **`added`:** answers `202` with the result `applied`, holds nothing, even with the
     connector now offline;
   - **`removing` or `ended`:** answers with the record's result (`not_added`, a failure word,
     or `404` `delivery.printer_was_removed` when a user removed it), holds nothing.

   Only when the record is **absent** do the other checks apply: the connector record is
   `paired` and online (a sync within `online_s`, 120 s), else `delivery.connector_unknown` or
   `delivery.connector_offline`; the name is free (a repeat never meets its own record here);
   the limits. Then it writes the record `adding` (`if_absent`; `addition`, `added_by`, `name`,
   `connector`, `serial_end` from the typed serial, `asked_at` once), holds the values and
   answers `202 {"addition", "printer"}`. A refused write raises `StoreUnavailable`, answered
   as every relay call (`_uncounted_on_store_failure`, as built), and holds nothing.
2. **Handing out.** A relay puts an addition in a sync answer only while it holds the values
   and the record, read from the store for that answer, is `adding` and names that connector;
   otherwise it drops the values.
3. **The connector** checks additions off its sync loop, one at a time, and holds one check per
   addition id: the same addition handed out again (by the other relay, or after a repeat) is
   ignored while collected, and one whose printer it already holds with the same serial answers
   `applied` at once, never `already_added`. **Every sync body lists in `checking` each
   addition collected and neither reported nor abandoned,** waiting behind another check or
   being checked, so the relay keeps sending `forget` until it is gone. Each collected addition
   is tagged with the token it was collected under. On success it goes to the settings file's
   one writer (rule 10), which writes it only if its id is not among the ids forgotten in this
   run and its token is the one held now, and then it reports `applied`. A `forget` naming it,
   a removal word for the connector's pairing (rule 8), or any change of token (a `401`, a new
   pairing) abandons it and every other collected addition: nothing written, no result; the
   page's addition then ends `removed` or `not_added`. It checks the typed serial against the
   certificate and, for a change, against its own settings file's serial. An addition whose
   serial matches a printer it keeps as unknown to PenguinSlicer (rule 11) replaces that entry.
4. **Completion.** A sync of the record's own connector that lists the printer id in
   `printers` (the connector lists every printer it holds, every sync), or that connector's
   result `applied`, writes the record `adding` to `added` (`added_at`, `result` `applied`),
   whether or not this relay holds the addition. A listing by another connector of the same
   Onshape group changes nothing and is logged (`printer_listed_by_other_connector`). Every other
   result (`rejected`, `address_silent` and the rest) is written into the record's `result` by
   whichever relay hears it, and the record goes to `removing` so the connector is told to
   forget anything it may hold under that id.
5. **Expiry.** At its tick, any relay that reads a record `adding` whose `asked_at` (the first
   request) is 600 s past writes it `removing` with `why` `not_added` and `result` `not_added`. Expiry and
   completion are both conditional writes on one marker, so exactly one wins; the page's result
   is the record's, never one relay's. When expiry wins over a printer the connector did add
   (its `applied` lost or late), the record's `forget` makes the connector drop it, and the page
   said "not added": both sides end without it.
6. **Removal of a printer**, at any time, whatever its or its connector's state, is **one
   decision written once**: the relay writes the record `removing` (`removed_by`, `removed_at`;
   `result` `removed` when it was `adding`; the history entry to write, `history_due`, below),
   then answers `200 {"removed": true}`. Everything that follows is **completed from the record**
   by whichever relay next reads it (that relay at once, any repeat of the removal, every tick,
   every sync of its connector), each step safe to repeat: each live delivery job on a printer
   whose record is not `added` is ended with `delivery.printer_removed`; the history entry in
   `history_due` is written and the field cleared; `forget` is sent. A restart between any two
   writes leaves the rest for the next reader. A removal of a record already `removing` or
   `ended`, or of no record, answers `200 {"removed": false}` and completes what is due; the
   page drops the printer only on `"removed": true` and otherwise reads the list again.
   - **The ending against the gate.** Ending a job and the start gate's grant are both writes
     conditional on the job record's marker, so of a grant and an ending decided at once on two
     relays exactly one wins: a grant that loses is a refusal (no start); an ending that loses
     reads the job again and ends it `starting`. The ending's `detail` (`not_started`,
     `starting`, `printing`) is read from the job record at the ending's own write.
   - From that write on, a send or rename naming the printer is `delivery.printer_was_removed`,
     and the start gate, which reads the printer record from the store at each ask, refuses any
     job on a printer whose record is not `added`. A print stop not yet taken ends with
     `delivery.stop_after_removal`.
   - Every sync answer to that connector carries `forget: [<printer>]` for each of its records
     `removing`, read from the store when the sync is answered, by whichever relay answers; a
     held sync is answered at once when its own relay writes a removal, else at the end of the
     hold.
   - The connector, on `forget`: adds the id to the ids forgotten in this run, abandons a check
     of it, has the writer remove it from the settings file and the file of the last
     connection, ends its link, drops any job of it and sends it no start, a yes from the gate in
     hand or not. Only a start already sent goes on, unfollowed.
   - **Settling.** The first sync of the record's connector that neither lists the printer nor
     names it in `checking` writes the record `removing` to `ended`, keeping only `printer`,
     `addition`, `name`, `connector`, `removed_by`, `removed_at`, `why` and `result`
     (`serial_end` and every other field cleared), and drops the relay's `remove` list of files
     for it (its files stay on the printer: the connector no longer holds its access code). A
     record `removing` stays until that sync, however long the connector is away.
   - A snapshot, a print ending or a print seen at the printer, reported for a printer whose
     record is not `added`, writes no record and shows on no page; its printer messages are still
     written to the log bucket, counted under the connector's own key.
7. **Ended records** are deleted 24 hours *proposed* after `removed_at` (or the end of the
   addition). The tab repeats an addition only until 10 minutes after its press, so no
   repeat can meet a deleted record and write it `adding` again.
8. **The connector forgets** a printer only on an explicit word naming it, and clears itself
   only on an explicit word that its pairing was removed, naming that pairing, which it checks
   against its own. Its settings file holds `pairing` (the Onshape group and `paired_at` of the
   pairing it holds), and each printer entry holds the `pairing` it was added or kept under. It
   acts only on the relay's own JSON body (as the contract does for a `404`), never on a page
   from a proxy or a challenge. When in doubt, it keeps:
   - **`forget` naming a printer id:** that printer is forgotten (rule 6).
   - **`403 {"error": "unpaired", "removed": true, "pairing": <paired_at>}`** answering a
     request made with the token it holds now, `pairing` equal to its own: it abandons every
     collected addition, forgets every printer of that pairing and its token, says on its screen
     that it was removed, and shows a new pairing code. Printers of earlier pairings that it
     keeps as unknown (rule 11) stay.
   - **A bare `403`** (no record names its pairing: a lost or restored record, a front server of
     before during a deploy's overlap): it keeps its token and every printer, says on its screen
     that PenguinSlicer did not recognise its pairing and that `pair` pairs it again, and tries
     again by the one retry policy, so a passing cause passes.
   - **`401 {"error": "repair"}`** (as built: its token verifies under neither of the relay's
     keys, before any record is read): it forgets its token as built, keeps every printer, and
     shows a new pairing code. A connector that was removed and one that was not do the same
     here; the answer to its next pairing (rule 9) tells them apart.
   - **Any other refusal, a `5xx`, a timeout:** nothing is forgotten.
   - **`pair` at its computer** does not clear printers; it makes a new pairing code and offers
     it with its earlier `pairing`, and refuses to start while `run` runs in another process.

   It applies `forget` before any addition of the same answer, and the relay never hands out an
   addition in an answer without every `forget` pending for that connector, so a printer removed
   and added again (a new id, the same serial) ends held once, under the new id. An answer that
   leaves a printer out changes nothing.
9. **Removing a connector:** `remove_connector(asker, connector, pairing)`, where `pairing` is
   the `paired.at` the page listed. A `pairing` other than the record's current one answers
   `200 {"removed": false}` and changes nothing, so a late repeat never removes a later pairing.
   Otherwise the relay makes **one write**: the connector record `removed` (pairing fields
   cleared, `removed_pairing`, `removed_by`, `removed_at`, `history_due` naming it and its
   printers), and answers `200 {"removed": true}`. The rest is **completed from that record** by
   whichever relay next reads it (at once, at a repeat, at every tick), each step safe to
   repeat: each printer record naming that connector and not `ended` is written `ended` (no
   `forget` is needed); each live job on those printers is ended as in 6; the history entry is
   written. From the write on, every route that takes a token whose claims name that connector
   and `removed_pairing` (the sync, the acknowledgement, the start gate, telemetry, a job's
   download) answers `403 {"error": "unpaired", "removed": true, "pairing": <removed_pairing>}`
   at either relay, read from the store; a held sync is answered so at the end of its hold,
   never `200` with a job. A token of any other earlier pairing gets a bare `403`. The record
   stays `removed`, with no time limit, until a new pairing of the same id in that Onshape group
   replaces it (a record left by a computer that never pairs there again stays; it is small).

   **Pairing again** (`pair_connector`). The offer carries the connector's earlier `pairing`
   (Onshape group and `paired_at`), if any. The relay reads that record and the record of this
   id in the Onshape group being paired into, and the answer that gives the token says:
   - **This id's record in this Onshape group is `paired`** (a key change, a `401`, `pair` run
     at a healthy computer): the new pairing replaces it (conditional on its marker), its
     printers' records stay `added` under this connector, and the answer names them in `kept`;
     the connector keeps them (their `pairing` updated) and the old token is refused after it
     by its `paired` claim, as built.
   - **The earlier pairing's record is `removed` with that `removed_pairing`:** the answer says
     `earlier_removed: true`; the connector abandons every collected addition, clears every
     printer of that earlier pairing first, and starts empty; a `removed` record in this Onshape
     group is replaced by the new pairing.
   - **Neither** (no record of the earlier pairing, as after a lost record or a restored state
     bucket; or the earlier pairing was in another Onshape group and is still `paired` there):
     the connector keeps the printers not named in `kept` as unknown to PenguinSlicer (rule 11).
     A record still `paired` in another Onshape group stays, Offline there, its printers still in
     the settings file.
   - **At the first sync of the new pairing**, a record `added` for this connector in `kept`
     that the sync does not list (its settings file lost or replaced) is written `ended` with
     `why` `not_on_connector` and listed under `removed` as "Garage H2S is no longer on the
     printer connector Shop. Add it again.", so no printer stays on the page that is in no
     settings file.
10. **One writer of the settings file.** In the connector one writer owns the printers list and
    writes the file whole (mode 600) after each change it is given: an addition, a `forget`, a
    followed IP address, a change of access code, a new token or pairing. No other code writes
    the file, and `pair` refuses while `run` runs (a lock in the connector's folder), so no write
    puts back a printer just forgotten or drops one just added.
11. **A printer unknown to PenguinSlicer.** A printer the connector holds whose id the relay has
    no record of (after a pairing that found no record of the earlier one, or a restored state
    bucket) is kept, never connected to for printing, and listed on the connector's screen as
    "PenguinSlicer has no record of the printer Garage H2S. Add it again on the page, or
    delete this printer connector's folder to remove its access code.", with the line
    `printer_unknown_to_relay` and a Sentry error by the printer's id, in the Sentry design's
    fixed fields. The page shows nothing for it. Adding the same serial again replaces it (rule 3).

**Tests: the orderings required** (printer delivery's fast suite, `delivery/tests/`, the real
connector run loop and the relay on one fake clock, the store in memory shared between two
relays, the page's requests made by a fake tab, and a fake network between them that holds,
drops or repeats each request and each answer until the test says; no test waits on a real
interval). This table is fixed: the build is held to it whatever technique it settles on.
Each test releases the events in one stated order and ends with: the printer in both the
records and the settings file, or in neither, or kept on the connector as unknown to
PenguinSlicer only in the cases rule 11 names (and then shown on no page); no printer on the
page that is in no settings file; no access code written after the removal reached the
connector; no record `removing` once its connector has been heard from or removed; one
history entry for each change; the page's result true; and no start sent after the removal
reached the relay that answered the gate or the connector.

| For | Events put in order |
|---|---|
| An addition | A new relay replaces the old (a) before the connector collects it, (b) after collection and before the result, (c) after `applied` and before the next answer; each with the tab's resend before and after the connector's next sync |
| An addition | The connector restarts at (a), (b) and (c); the connector restarts and a new relay replaces the old, in both orders |
| An addition, one press (rule 1) | The page's request lost (the tab sends it again: one record); the relay's `202` lost, the same request sent again with the same addition id (one record, one printer, the result `applied`); the request repeated after `applied`, with the connector now offline (answered `applied`); a repeat at minute 9 (`asked_at` unmoved, expiry at minute 10); a repeat with another name or connector (ignored); the request repeated at the other relay during the overlap; the sync carrying the addition lost; the sync answer carrying it lost; the sync reporting `applied` lost and sent again |
| An addition, never half done (rules 4, 5) | The connector's network lost after collection and back after 10 minutes (the record expired: the connector drops the printer it wrote, the page shows `not_added`), and after 2 minutes (added); the store refusing the `adding` write; the tab closed before collection, then a deploy (`not_added` after 10 minutes, nothing held anywhere) |
| An addition, expiry against completion (rule 5) | `applied` reaching relay B as relay A writes the expiry, in both orders: one write wins and the page ends on the winner's sentence; the connector holds the printer only if `added` won |
| An addition on two relays (rules 2, 3) | The same addition handed out by both relays while its check runs (one check, one printer); `rejected` reported to the relay that does not hold the addition (the page shows `rejected` from the record); a listing of the printer id by another connector of the Onshape group (nothing completed) |
| A removal during the check (rules 3, 6) | `forget` arriving while the addition is checked, by a user's Remove and by expiry: the check ends abandoned, no printer and no access code in the settings file, the record settles `ended` only after a sync with no `checking` for it; the second of two additions collected together removed while it waits, the answer carrying `forget` lost (still in `checking`, `forget` sent again, never written); a removal of a printer still `adding` whose values are held by the other relay (never handed out again) |
| An addition in flight and the connector's pairing (rules 3, 8, 9) | The connector removed while a check runs (`403 removed`: every collected addition abandoned, no access code written); a `401` while a check runs (abandoned, nothing written under the new token); `earlier_removed` at a new pairing while an addition is collected (abandoned) |
| A removal recorded once (rules 6, 9) | A front server stopped between a printer removal's write and its jobs' endings, and between a connector removal's write and its printers' records, each with and without a repeat and with only a later tick: the next reader completes every step, nothing left `added` under a removed connector, every live job ended, one history entry |
| The gate against the ending (rule 6) | The gate's grant at relay A and the removal's ending of the job at relay B, in both orders: a grant that loses sends no start; an ending that loses reads `starting` |
| Refusals that are not a removal (rule 8) | A bare `403` to the current token (no printer forgotten, token kept, retried, then answered again after the deploy's overlap); a `401` (token forgotten, every printer kept); a `403` body that is not the relay's JSON (nothing done); a `403 removed` naming another pairing (nothing done) |
| Pairing again (rule 9) | `pair` run at a paired, online connector with two printers, paired again into the same Onshape group (both kept, `kept` names them) and into another (both kept as unknown there, still listed in the first Onshape group as Offline); removed while offline, then `401` at its return, then paired into the same Onshape group and into another (`earlier_removed`: printers cleared, starts empty); a `401` to a connector never removed, then paired again into its Onshape group (printers kept, each still `added`); paired again after the state bucket lost its record (printers kept as unknown, page shows none); paired again with its settings file lost (the records not listed at the first sync end `not_on_connector`); `pair` started while `run` runs (refused) |
| Ended records and unknown printers (rules 7, 11) | An `ended` record deleted after 24 hours on the fake clock; a repeat of an addition meeting its `ended` record before that (answered from it); a printer the relay has no record of, kept and listed on the connector's screen, absent from the page; the same serial added again (the unknown entry replaced) |
| A rename (two users at once) | A rename after a write of each other field of the record (accepted); two renames at once (the later wins, two history entries) |
| A removal (rule 6) | The connector offline when it is asked, back after one deploy and after two; a new relay before the connector's next contact, during the overlap with the removal written by the other relay; the answer carrying `forget` lost (the next answer carries it again); the connector's next sync, not listing the printer, lost; the connector restarting between forgetting and its next sync; the removal asked twice, and on two relays |
| A removal and sending (rules 6, 8) | A send asked of relay B after relay A wrote the removal (refused, `printer_was_removed`); a job collected before it and its start asked after, of either relay (refused at the gate); the gate granted, then `forget` arriving before the start is sent (no start is sent; the sender reads the `starting` ending, which asks to check the printer's screen); a start sent before the removal (goes on unfollowed, the sender reads `starting`); a print going (`printing`); a print stop not yet taken (`stop_after_removal`) |
| A removal and the history ([written once](#the-printers-section)) | A front server stopped between the record's write and the history entry, with and without a repeat of the removal; the removal written on both relays at once: one entry each time |
| A removal then an addition | The same printer added again before the connector's next contact, before and after a deploy: the connector ends with the new id only |
| A connector removed (rule 9) | Online, offline, offline across a deploy; back after any time with its token (`403 removed` naming its pairing: every printer of that pairing forgotten, no record of its printers left); a sync held by relay B when relay A removes the connector (`403 removed` at the end of the hold, never `200` with a job); the acknowledgement, the start gate and telemetry with the removed token at relay B (each `403`); removed while offline, then `pair` run before any contact, into the same Onshape group and into another (`earlier_removed`: printers cleared); removed, paired again and a printer added, then the old token's answer arriving (ignored: nothing forgotten); removed, paired again, then a late repeat of the removal naming the earlier pairing (`200 {"removed": false}`, nothing changed); the old token tried after the new pairing (bare `403`, nothing forgotten) |
| The settings file (rule 10) | A followed IP address written while `forget` is applied; while an addition is written: neither write loses or restores a printer |
| The three values (a fetch) | The front server stopped while the page's request waits (the page reads no answer, shows "did not answer" with Try again; nothing retried by the server); relay A holds the request and the connector's sync reaches relay B (B puts no ask; A's request ends `no_answer`), and the ask handed out by A with the connector's answer reaching B (`404`, `printer_values_dropped`, no value anywhere); a connector without `printer_values` (`no_answer` at 15 s); the answer arriving after the request's 15 s (dropped); Try again after each, reaching an online connector (shown) |
| A printer's form, two users | Two users each adding a different nozzle from the same list, in both orders and with the second's write losing the marker race: both nozzles kept, each history line true; a `PATCH` repeated with the same `save` (one write, no second line) |
| Both | The upgrade with the first write refused; an answer without `forget` naming a held printer (nothing forgotten); a print stop for printer A answered while printer B's addition is checked; a report for a printer whose record is `removing` (no record written, messages counted under the connector's key) |

## The printer connector's own computer

- `run` with no token makes a pairing code and offers it every six seconds, then runs once
  paired. `pair` makes a new pairing code and offers it with the earlier `pairing`; it clears
  no printer, and the answer to the pairing decides what is kept
  ([rule 9](#adding-and-removing-across-a-restart)); it refuses to start while `run` runs
  (`--fresh` is removed). `status` runs
  the connection check for each printer in turn. The prompts for the printer (`_choose_printer`,
  `printer serial: `, `printer LAN access code: `, `printer IP address: `) and the 5 s discovery
  at `pair` are removed. `--printer-ports` moves to the addition: the simulated printer's ports
  travel as `address` `host:port,port` *proposed*, accepted only from a front server that is not
  hosted.
- **Its name** comes in the answer that gives the token and in each sync answer's `connector_name`,
  for its screen.
- **The settings file** (`config.toml`): top level `backend_url`, `connector_id`, `token`,
  `former_token`, `pairing` (`group`, `paired_at`); one `[[printers]]` table each: `printer`
  (the id), `pairing` (the `paired_at` it was added or kept under), `unknown` (true for a
  printer unknown to PenguinSlicer), `name` (the Onshape group's, from
  the sync answer), `printer_ip`, `printer_serial`, `access_code`, `printer_model`,
  `printer_found_by`, `printer_found_at`, `printer_mqtt_port`, `printer_ftps_port`. Written
  whole, mode 600, by its one writer only ([rule 10](#adding-and-removing-across-a-restart)).
  The file of the last connection becomes one per printer, by printer id.
- **A home of before** (flat `printer_*` fields) is read as one `[[printers]]` entry with
  `printer` empty, written in the new form at the first write; its id comes from `assign`.
- **One run loop for each printer**: `PrinterLink`, `Looking` (probe, search, following) and the
  printer messages' filter are per printer; the sync, the held wait and telemetry are one for the
  connector. The search looks for each printer's serial in turn on one pass of the network.
- **The model.** The connector reports `printer.model` in the sync body in the relay's short
  form ("H2S", "X1 Carbon"), without "Bambu Lab ": the printer's answer to the model question,
  else the serial's first three characters looked up in the table the sync answer gives
  (`model_marks`, from the relay's one table in `printer_reading.py`). The relay adds "Bambu
  Lab " when it writes the printer record's and the printer object's `model`, the one form of
  [Terms, in code](#terms-in-code); nothing else adds it. The connector never sends any part of
  the serial.

## What is kept where

**The printer connector record**, `format` 1: `group`, `connector`, `name`, `state`, `revision`,
`paired_by` `{user_key, name}`, `paired_at`, `code_hash`, `token_collected_at`, `token_key`,
`silent_since`, `connector_os`, `upgraded_printer` (the printer id of the upgrade, or `null`);
`renamed_by`, `renamed_at`; once removed, `removed_pairing`, `removed_by`, `removed_at`;
`history_due`.
The token's claims stay `{connector, group, paired}`.

**The printer record**, `format` 1: `group`, `printer`, `addition`, `connector`, `name`,
`state`, `why`, `result`, `result_at`, `asked_at`, `renamed_by`, `renamed_at`, `removed_by`,
`removed_at`, `history_due`,
`revision`, `added_by` `{user_key, name}`, `added_at`, `serial_end` (the last 4 characters of
the serial number, upper case, from the typed serial at the addition or from the
paired-printer record at the upgrade), `model`, `nozzle` `{diameter_mm, flow}` or null
(written when it differs), `nozzles` (the list of nozzles, above), `changed_by` and
`changed_at` (the last save of the printer's form), and the fields that move from the paired-printer record unchanged
in meaning: `last_ending`, `print_stop`, `printer_lost_at`, `printer_lost_at_least`,
`address_entered` (who and when, never the address). No whole serial, address or access code
in any record.

**A delivery job's record** gains `printer`. Paths unchanged.

**The relay's memory** keys by `(group, printer)` what it keys by `(group, connector)` as built:
`_cases`, the printer notice, the job slot, the watch, the snapshot, `_changes` and
`_endings_due`. It keeps by `(group, connector)`: `_heard`, `_holds`, abilities, telemetry's
verified key. `_live(group)` becomes `_live(group, printer)`. The snapshot keeps no
`serial_mark` and no `address`; the outage keeps no `computer.address_now`/`address_then` and no
`other_serial_end`; `followed` keeps `age_s` only. An addition's or change's `values` stay until
collected. A fetch of a printer's three values is held as the waiting page request and its
ask id only; the connector's answer is handed to that request and dropped, and a fetch whose
request has gone is dropped on arrival. A test plants made-up values in the connector's
answer and searches the store, every line written and the Sentry stand-in's records for
them.

**The printer object** keeps `serial_end`, read from the printer record, and loses `address`
and the address parts of `followed`, `outage.computer` and `connection_change`; the wizard's
troubleshooting sentences that showed an address are reworded without one, each passing
`check_user_words.py`. `address_source` stays. `serial_end` may go to Sentry (its field lists
hold it, form S); a whole serial number and an address never do.

**The front server's log** withholds every field named `access_code` or `serial`, at any depth,
but a result word (`relaying.RESULT_WORDS` gains `already_added`, `not_accepting`, `not_added`, `removed`),
and writes no part of an addition's `values`. Relay lines name `printer` beside `group` and
`connector`. The telemetry lines (`printer_messages`, the connector's events that name an IP
address, `printer_connecting` among them, and a believed model's `note` with the model
question's answer whole, which on the H2S holds an `sn` for each module) are written to the log
bucket's files as the connector sends them, less the access code: they are the log bucket's
exception, by the owner's decision. They are written to the log files only and never printed to
the service's own output, which Railway keeps beyond the owner's control; the withholding of
fields named `serial` does not catch `sn`, which is why that rule, not the withholding, keeps
them off the printed output. A front server test plants a serial number and an IP address in
these lines and searches the printed output for both.

**The day's ceiling** on printer messages (`printer_messages` bytes a day) counts per
`(group, printer)` for a printer whose record is `added`, at the same figure. Messages under any
other id (no record, a record `adding`, `removing` or `ended`, an id the connector made up) and
messages without a printer id (a legacy printer before `assign`) count under the connector's own
key, so one printer connector stays bounded however many ids it sends. The count is in the
relay's memory: it starts again at each start of a relay, and two relays of a deploy's overlap
count apart. **Checked:** a relay test fills one printer's day to its ceiling and shows every
message of a second printer on the same connector, and of a printer on another connector, still
written; messages under an id with no record count under the connector's key; a count read
after a new relay starts begins at nothing with its new `counted_since`. The relay writes the
line `printer_messages_day` (`group`, `connector`, `printer`, `bytes_today`, `ceiling`,
`capped`, `counted_since`) once an hour for each printer that sent messages in that hour and
once when a printer reaches the ceiling, so a reader of the hosted log sees each printer's
count against the ceiling and since when it counts (`make -C front log ARGS="--event
printer_messages_day"`). The line's name and fields are fixed in `contracts/relay-caller.md`,
To be built, since a command reads them.

## New entities and identifiers (form and grammar)

- **Printer id** `p` + 16 lowercase hex: the first 16 hex of SHA-256 of `<group> <addition>`,
  made by the relay at `add_printer` from the page's addition id and written in the `adding`
  record before the addition is held, so a repeat of one press names one record. The printer of
  the upgrade keeps the id of the rule as built (SHA-256 of `group connector paired_at`, first
  16 hex), written into its record and the connector record's `upgraded_printer`. Once written,
  the record is the source; nothing derives the id again.
- **Printer connector id** unchanged. **Addition id** `c` + 16 lowercase hex, 64 random bits
  from the browser's cryptographic generator, made by the page at the press; the front server
  refuses any other form with `400` before calling the relay.
- **A printer history entry's id**: 20 characters of `[a-z0-9]`, the editing design's save
  identifier's form, made once by the relay from a cryptographic generator when the change's
  record write stores `history_due`, and never made again; the history routes take it as they
  take a save's, so Download works on a printer entry.
- **A request for the three values (ask id)**: `v` + 16 lowercase hex *proposed*, made by the
  relay, in its memory only, until answered or 15 s.
- **Record paths** as above. The paired-printer record (`printer/paired/<group>.json`) is retired.

## The moment this ships (the one release)

- **One ability,** `several_printers`, stands for the whole release: this design's sync shapes,
  [other Bambu Lab models](2026-12-15-other-bambu-models-design-details.md)' merged reports,
  start command and `printer_family`, and the printer's id on the connector's reports, which
  [Sentry](2026-12-15-sentry-design-details.md)'s routing reads (Sentry's design changes
  nothing in the connector). A connector without it gets none of these.
- **At `start()` and `take_up()`**, for each `printer/paired/<group>.json` with no connector
  record for its connector, the relay writes (`if_absent`) the connector record (name
  "<paired_by.name>'s <system> computer", or "<paired_by.name>'s computer" when the system is
  not known; the pairing fields copied) and the printer record (state `added`, the id by the
  rule as built, `name` "Bambu Lab <model>" or "Bambu Lab printer", `model`, the moved fields),
  and writes `printer` into each delivery job record of that Onshape group. A refused write is tried
  again at each tick until it succeeds. Lines `printer_record_upgraded`.
- **At the end of the overlap** (`RelaySettings.overlap_s`), the relay copies the moved fields
  again from the paired-printer record when it changed since the first copy (a last ending, a
  print stop, a time of loss written by the previous front server), then removes the
  paired-printer record, which holds the whole serial number (`printer_serial`). A refused
  removal is tried again at each tick until it succeeds, with the line
  `paired_printer_record_removed` when it does; a test has the store refuse it once. A
  delivery job record still without `printer` is read as the connector record's
  `upgraded_printer`. Until the end of the overlap the previous front server's relay may take
  the work up again (`take_up`) if the deploy fails; that is the overlap's own mechanism, not a
  rollback.
- **A connector without `several_printers`:** the relay answers its sync `200` with no job and
  no change, keeps nothing of its snapshot, gives its printer the case `connector_needs_restart`,
  and ends each live delivery job of that printer not yet started at the printer with the
  final report `delivery.connector_needs_restart`. A job whose print is going stays live; the
  restarted connector's watch finds the print by its file name carrying the job's id
  (`watching.job`), as after any restart. A connector that finds a print whose job id names a
  job already ended (a printer removed and then added to another connector) reads it as a print
  seen at the printer, with no sender, as built for a print started at the printer's screen.
- **The connector at its first start with the new code** sends its legacy printer with
  `printer` `null`; the relay answers `assign` `{"printer": <upgraded_printer>}` and the
  connector writes it. With no record yet the relay sends no `assign` and the connector keeps
  the printer.
- **Pages of before** keep `GET /api/printer` (below), retired by the plan's backlog entry once
  the log shows no request to it for 7 days, counted by the log's report of routes *proposed*.
- **No rollback is designed for:** PenguinSlicer is in early development and the owner is its
  one real user.

## Contract changes

### `contracts/connector-relay.md`, To be built

- **Abilities** `several_printers` and `printer_values`, listed by both halves (one release
  carries both; the second is named apart so a later connector may be told from one that
  cannot answer for the three values).
- **The three values:** the sync answer gains `values_asked` (a list of `{"ask", "printer"}`);
  the connector answers each on `POST /api/connector/printer-values`, body `{"ask",
  "printer", "values": {"serial", "address", "access_code"}}` or `{"ask", "printer",
  "missing": true}`, with its token, at most 1,024 bytes; answered `204`, or `404` for an ask
  this relay does not hold (dropped with the line `printer_values_dropped`, never a value; the
  connector does not send it again). A held sync is answered at once for an ask. The connector writes
  no line and sends no `note` of it beyond `printer_values_given` (`printer`, `ask`), with no
  value.
- **Pair offer**: `printer_name` and `printer_model` retired; gains `pairing` (the earlier
  pairing's `group` and `paired_at`, or `null`). **The answer that gives the token** gains
  `kept` (printer ids `added` for this connector in this Onshape group) and `earlier_removed`
  (true when the earlier pairing's record is `removed` with that pairing).
- **Sync body**: top level `boot`, `os`, `hold`, `connection_changes` (a list of
  `{"id", "printer", "results", "existing"}`), `checking` (the printer ids of every addition
  collected and not yet reported or abandoned), and `printers`, a list of at most 10, each the
  snapshot as built with `printer` (the id, or `null` for a legacy printer) and the per-printer
  keys as built: `state`, `waiting_for`…, `file`, `job_name`, `stage_*`, `percent`,
  `remaining_min`, `layer`, `layers`, `error`, `whole`, `printer` `{model, found_by,
  found_age_s}`, `report_age_s`, `job_progress`, `printer_report`, `printer_report_cut`,
  `watching`, `print_stops_sent`, `print_stop_answers`, `removed`, `outage` (without addresses
  or serial characters), `followed` (`age_s` only). The printer's `name`, `serial`,
  `serial_mark` and `address` keys are retired.
- **Body size** on the sync: 65,536 bytes plus 53,248 for each printer beyond the first, at most
  544,768 (ten printers); refused `413` above. Under the front server's bound (7,864,321).
- **Sync answer**: `jobs` and `print_stops` (lists, each item gains `printer`), `remove` (a list
  of `{"printer", "file"}`), `connection_changes` (a list of `{"id", "printer", "add",
  "values"}`; an addition's `values` hold `serial`, `address`, `access_code`), `printers`
  (`[{"printer", "name"}]`, names for the screen only, never read as a list to forget by),
  `forget` (a list of printer ids), `assign` (once, for a legacy printer), `connector_name`,
  `model_marks`. `holds`, `stopping`, `printer_messages`, `printer_messages_filter`, `token`
  unchanged. A held sync is answered at once for a job, a print stop, a change, an addition, a
  rename or a removal of any of its printers.
- **`403`** gains `removed: true` and `pairing` (the removed `paired_at`) for a token of the
  removed pairing of a removed connector, on every route that takes the connector's token. The
  connector acts on it only when it answers a request made with the token it holds now and
  names its own pairing, and only on the relay's own JSON body; a bare `403` and `401 repair`
  clear no printer ([rule 8](#adding-and-removing-across-a-restart)). The sync body's
  `checking` lists every collected addition not yet reported or abandoned. The exact names are
  the contract's to fix at build time.
- **Telemetry**: each `printer_messages` entry and each printer event (`printer_probe`,
  `printer_certificate`, `printer_connecting`, `printer_followed`, `printer_follow_refused`,
  `connection_change`) gains `printer`. The connector replaces each printer's access code in
  everything it passes on; serials and IP addresses stay in telemetry (the log bucket's
  exception, by the owner's decision).
- **Start gate** reads the printer record from the store at each ask and refuses a job on a
  printer whose record is not `added`. **Acknowledgement** unchanged: job ids are unique across
  printers.

### `contracts/relay-caller.md`, To be built

| Call | For | Answers |
|---|---|---|
| `printers(asker, plate=None)` | `GET /api/printers` | `200` `{"printers", "connectors", "additions", "removed"}`; each printer's `for_plate` given when `plate` is; `429` |
| `printer(asker, plate=None)` | `GET /api/printer` (pages of before) | as built, for the Onshape group's first printer by name whose `model_standing` is `seen` or `believed` (by standing alone: the catalog's selection lives in the page), or `no_printer` |
| `pair_connector(asker, code, name)` | `POST /api/printer/connectors` | `201` `{"connector"}`; `404` `delivery.pairing_code_unknown`; `409` name taken, too many; `422` name; `429`. Pairing an id whose record is `paired` or `removed` follows [rule 9](#adding-and-removing-across-a-restart); never refused for it |
| `remove_connector` and `remove_printer` answers | | `200 {"removed": true}` when this call made the removal, `{"removed": false}` when nothing changed; the page drops the entry only on `true` |
| `rename_connector(asker, connector, name)` | `PATCH /api/printer/connectors/<id>` | `200` (last write wins); `404`; `409` taken; `422`; `429` |
| `remove_connector(asker, connector, pairing)` | `DELETE /api/printer/connectors/<id>?pairing=<paired.at>` | `200`, whatever the connector's printers are doing; `429`; `StoreUnavailable` as every call. Unknown, already removed, or a `pairing` that is not the current one is `200` with nothing changed |
| `add_printer(asker, connector, name, values, addition)` | `POST /api/printer/printers` | `202` `{"addition", "printer", "result"?}` (a repeat of one addition answers with the same ids); `404` connector, `printer_was_removed`; `409` taken, too many, `connector_offline`; `422` name, serial, access code, address; `429`; `StoreUnavailable` as every call |
| `update_printer(asker, printer, save, name=None, nozzles_added=None, nozzles_removed=None)` | `PATCH /api/printer/printers/<id>` | as `rename_connector`, plus `404` `delivery.printer_was_removed` and `422` `delivery.nozzles_invalid`; a repeated `save` answers as the first and writes nothing; one history entry with a line for each change |
| `printer_values(asker, printer)` | `GET /api/printer/printers/<id>/values` | `200` `{"serial", "address", "access_code"}`; `404` unknown or removed; `409` `delivery.connector_offline`; `409` `delivery.connector_needs_restart` at once for a connector without `printer_values`; `504` `delivery.values_no_answer`; `429`. Writes `printer_values_asked` with its outcome, never a value. Never retried by the relay or the front server |
| `remove_printer(asker, printer)` | `DELETE /api/printer/printers/<id>` | `200`, whatever the printer is doing; unknown or already removed is `200`; `429`; `StoreUnavailable` as every call |
| `send(asker, sliced_file, print_from=None, printer=None)` | `POST /api/printer/deliveries` | as built, plus `404` `delivery.printer_was_removed` and `delivery.printer_unknown` and `409` `delivery.printer_not_named` before `delivery.not_paired` |
| `mine(asker)` | `GET /api/printer/mine` | gains `lives`, every live delivery job of the user; `live` stays, the latest sent |

The relay takes a `history` callable at construction *proposed* (`history(group, user, entry,
lines)`, `entry` the identifier stored in `history_due`, in the save identifier's form), called
as above; it
answers whether the entry is written, and a repeat of an entry already written answers yes and
writes nothing. **The line `printer_messages_day`** (`group`, `connector`, `printer`,
`bytes_today`, `ceiling`, `capped`, `counted_since`) is a relay line the log's reader reads.
**"What the front server's Sentry sender reads"** is amended: `values_in_hand()` returns the
values passing through the relay's memory (an addition's and a change's typed serial, address
and access code, and the three fetched values while they wait for their page request), and
no longer any record's serial, since no record holds one.
`pair`, `unpair` retire with their routes. `connection_change` names a printer id.
`previous_key_connectors` reads the connector records and gives `name`. The user's 10 a
minute of changes counts pairings with a right code, renames, removals and additions; wrong
pairing codes keep their own 10.

### `contracts/wizard-front-server.md`, To be built

- **`GET /api/printers`** (`?slice=` as `GET /api/printer` has it): `{"printers": [...],
  "connectors": [...], "additions": [...], "removed": [...]}`, listing records as
  [the Printers section](#the-printers-section) says (`removed`: `{"printer", "name", "by"}`).
  A printer is the printer object as built less the
  fields named above, plus `printer_connector` `{"id", "name"}`, `model`, `nozzle`, `nozzles`,
  `revision`;
  its `name` is the Onshape group's. A connector: `id`, `name`, `revision`, `state` (`online`,
  `offline`, `not_heard_from`, `pairing`), `silent_for_s`, `silent_at_least`, `connector_os`,
  `paired` `{by, at}`, `connector` (`code_of`, `build_time`, `outdated`). An addition: `id`,
  `printer`, `connector`, `name`, `state`, `result`, `existing`, `by`, `asked_at`; never a value.
- **The six writes and the one fetch**, each with the mark, the Onshape group and the rules of
  every printer request. `PATCH /api/printer/printers/<id>` body: `save` (the press's id),
  `name`?, `nozzles_added`? and `nozzles_removed`? (each a list of `{"diameter_mm", "flow"}`,
  at most 8). `GET /api/printer/printers/<id>/values` takes
  no query; its answer carries `Cache-Control: no-store`.
  `POST /api/printer/printers` body: `connector`, `name`, `values` (exactly `serial`, `address`,
  `access_code`, each a string of at most 256 characters, trimmed by the page) and `addition`,
  the page's id, on the first request and every repeat. Removals take no body; a connector's
  removal names `pairing` in its query. Any other shape is `400` `front.bad_request`, never
  reaching the relay.
- **`POST /api/printer/deliveries`** gains `printer`; left out, the Onshape group's printer when it has
  exactly one.
- **`GET /api/printer`** kept for pages of before until its retirement; `POST` and `DELETE
  /api/printer/pairing` answer `404` `front.no_such_request`.
- **The page's lines**: `printer_case_shown` gains `printer`; `printer_chosen` is new. No page
  line carries any of the three values.
- **Examples**: every printer object example loses and gains the fields above; new examples for
  the list, each write, each refusal and each addition result, under
  `contracts/examples/to-be-built/wizard-front/`, held by `check_to_be_built.py`.

## Old and new pages, front servers and connectors

| Pairing | What a user sees |
|---|---|
| A page of before, a front server of now | `GET /api/printer` gives the first printer by name; a send without `printer` goes to the only printer or is `delivery.printer_not_named`; the pairing form gets `404` until the page reloads |
| A page of now, a front server of before | `GET /api/printers` is `404`: the page reads `GET /api/printer` as one printer, shows no menu, and the Printers section reads "PenguinSlicer is being updated. Open this screen again in a minute." until an answer of now |
| Two front servers during a deploy | The page keeps the last printers list until two answers in a row lack it, but drops a printer at once when an answer lists it under `removed` or a send answers `printer_was_removed`; records are read from the store before either relay says a printer is unknown |
| A connector of before, a relay of now | The case `connector_needs_restart`; jobs not started end |

## Figures and limits

| Figure | Value | Where |
|---|---|---|
| Printer connectors in an Onshape group | 20 *proposed* | relay setting |
| Printers on a printer connector | 10 (bounds the sync body) | relay setting and contract |
| Additions held for a connector | 5 *proposed* | relay setting |
| An addition held in memory, and an `adding` record's life after its first request (`asked_at`) | 600 s, `RelaySettings.connection_change_hold_s` | unchanged setting |
| A removed connector's record | until the same id pairs again; no time limit | relay |
| An `ended` printer record | 24 hours *proposed* (more than the tab's 10 minutes of repeats) | relay setting |
| An addition's result listed to every user | 10 minutes *proposed* from `result_at` | relay setting |
| Serial check at an addition | 15 s; first status document 20 s | connector settings, hidden from `--help` |
| Serial number accepted | 8 to 32 ASCII letters and digits (the H2S's is 15, believed of every model) | relay |
| Names | 1 to 40 characters | relay |
| Printer messages a day | the built figure (1 GB), per printer | relay setting |

## Tests, at the lowest level that shows each

- **Relay** (printer delivery's fast suite, fake clock, store in memory, log as a list): the
  records and their conditional writes and states; the upgrade from each shape of paired-printer
  record (with and without `last_ending`, `print_stop`, `printer_serial`), the copy again at
  the end of the overlap, delivery records gaining `printer`; jobs not started ended at the
  upgrade; two delivery jobs on two printers of one connector, and of two connectors; the send's
  refusals in order; a removal while a job is live ending it `printer_removed`, and the start
  gate refusing a job on a removed printer; renames as last write wins; names taken, counting
  `adding` records; each addition result and relay state; `serial_end` written at the addition
  and at the upgrade; the held sync answered for each new cause; `forget` and `assign`; the
  history callable's calls and the entry written once; the day's ceiling per printer, with one
  printer at its ceiling cutting nothing of another's, an id with no record counted under the
  connector's key, a count after a new relay's start, and the `printer_messages_day` line; the
  retired record's removal refused once and tried again; no record, answer or relay line
  holding a whole serial number, an IP address or an access code the test made up, outside the
  telemetry lines, with the values planted in refused additions too (too long, a control
  character, an IP address that is not one); `supported` and the states' mapping by table;
  `nozzles` written from the first report into an empty list (a `null` flow written as
  standard) and at the upgrade, each refusal of `delivery.nozzles_invalid`, a `PATCH`'s
  additions and removals applied to the list as stored, its history lines only for what it
  changed, a repeated `save`; the three values' fetch: the ask in the next sync answer's
  `values_asked`, a held sync answered at once, the answer handed to the waiting call,
  `no_answer` at the wait's end on a fake clock, a connector without `printer_values`
  (`no_answer`), an answer for an ask this relay does not hold answered `404` with
  `printer_values_dropped`, and the planted values (in the answer and in an addition, and in
  the message of an exception raised while they pass) in no store, line, printed output or
  Sentry stand-in record; `values_in_hand()` holding them while they pass and nothing after.
- **Connector** (fake printers, fake relay): a home of before read and written anew; an
  addition against a fake printer for each result; a repeated addition id answered `applied`;
  the same addition handed out twice while checked (one check); `already_added`; forgetting
  only on `forget` and on `403 removed` naming its own pairing; a bare `403`, a `401`, a `5xx`,
  a non-JSON `403` and `pair` forgetting no printer; a `403` to an earlier token ignored; the
  three answers to a new pairing (`kept`, `earlier_removed`, neither); an answer leaving a printer out changing nothing; a `forget` during a check (no
  write); the one writer of the settings file; one link and one `Looking` per printer; the
  search for two serials on one pass; the model from `model_marks`, in the short form; no
  serial characters in any sync body; the check off the sync loop; an ask for the three values
  answered from the settings file, `missing` for a printer it does not hold, and no value in
  its log file or on its screen; a settings file copied into a new home and paired again
  keeping its printers.
- **Both halves together**: the orderings listed under
  [Adding and removing across a restart](#adding-and-removing-across-a-restart); two printers
  printing at once; a removal reaching an offline connector at its return.
- **Front server**: the routes' shapes and `400`s without calling the relay; the history entry
  written on each call; no line holding a part of `values` (a made-up serial and access code
  searched in the log folder everywhere but the telemetry lines, where only the access code is
  searched); a serial number and an IP address planted in the telemetry lines and searched for
  in the printed output; `GET /api/printer` kept.
- **Wizard** (Node): the rule of the plate's target as a table, skipping printers that are not
  supported; the icon's rules as a table; the states' table; a printer that is not supported
  absent from both steps' choice, the icon and the printer details and present on the printers'
  screen; the warning of one printer on two printer connectors; the Settings step's Printer and
  Nozzle menus in each setup (no printer, one, several), `defaultNozzle` by table, the fitted
  nozzle preselected at each change of printer and a nozzle missing from the list offered,
  the summary's three lines; the nozzle's line at Send in each case (another fitted, none
  reported, no flow reported, a fitted nozzle the catalog lacks) and Send turning on at the
  poll that reports the nozzle chosen; Slice for … instead; a change of printer to a model
  without High Flow; the printer's form (dirty, valid, one `PATCH` of additions and removals,
  every row of the second part's table, and the first part saved with the second refused);
  the three values' four cases, Try again, and their absence from storage and every line; the
  menu's entries and each outcome of a change, with Go back on each that asks for work; a
  change the other printer type and nozzle do not allow, from a fake check's refusal, on the
  Settings step (Next off) and at the Send step; the For download rows (the model alone, the
  entry's nozzle preselected), the no-supported-printer and only-unsupported sentences, the
  "last reported by" marks, the icon's "Nozzle not known" for one printer, and no connector
  name in quotation marks in the text table; the
  fit check with the centre move; `slices` and the way back; the order of lines; the addition's
  tab memory and its resend; each sentence passing `check_user_words.py`; the old and new
  pairings above against the fake front servers.
- **Joined** (`together/`): one test changed, not added. `tests/test_browser_printer.py` pairs
  through the Printers section and adds a second simulated printer from the page, then sends to
  the second while the first prints. What it shows that no faster test can: the real page,
  front server, relay and connector agree on which printer a send goes to across real
  processes, and a serial number typed in Chromium reaches the connector's settings file and no
  state bucket record or front server line, while the access code is in no file of the log
  folder and not on the connector's screen. `tests/test_browser_printer_unreachable.py` keeps
  its connection change, now from the Printers section.

## Fakes and what each must do

- **The simulated printer** runs one process per printer, each with its own serial (beginning
  like an H2S's), ports and access code; it answers the certificate with its serial, refuses a
  wrong login, answers the model question and sends its first status. Two run side by side in
  the joined test. The model answer is marked seen once on the H2S (Sun 2026-12-13, the hosted
  log: `get_version`, module `ota`, `product_name` "Bambu Lab H2S") and believed for every
  other model; the serial's form for other models is believed.
- **The relay's fake for the wizard** (`wizard/tests/fakes/printer-cases.json` and the fake front
  servers): cases of one, two and three printers, one not connected, one of each state of the
  table, printer types for download, additions in each state and result, each printer with
  its `nozzles` and a fitted nozzle in and out of its list, and the four answers of the three
  values' fetch. Every printer object field in every example.
- **The fake connector in the relay's suite** answers an ask for the three values at once,
  late, never, or with `missing`.
- **The fake printer in the connector's suite** gains a list of printers, each with serial,
  address and access code.

## The three lists the design process asks for

### 1. Principles touched

| Principle | Where stated | Conforms or amends |
|---|---|---|
| Deploys: a deploy at any moment interrupts no user | plan, standing requirements | Conforms for pages (records written first, resends, the overlap, `GET /api/printer` kept). For the one printer connector the owner's direction replaces old and new together by a restart; a send not yet started at that moment ends with a stated sentence |
| Old and new together | architecture, "Old and new versions together"; `connector-relay.md` | Amended for the connector at this release only, on the owner's word; pages unchanged |
| Retrying | plan | Conforms: the tab's resend uses the one retry policy's figures; no new policy |
| Errors | plan | Conforms: every new refusal an error report with a test |
| Words | plan | Conforms: no "team", "student", "mentor" in any new sentence |
| The printer's access code stays out of the buckets and the log | architecture, Security, "Printers" | Conforms; the whole serial number and the IP address leave the state bucket, the records and the page but a printer's own screen, the last four characters of the serial number resting in the printer record, and both stay in the log bucket's telemetry by the owner's word |
| Only the last four characters of a serial number and no IP address on the page (the owner, section 6 of the feedback) | the earlier text of this design | Amended for one screen, by the owner on Wed 2026-12-16: a printer's own screen shows the three whole values, fetched when it opens and kept nowhere |
| Nothing read from the state bucket can start a print | architecture, Security | Conforms: no record holds a token or a secret |
| Sending needs a sign-in to the Onshape group | architecture, Security | Amended in wording: "a printer record of the group naming the connector" for "a paired-printer record" |
| Inside an Onshape group there is no further limit | architecture, Security | Conforms: the owner chose no limit on who sends to a printer at a home |

### 2. Which adversary each mechanism defends against

| Mechanism | Adversary | Kept |
|---|---|---|
| The serial check before the access code goes (now at an addition too) | A device on the printer's network posing as the printer to collect its access code | Yes |
| Whole serial, address and access code out of the state bucket, the relay's memory (but in passing) and the page (but a printer's own screen, while open) | Whoever reads the state bucket, the relay's memory or a page (a leaked credential, the Railway project's members). The last four characters of a serial number rest in the state bucket by the owner's choice, to tell printers apart; a reader of the log bucket still gets serial numbers and addresses beside printer ids, by the owner's choice to keep evidence for calibration runs | Yes, the owner's direction |
| The connector clears a pairing's printers only on the explicit word that this pairing was removed (a `403 removed` or a pairing's `earlier_removed`), a removed printer on `forget`, and never writes a printer it was told to forget | A former Onshape group whose printer connector stays on a computer it no longer controls | Partly, by the owner's bias to keep: a computer that never reaches PenguinSlicer again, or whose record the server lost, keeps its values until its folder is deleted; the removal's confirmation says so |
| A removal names the pairing it removes; a `403` is acted on only for the token held now | No adversary: a late or repeated message after the same computer is paired again | Yes, correctness |
| Records written before the connector acts; forgetting only on an explicit word | No adversary: restarts and deploys | Yes, correctness |
| Conditional writes and `revision` | No adversary: two honest users at once | Yes, correctness |
| Names unique in an Onshape group | No adversary: a user choosing between two "Shop H2S" | Yes, usability |
| Limits of 20 connectors, 10 printers, 5 additions | A runaway page or script inside an Onshape group; the sync body's bound | Yes, cheap |
| A limit on who may send to which printer | A user of the same Onshape group | Not built, on the owner's decision; the plate-clear line names the place at the press |
| The warning of one printer on two printer connectors | No adversary: a user adding a printer already added elsewhere | Yes, a warning only |

### 3. Load-bearing assumptions about outside systems

| Assumption | Rests on | Seen or believed | If wrong |
|---|---|---|---|
| A Bambu Lab printer's certificate names its serial number | The H2S, Sat 2026-12-05 (`printer_certificate` lines) | Seen on the H2S; believed for other models | An addition is refused `address_other_serial` or `address_silent`; the other-models design owns the fix |
| The serial number, IP address and access code are on the printer's screen | The H2S's setup, Thu 2026-12-03 | Seen on the H2S (LAN Only), believed for Device | The words beside the fields are wrong for that model |
| The printer answers the model question | The 2026-12-07 design; the hosted log, Sun 2026-12-13 (`get_version`, module `ota`, `product_name` "Bambu Lab H2S") | Seen once on the H2S; believed for every other model | The connector falls back to `model_marks`; failing both, `model` is `null`, and the printer reads Model not known and cannot be chosen |
| The printer reports its nozzle in its status | The H2S's report, `device.nozzle.info` | Seen on the H2S | `nozzle` stays `null`: the printer reads Nozzle not known and Send stays off |
| A printer's nozzle sizes and flows are those of Orca's printer profiles for its printer type | Orca 2.4.2's files ([the brief](../orchestration/before-other-teams/orca-presets-and-nozzles-brief.md), item 1); a 0.2 mm nozzle standard only from Orca's `Plater.cpp`, read on the web | Seen in the files, but the 0.2 mm rule believed (the files carry both flows for it); whether a real P1S or X1 Carbon takes a High Flow nozzle not known | The Flow menu offers High Flow for a printer that cannot take one; nothing worse, since the fitted nozzle is checked at Send |
| The printer connector answers for the three values at its next sync | The built rhythms: a held sync answered at once while idle, a sync each second while taking a job, every 10 s while a printer prints | Seen as the rhythms are built; the answer itself believed | The page waits up to 15 s, says the printer connector did not answer and offers Try again |
| One printer accepts several logins on its status port | Not tested | Believed | Two printer connectors on one printer fight; a stated risk |
| A printer refuses a second print command while one is going | Not tested | Believed | Two printer connectors serving one printer could start a print over a running one; a stated risk |
| Orca slices the same plate configuration for another printer type and nozzle with the placements moved | The slice service's checks | Seen for the H2S's four profiles only | The slice service refuses with its sentence; the Preview step shows it with Go back |
| Railway keeps the relay's memory between requests of one process | The connection change as built | Seen | Unchanged risk; the records written first cover a restart |

## Differences from the code as built

Built in stage 2 of [the plan](../plans/2026-12-17-before-other-groups-plan.md) (Thu
2026-12-17, not yet shipped), in printer delivery, the front server and the wizard, against
fakes and the simulated printer; each component's `README-details.md` states it as built and
each unit's build record under `docs/orchestration/before-other-teams/build/` holds its
choices. Where the code differs from these details:

- The ask for a printer's three values goes to `POST /printer/connector/printer-values`, under
  every connector route's prefix, not `/api/connector/…` (2A). A connector's `missing` answer
  ends the fetch at once as `504 delivery.values_no_answer` (2V).
- The sync body's printers entry flattens the descriptive object into `model`, `found_by` and
  `found_age_s`; the start's answer reaches the relay on the acknowledgement as `start_answer`
  (2A). `printer_values_given` is a telemetry event of both halves, not a `note` (2J1).
- The relay accepts an address with the simulated printer's ports (`host:mqtt,ftps`) from any
  front server (2J1). A job ended by a removal ends `failed` with `delivery.printer_removed`,
  and a print stop not yet taken shows on its final report as `lapsed` with
  `delivery.stop_after_removal` (2R, 2J1).
- The limits (20 printer connectors, 10 printers, 5 additions waiting, 24 hours, 10 minutes)
  are constants of `printer_records.py`, not `RelaySettings` (2R).
- `sending.js` keeps `slices` in memory only, and slicing never uses a kept slice of another
  printer type ("Choosing an entry whose printer type and nozzle have a live slice uses it").
  A change of printer type at the Send step moves the instances at once (`layout.js`'s centre
  move follows the store's plate size). A change to a printer type that lacks the nozzle
  chosen is held (`pending`, `heldTarget`) with Change settings and Go back (2J2).
- `REMOVE_CONNECTOR_QUESTION` says "delete it from that computer. Its files hold their access
  codes." (2W2).
- **From the text before the mockup rounds** (none of it built): the Layout step's menu of the
  printer choice; `supported` depending on the fitted nozzle selecting a printer type; Nozzle
  not known greyed; "PenguinSlicer cannot send to <name> with the nozzle it now reports.";
  "No printer of this Onshape group can be sent to." with its link Printers; the printer
  details' link Printers; the Printers section with Rename, Change the access code and Change
  the IP address acting at once; `rename_printer`.
- The retirement of `GET /api/printer` is the plan's entry
  [Retiring the shapes kept for pages of before](../plans/penguin-slicer-plan.md#retiring-the-shapes-kept-for-pages-of-before).

## Adversarial review (folded in)

This design was reviewed once on its own and twice as part of the set of six, before the
owner read it, and revised to every finding judged material; the body of both files states
the result. The records:
[the review of this design](../orchestration/before-other-teams/reviews/several-printers-review.md),
[the review of the six as a set](../orchestration/before-other-teams/reviews/whole-set-review.md),
[the rulings that settled where the six met](../orchestration/before-other-teams/rulings-after-review.md)
and [the check of the revised set](../orchestration/before-other-teams/reviews/whole-set-check-2.md).
