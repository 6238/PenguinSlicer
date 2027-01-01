# Choosing a printer: the plan

Written Fri 2027-01-01. It builds [the design](../specs/2027-01-01-printer-choice-design.md), in three
**units** built at the same time by agents who do not talk to each other: **server**, **wizard-steps** and
**wizard-configuration**. The design can be met as written, the move of a printer connector included.
Branch: `feature/printer-choice`.

Every shape that passes between the units is in the contracts, under "To be built: choosing a printer" of
[the wizard and the front server](../../contracts/wizard-front-server.md#to-be-built-choosing-a-printer),
[the relay and its caller](../../contracts/relay-caller.md#to-be-built-choosing-a-printer) and
[the connector and the relay](../../contracts/connector-relay.md#to-be-built-choosing-a-printer). This
plan does not repeat them.

## Terms

The design's words: **Onshape group**, **configuration**, **Only me**, **printer connector**. Besides:

- The **configuration in use** is that of the printer, or printer type for download, chosen for the parts. In the
  page's store its id is the field `group`, and it is the stored plate's `group`.
- The **configuration shown** is the one the configuration screen shows. Only that screen knows it.
- The **last printer** is the printer the user last sent to.
- **Of before**: made by, or running, the release before this one.

In code and on the wire a configuration's id keeps the name `group` where it has it now (the header, the
records, the store's field). Renaming it would touch every component and change nothing a user sees.

## What the units share

Built with this plan, so each unit starts from it:

| What | Where |
|---|---|
| The examples of every new shape | `contracts/examples/to-be-built/` |
| The fakes' answers: `/api/me` with its new fields, `/api/configurations`, `/api/printers?configurations=all`, a `PATCH` that moves | `wizard/tests/fakes/front_server.js` and `wizard/tests_browser/fake_front_server.py`, which read an example to be built while it is there and the built one of the same path after (`choosingExample`, `choosing_example`). The server unit moves the examples without changing a test of the page. Another scene is a test's own `script` |
| The configurations as the page reads them: `configurationsOf(me)`, `configurationName`, `severalConfigurations`, `configurationOf`, `printersOf(list, id, asked)`, `byConfiguration(configurations, items, asked)` | `wizard/src/configurations.js` |
| `api.forConfiguration(() => id)`: every request and link for one configuration, whichever is in use | `wizard/src/api.js` |
| The configuration screen put together outside `main.js`: `createConfiguration({root, api, store, clock, storage, panel, printersList, doc, saveFile, pageLine})` gives `{sections, area}` | `wizard/src/config/wiring.js` |

What one wizard unit takes from the other's work, fixed here:

| Who gives it | What |
|---|---|
| wizard-steps | The store's field `configurations`, `[{id, name}]` in the order of `/api/me`, set with `user`, `[]` before. Until it is there wizard-configuration's tests set it in the store themselves |
| wizard-steps | The store's `printers`: the list over every configuration, each item with `configuration` |
| wizard-steps | The store's `group`: the configuration in use, which may change at any moment, also while the configuration screen is open |
| wizard-steps | The button `#config-open` (the gear) in the top line of every screen, the configuration screen's own top line included, moved there as the printer widget `#pstat` is |
| wizard-steps | `panel.reloadConfiguration({ownSave})`, as now: reads the configuration in use again |
| wizard-configuration | `area.open(section, screen, {configuration})`. `configuration` left out: the design's rule (the configuration in use, or Only me for a user with no printer in any configuration). `area.notSaved()`, as now |
| wizard-configuration | The gear's press, its name "Configuration", and its class `on` while the configuration screen is open |
| wizard-configuration | `createSaving(...)`, as now, its `read` and `save` given the configuration's id by `panel/save-as-profile.js` |

## Who owns which files

A unit edits only its own files. A file not named belongs to nobody and stays as it is.

| Unit | Files |
|---|---|
| server | `front/**` but `front/src/penguin_front/docs_pages/**`; `delivery/**`; `contracts/**`; of the documentation `docs/user/pages/privacy.md`, `errors.md`, `glossary.md`, `limits.md` |
| wizard-steps | In `wizard/src/`: `index.html`, `main.js`, `api.js`, `configurations.js`, every other file at the top level, `panel/**`, `help/**` but the rendered texts, `css/**` but `config.css` and `history.css`, `sentences.js`, `sentences/settings-sentences.js`, `send-sentences.js`, `open-plate-sentences.js`, `screen-help-sentences.js`, `advanced-sentences.js`, `camera-sentences.js`. Both fakes, `tests_browser/docs_scene.py`, and every wizard test but those of the next row. `wizard/README.md` and `README-details.md`. Of the documentation `settings-step.md`, `send-step.md`, `parts-step.md`, `layout-step.md`, `preview-step.md`, `print-parts.md`, `signing-in.md`, `printer-status.md`, `watch-a-print.md`, `getting-started.md`, `index.md`, `filaments-and-profiles.md`, `help/step-*.md`; and, only where this design makes them untrue, `advanced-settings.md`, `help/advanced-settings.md` (both say that Save as profile keeps a profile for the whole Onshape group), `built-in-profiles.md`, `run-the-printer-connector.md` and `when-something-goes-wrong.md` |
| wizard-configuration | `wizard/src/config/**`, `css/config.css`, `css/history.css`, the other files of `sentences/`. The tests `config-*.test.js`, `printers-*.test.js` but `printers-list.test.js` and `printers-api.test.js`, `history*.test.js`, `filaments-*.test.js`, `profiles-*.test.js`; in the browser `test_config_*.py`, `test_stage3_walk.py`, `config_screens_stage3.py`, `look_configuration*.py`. Of the documentation `configuration-area.md`, `printers-section.md`, `printer-connector.md`, `filaments-section.md`, `help/config-*.md`, and `set-up-a-printer.md` only where this design makes it untrue |

- **Styles.** wizard-steps writes new ones in `css/wizard.css`; the documentation's style sheet is made from `panel.css`
  and `type.css`, so a change there changes every rendered page.
- **Rendered documentation** (`front/src/penguin_front/docs_pages/**`, `wizard/src/help/screen-help-texts.js`) is
  generated. Each unit renders and commits after changing its sources; where two branches meet, it
  is rendered again and never merged by hand.
- **wizard-configuration writes what it changes of the wizard's details** in its pull request's description
  or its final report, for wizard-steps' file to take at the join.

## How the design is met

### Every printer, and filaments and profiles that follow

| The design says | How |
|---|---|
| Every printer, in every document | The page asks `GET /api/printers?configurations=all` in place of the list of one Onshape group. Neither the open document nor its company chooses anything: `panel-group.js`'s choice and the company header go |
| Printer, Nozzle, Filament, Profile | The Settings step draws them in this order. A printer is never greyed for the filament chosen, on either step, since the filament now follows the printer |
| Headings by configuration | `byConfiguration` over the store's `configurations`, when `severalConfigurations`. The printer types for download stand under the configuration they were added to, after its printers, from `GET /api/configurations`, read with each reading of the configuration. The same type may stand under two headings, so its row's key carries its configuration's id, and the row chosen is told by the plate's target and `group` together, on both steps |
| A menu's line | "Free · 0.4 mm standard nozzle", "Printing, 42% · 0.6 mm High Flow nozzle": the state's words the page has, then the nozzle the printer reports |
| The gear on the top line, no "Config:" line, three summary lines on every step | `#config-status` and its menu `#group-name` leave `index.html`; `panel/summary.js` gives its lines on the Parts step too |
| The printer widget counts and lists all | `several-printers.js` over the whole list, with the same headings |
| The last printer, from any file or computer | `last_printer` of `/api/me`. The front server writes it at each accepted send |
| First choice | A new plate takes the last printer if it is in the list, else the first connected printer, in the configurations' order and by name. With no printer anywhere, the first printer type for download; with none, the built-in default's printer type in Only me |
| Another printer, the parts stay | Choosing a printer sets the plate's target and, when it is of another configuration, the plate's `group` and the store's, in one change; Go back puts all of them back. Nothing of the parts is cleared. What lays out and slices again is the check the page has |
| The same filament and profile by name | In the configuration just taken, a filament of the same **name** and, in it, a profile of the same **name**. Ids decide only within one configuration. Without the filament: the filament and profile a new plate starts on. Without the profile: that filament's first profile that the printer type and nozzle can use. The user's own changes to settings stay with a profile of the same name and go with another |
| The line that says so | "Home P1P has no Structural profile for PETG. Standard is chosen." and, for a filament, "Home P1P has no PLA set up. PETG and Structural are chosen." On the Settings step until the next choice |
| The open Filament and Profile menus' heading | The configuration's name, when there are several |

**One set of filaments at a time.** The page goes on holding one configuration, one set of catalog entries
and one table worked out for them: those of the configuration in use. A change of `group` reads them again as the opening
does. Until they came, Filament and Profile show the names chosen and open no menu, and Next waits. An
answer for a configuration no longer in use is dropped, by the id it was asked for.

**The order of the opening.** The configuration in use follows the printer, and the printer is known only from
the list, so the page opens in this order:

1. `GET /api/me`, beside the table of settings as now. It gives the configurations and the last printer.
2. The plate: the tab's own, else the most recently used stored plate of this user that no tab holds, of
   whichever configuration, else an empty one.
3. `GET /api/printers?configurations=all` and `GET /api/configurations`, at once. Their answers do not depend on the header;
   it names the plate's `group` while the user has that configuration, else the first of `configurations`. The store's `group`
   has the same value until step 4, and nothing of that configuration is read for it.
4. The target, by the plate's own or the rule for new parts, and with it the plate's `group` and the store's.
5. The configuration of that `group`, its catalog entries, and only then the plate's filament and profile.

When the list is refused, or is still failing `ROW_SLOW_S` after its first failure (the `onSlow` of its request), the page goes on with step 5 for
the `group` of step 3, so that laying out, slicing and downloading go on without it. The list goes on being asked
for, and when it comes, a target in another configuration is taken as another printer chosen.

**A configuration the user no longer has.** When a request for the configuration in use is refused
`front.group_not_allowed`, the page reads `/api/me` and the list again and keeps the plate with its parts. Its target goes by the rule
for a printer that is gone, with that rule's line, and `group` follows the new target. No page is loaded again and nothing is
cleared. The refused request goes back to its caller once `group` has moved, where it is dropped like every answer for a configuration
no longer in use. When `/api/me` still lists that configuration, the refusal is shown as it is, once. A plate found at the opening
whose `group` the user no longer has is treated in the same way. `groups.js` keeps this alone.

### The Send step

| The design says | How |
|---|---|
| The same menu | The same rows as the Settings step's |
| Sliced parts that suit go as they are | They suit by the check there is: the printer type and nozzle sliced for. Then only the target and `group` change. The new configuration is read but waits beside the sliced parts, by the mechanism that holds back a newer configuration (`configurationWaiting`), and without its line, since nobody changed anything. The send names the printer's configuration; the front server finds the sliced file among the user's own, wherever it was submitted |
| A line, a button to change, a button to go back | The outcomes of `changeOutcome`, with "Change settings" and "Go back to Shop H2S" |
| Slicing again without the filament or profile | Once the waiting configuration is read, its names tell. The line is the one of the Settings step, its second sentence "Choose a filament on the Settings step." or "Choose a profile on the Settings step.", with the same two buttons |
| A free printer in any configuration | `freeLineOf` over the whole list: free, connected, the same printer type and nozzle. The lines are "Shop H2S can take a new print once this one ends. / PenguinSlicer does not queue prints." and "Classroom H2S is free and can print these parts as they are laid out.", with "Choose Classroom H2S" |

**A print being followed** belongs to the configuration it was sent in, which its delivery job names. The page asks
`GET /api/printer/mine?configurations=all` and uses `api.forConfiguration` for every request about that print, its progress
stream included. Changing the printer no longer stops the following. Every other request about a printer
(stop, a warning's answer, a camera picture, a connection change) names that printer's configuration.

### The configuration screen

| The design says | How |
|---|---|
| The name is a menu | In `#cfg-line`, "CONFIGURATION" and a menu of the store's `configurations`; plain text, "Configuration · Only me", when there is one |
| It opens on the printer's configuration, or on Only me for a user with no printer | The rule of `area.open` above |
| Another one shows and edits it, the printer stays | The area gives its sections a **view** of the store, with `get()` the store's own but for `group` (the configuration shown), `groups`, `configName`, `printers` (`printersOf`), `catalogEntries` (those of the configuration shown) and `settingsTable` (`tableView` of the store's table with those entries), and `api.forConfiguration(() => shown)`. Its `subscribe` gives a listener the view's state, before and after, and also tells of a change of the configuration shown or of its entries. The sections, which read the configuration, the lists and the History of `store.get().group`, then work on the configuration shown with few changes |
| The configuration shown is not the one in use | The area reads it and its catalog entries itself, through `saving.read` and `POST /api/catalog/entries`, and puts the entries in the view; until they come, `catalogEntries` is `null`, as in the store before its first. After a save it calls `panel.reloadConfiguration` only when it is the one in use |
| Unsaved changes | The menu asks as every other way off a form does |
| A change of the configuration in use | Does not close the screen any more, and does not change the configuration shown |
| The History of the one shown | By the view; a file's link by `api.link` of the same |
| A narrow panel | The blue bar's second line holds the sections' menu and Close, as picture 6 |
| Adding | `POST /api/printer/connectors` for the configuration shown. "A new printer connector for **Popcorn Penguins**" is the sentence `PAIR_LINE` has; for Only me it ends "for **Only me**" |
| The field "Configuration" | On the printer connector's form, between Name and its buttons, when the user has several configurations. Save sends one `PATCH` with what changed. The line, once another is chosen: "Everyone in Popcorn Penguins can send to Home P1P. It uses the filaments and profiles of Popcorn Penguins."; for several printers, "Home P1P and Home A1" and "They use"; towards Only me, "Only you can send to Home P1P."; none for a printer connector with no printers. After the save the screen goes back to the Printers list of the configuration shown, as after a rename |
| Both Histories | The lines "Moved the printer connector Shop to FRC 1678." and "Moved the printer connector Shop here from 6238 (Popcorn Penguins)." |

### Only me and the Onshape groups, on the server

- **Only me** is made from the user's id and is never stored in the cookie. `identity.current_group` accepts the
  user's own id for everyone, and `group_name` answers "Only me" for it. Its records are under that id, where
  those of a user in no Onshape group already are, so that user's printers, filaments and History are there at once.
- **Every request** goes on being checked against the user's own configurations: the header by `current_group`,
  `configuration` in a move by the same function, and `configurations=all` takes the ids from the
  cookie, never from the page.
- **The last printer** is a record of the state bucket, `last-printer/<user id>.json`, kind `last_printer`, format 1:
  `{"format", "printer", "at"}`. Writing it never fails a send; a failure is a line in the log.
- **Groups read again**: the cookie gains the optional field `groups_read_at`. `GET /api/me` reads them when it is missing or
  30 days old, in a tab as in the panel, renewing the tokens first when they are expiring. A failure of the reading, a refused
  renewal included, is a line in the log and the cookie's answer: `groups_read_again` raises nothing. The check of the sign-in when the
  panel opens (`token_renewal.opening`) stays before it. The rule by company (`NotInCompany`, `X-PenguinSlicer-Onshape-Company`) goes.
- **A send across configurations**: `sent_under` is written in the sliced file's record before the relay is asked, so that the
  file is kept whatever stops in between.

### Moving a running printer connector

It can be done with nobody touching the computer, and with no change to a printer connector. What makes it so, read in
the code of both, Python and Rust:

1. A printer connector knows its configuration only through its token. The token is text to it: signed by the relay, holding
   the printer connector, the configuration and the pairing.
2. Any sync answer may carry `token`. Both save it and use it from the next request, whatever it names. It is how
   the relay's key is changed today.
3. Everything else it holds (its printers, their ids and values, its pairing's time) stays true, because the move keeps the ids
   and `paired_at`.

So the record it leaves behind says where it went, and the relay follows it
([the move, step by step](../../contracts/relay-caller.md#to-be-built-choosing-a-printer)).

```mermaid
sequenceDiagram
  participant P as Page
  participant R as Relay
  participant C as Printer connector
  P->>R: move to configuration B
  R->>R: record in A becomes moved, to B
  R->>R: records in B written
  R-->>C: held sync ended, a token naming B
  R-->>P: 200, configuration B
  C->>R: if none was held, sync, token names A
  R->>R: A is moved, so B
  R-->>C: answer with a token naming B
  C->>R: sync, token names B
```

- **The one write** that makes the record `moved` decides everything. A restart between any two steps is finished by the
  next tick of any relay, and before it by the printer connector's own request, a further move or a new pairing.
- **What a user did after a move stands.** Each move has a count, `moves`, which every record it writes keeps. A step writes over
  another record only when that one's count is lower, so a move finished late brings back neither a printer
  connector or printer removed meanwhile nor one moved on.
- **One function** resolves a token to its record (`paired_connector`, `removed_pairing` and their use for telemetry all call
  it). It follows `moved` from record to record, never the same one twice, and compares the token's pairing with the
  last record alone. It answers the configuration to act in, which the route then uses in place of the token's.
- **The new token** goes out with each sync answer until a request arrives with it. The move wakes a held sync
  (`_wake_connector`), so the printer connector is heard in the other configuration at once and its printers can be sent to.
- **Every printer goes along, whatever its state.** One being removed stays so, and one being added is given up with the result
  `not_added`; the printer connector is told to forget both, so neither stays in its settings file unknown to
  the relay.
- **A pairing whose token is not collected yet** goes along with its code, and is collected or undone there.
- **Moving back** replaces the `moved` record by a `paired` one, and the other becomes `moved`.
- **A token that names no pairing** is followed in the same way; the token it is given names one.
- **The files of its prints** are removed from the printer as before: `_files_named` looks in the delivery jobs of
  `moved_from` too.
- **A print under way** goes on at the printer. Following it ends with `delivery.printer_moved`; the printer's status then shows it
  like any print PenguinSlicer does not follow. The move is never refused for it, as a removal is not.

## What was made before

| What | How it is met |
|---|---|
| A page of before | `groups`, every route without `configurations=all`, and every answer keep their form, so it goes on with its one Onshape group. Its company header is ignored, and it then uses the first of `groups` or the one it stored. It reads the History's new lines as "Changed Shop." A printer connector moved away is gone from its list |
| A new page and a front server of before (a deploy's overlap) | Each new shape says what its absence means. `front.group_not_allowed` on any request, `front.bad_request` to a `PATCH` of a printer connector, and `front.slice_unknown` to `POST /api/printer/deliveries`, from a front server older than the page are retried quietly, as `retry.js` does for two others. So a send of parts sliced in another configuration never drops the slice |
| A stored plate of before | Its form stays 1 and nothing is rewritten. Its target's printer id is looked up in the whole list, which tells its configuration; when it is there, that is the plate's `group`. A printer type for download keeps the plate's own `group`. A plate whose `group` the user no longer has keeps its parts, and its target goes by the rule for a printer that is gone, with its line |
| The browser's last printers of before (`lastPrinter/<group>`) | Read once, when `last_printer` is `null`, the configurations in order. Never written again |
| A sign-in cookie of before | Read as it is (its format stays 1). It has no `groups_read_at`, so its user's groups are read at the next `GET /api/me`, once when that succeeds. Nobody signs in again for it, since a failed reading is answered from the cookie. Going back to the front server of before works: it ignores the field |
| A sliced file's record of before | `sent_under` missing means none |
| A printer connector of before | No change. One that was off during the move is served when it comes back, however late |
| Two relays during a deploy | The one of before reads `moved` as not paired and answers `403`, which both printer connectors take as a reason to ask again later, and keep their token and printers. The new one then answers. The history lines of a move stand under `moved`, never in `history_due`, so the one of before does not write them off |
| The front server of before, put back after a move | Printer connectors that have their new token work. One still holding the old token waits until the new front server is back |

## Documentation

Each unit changes its pages to say what the product then does, by
[the writers' brief](../specs/2026-12-21-documentation-design-details.md#the-writers-brief). `privacy.md` gains the last printer
used; `errors.md` and the error report's contract gain `delivery.printer_moved`; `signing-in.md` says that groups are
read again after 30 days and how to see one sooner; `glossary.md` gains "configuration" and "Only me". `set-up-a-printer.md`
and `printer-models.md` are not reworked. The pictures are retaken at the join, since the header is in every one.

## After the units: the join

1. Merge the three branches into `feature/printer-choice`; `make -C docs/user render`.
2. `DISPLAY=:99 make -C wizard docs-pictures`, then render again.
3. All the suites below, with `make -C together test`. Its walks change where the menus moved.
4. One review of the whole by someone who did not write it, and a cold reader for the changed pages.

## Risks, riskiest first

1. **The configuration changes while the page is open** (wizard-steps). Risky because every step, the slicing and the open form were written for one
   set for the whole visit. Two answers may cross, and a sliced plate may meet filaments it was not sliced with.
   Held by the tests W5 to W9, which put the answers in each order.
2. **The move** (server). Risky because it goes through printer connectors already running, and is cut by restarts at
   any point. Held by S6 to S10, with the released Rust connector and the previous Python one.
3. **Two relays at once** (server). Risky because the relay of before does not know `moved`. Held by S11.
4. **The pages of before** (server). Held by S12, which plays the requests the page of before makes.
5. **The join of the two wizard units.** Risky because each tests the other's part only through the table above. Held by W14 and the browser suite at the join.

## Verification

Write each test before its code. `TESTS` names one file while working. The three units' own commands:

- server: `make -C delivery test` and `make -C front test` (first `make -C front install`, `make -C docs/user install`, `make -C delivery install`, and
  `make -C delivery released-connector COMMIT=3717e64c`).
- wizard-steps and wizard-configuration: `make -C wizard test`, then `DISPLAY=:99 make -C wizard test-browser`.

| | Guarantee | Test | Command |
|---|---|---|---|
| S1 | Everyone has Only me, first, with the id a user in no Onshape group has now; `/api/me` has the examples' form | `front/tests/test_groups.py::test_me_lists_only_me_first_then_the_groups`, `::test_only_me_of_a_user_in_no_group_is_the_group_they_had` | `make -C front test` |
| S2 | A request for a configuration that is not the user's is refused, in the header and in a move; `configurations=all` and `GET /api/configurations` hold no other's, and the second is `503` when the state bucket does not answer | `front/tests/test_groups.py::test_a_configuration_of_someone_else_is_refused`, `::test_the_configurations_are_the_cookies_alone`, `::test_the_configurations_without_the_state_bucket_are_503`, `front/tests/test_printer_routes.py::test_a_move_to_a_configuration_of_someone_else_is_refused`, `::test_all_configurations_are_the_cookies_alone` | `make -C front test` |
| S3 | The printers and the delivery jobs of every configuration in one answer, each naming its own, counted once in the limit | `delivery/relay/tests/test_relay_every_configuration.py::test_the_lists_hold_each_configurations_items_in_order`, `::test_mine_holds_every_configurations_jobs`, `::test_it_counts_once` | `make -C delivery test` |
| S4 | The last printer is the user's, from any configuration; a refused send does not change it; a bucket that fails stops neither the send nor `/api/me` | `front/tests/test_last_printer.py` (one test for each) | `make -C front test` |
| S5 | A sliced file goes to a printer of another of the user's configurations, never another user's file, and is kept while that delivery job lives; `sent_under` is written first, a failed write refuses the send before the relay is asked, and a refusal by the relay after it keeps nothing | `front/tests/test_printer_send.py::test_a_sliced_file_of_another_configuration_is_sent`, `::test_a_send_whose_configuration_is_not_written_never_reaches_the_relay`, `::test_a_send_refused_after_the_write_does_not_keep_the_file`, `front/tests/test_two_hours.py::test_a_file_sent_in_another_configuration_is_kept_while_its_job_lives` | `make -C front test` |
| S6 | A move takes the printer connector and all its printers, ids, names, nozzles and every other field kept, and leaves none behind; a printer being removed or added is forgotten by the printer connector at its next sync and can be added again; the files of its prints are still removed | `delivery/relay/tests/test_relay_move_connector.py::test_the_connector_and_its_printers_are_in_the_other_configuration`, `::test_a_printer_being_removed_is_forgotten_there`, `::test_a_printer_being_added_is_forgotten_there`, `::test_the_file_of_a_print_from_before_the_move_is_removed` | `make -C delivery test` |
| S7 | A running printer connector goes on by itself: its old token is served, it is given one for the other configuration, and it prints a send made there | `delivery/tests/test_move_together.py` with the Python connector; `delivery/tests/test_released_rust_connector.py::test_a_move_needs_nothing_at_the_computer`; `delivery/tests/test_previous_connector.py::test_a_move_needs_nothing_at_the_computer` | `make -C delivery test` |
| S8 | A move cut after any one write is finished by the next tick, in either relay, or by the printer connector's request before it, which meets no bare `403` (`503` while the store fails); finished late, it undoes nothing done since | `test_relay_move_connector.py::test_a_move_cut_after_any_write_is_finished` (one case for each write), `::test_a_request_finishes_a_cut_move_or_is_503`, `::test_a_move_finished_late_leaves_what_was_done_since` (cut before `finished`, then: the printer connector removed there, a printer removed there, the printer connector moved on) | `make -C delivery test` |
| S9 | Moved twice, moved back, off during the move, removed after it, moved before its token was collected: each is served or told removed rightly. A held sync ends at the move with the new token | `test_relay_move_connector.py::test_moved_twice`, `::test_moved_back`, `::test_off_during_the_move`, `::test_removed_after_the_move`, `::test_a_pairing_not_collected_yet_is_collected_after_the_move`, `::test_a_held_sync_ends_at_the_move` | `make -C delivery test` |
| S10 | A refused move changes nothing; a repeat answers as the first; both Histories have one line each; a live delivery job ends with `delivery.printer_moved` in its three forms, and its print is then shown as one not followed | `test_relay_move_connector.py` (a test for each), `front/tests/test_printer_history_writer.py::test_a_move_is_in_both_histories` | `make -C delivery test`, `make -C front test` |
| S11 | The relay of before, alive beside the new one, changes no record of a move and writes off none of its history lines | `delivery/relay/tests/test_relay_two_relays.py::test_a_moved_record_is_left_alone_by_a_relay_that_does_not_know_it` | `make -C delivery test` |
| S12 | A page of before keeps working | `front/tests/test_printer_routes_before.py::test_the_page_of_before_gets_the_answers_it_had`, `front/tests/test_groups_read_again.py::test_the_company_header_is_ignored` | `make -C front test` |
| S13 | Groups are read at sign-in and again after 30 days, one request each; any failure, a refused renewal included, is answered from the cookie with `200`; a cookie of before is read and its groups once | `front/tests/test_groups_read_again.py::test_read_again_after_30_days`, `::test_a_failure_leaves_the_cookie` (a case for no answer, `429`, `500`, a refusal and a refused renewal), `::test_a_cookie_of_before_is_read_again_once` | `make -C front test` |
| S14 | Each built shape is the contract's example | `front/tests/test_printer_examples.py`, and `python3 contracts/scripts/check_to_be_built.py` with the folder empty again | `make -C front test` |
| W1 | Printer, Nozzle, Filament, Profile; no printer greyed for a filament | `wizard/tests/settings-choice.test.js` "the fields in their order, no printer greyed" | `make -C wizard test-page` |
| W2 | Headings with several configurations, none with one, in both printer menus, the widget and the open Filament and Profile menus; the widget counts all the printers; one printer type for download under two headings is two rows, each of which can be chosen | `settings-choice.test.js`, `send-choice.test.js`, `printer-icon-several.test.js`, each "headings by configuration"; `printer-icon-several.test.js` "counts every configuration's"; `settings-choice.test.js`, `send-choice.test.js`, each "one type for download in two configurations" | `make -C wizard test-page` |
| W3 | The gear between help and widget on every screen, no "Config:" line, three summary lines on every step | `wizard/tests_browser/test_panel.py::test_the_top_line_and_the_summary_on_every_step` | `make -C wizard test-browser` |
| W4 | New parts start on the last printer, else the first connected, else a printer type for download, else the built-in default's | `wizard/tests/plate-target.test.js` "where new parts start" | `make -C wizard test-page` |
| W4a | The opening reads the list before any configuration, and then that of the target alone; a new tab takes up the last used plate of any configuration; a list that does not come holds nothing up | `wizard/tests/opening.test.js` "the last printer in another configuration", "a plate of any configuration", "the list does not come" | `make -C wizard test-page` |
| W5 | Another printer keeps the parts and takes its configuration's filaments and profiles | `wizard/tests/opening-configuration-in-use.test.js` "the parts stay, the menus are the other configuration's" | `make -C wizard test-page` |
| W6 | The same names stay, by name and not by id; otherwise one is chosen and the line says so | the same file, "by name", "no such profile", "no such filament" | `make -C wizard test-page` |
| W7 | Two quick changes of printer end on the last, whichever answer comes first | the same file, "answers that cross" | `make -C wizard test-page` |
| W8 | On the Send step parts that suit go as they are, across configurations, with no line and no slicing | `wizard/tests/sending-several.test.js` "a printer of another configuration takes the parts as they are" | `make -C wizard test-page` |
| W9 | When something must change first, the line, Change settings and Go back; a missing filament or profile sends to the Settings step | `sending-several.test.js` "what has to change first" | `make -C wizard test-page` |
| W10 | A busy printer names a free one of any configuration, same type and nozzle | `wizard/tests/send-choice.test.js` "a free printer in another configuration" | `make -C wizard test-page` |
| W11 | A followed print survives a change of printer and names its own configuration on every request | `wizard/tests/printing.test.js` "followed across configurations" | `make -C wizard test-page` |
| W12 | A stored plate of before opens with its parts and its printer's configuration; a plate of a configuration the user no longer has keeps its parts, at the opening and when a request is refused while the page is open | `wizard/tests/open-plate.test.js` "a plate of before", `wizard/tests/groups.test.js` "refused while open keeps the parts" | `make -C wizard test-page` |
| W13 | A front server of before is enough for the new page during a deploy | `wizard/tests/opening.test.js` "a front server of before", `wizard/tests/retry.test.js` "an older server's refusals" (each of the three, the send's among them) | `make -C wizard test-page` |
| W14 | The gear opens the configuration screen on the printer's configuration, on Only me with no printer | `wizard/tests/config-shown.test.js` "what it opens on" (wizard-configuration) | `make -C wizard test-page` |
| W15 | Choosing another configuration there shows and edits it, its History included, and leaves the printer and the parts; a filament only that one has is described by its own catalog entries | `config-shown.test.js` "another one shown", "a filament the configuration in use lacks" | `make -C wizard test-page` |
| W16 | Unsaved changes are asked about; a change of the configuration in use leaves the screen open | `config-shown.test.js` "unsaved", "the printer changes meanwhile" | `make -C wizard test-page` |
| W17 | The name is a menu, or plain text with one configuration; narrow, the second line | `wizard/tests_browser/test_config_area_navigation.py::test_the_configurations_menu_at_both_widths` (wizard-configuration's, beside its `test_config_*`) | `make -C wizard test-browser` |
| W18 | A printer connector is added to the configuration named | `wizard/tests/printers-tasks.test.js` "added to the configuration shown" | `make -C wizard test-page` |
| W19 | The field Configuration, its line only once another is chosen, one request, each refusal shown | `wizard/tests/printers-section.test.js` "moving a printer connector" | `make -C wizard test-page` |
| J1 | The real page, front server, relay and printer connector agree on a move, and a send then reaches the printer | `together/tests/test_browser_printer.py::test_a_printer_connector_moved_to_only_me_prints`, written at the join. No faster test shows the four together | `make -C together test` |
| J2 | The documentation says what the product does | `python3 contracts/scripts/check_docs.py` | `make -C front test` |
