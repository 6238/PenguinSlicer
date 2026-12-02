# Record of batch "contracts": the owner's phase 2 feedback in the contracts, the plan and the architecture

Built Wed 12-02 13:58 PT to Wed 12-02 14:20 PT, on the branch `feedback/phase-2-review` in the
worktree `.worktrees/fb-integrate`, from [the owner's feedback](../../../phase-2-review-feedback.md)
and [the measurement of nested parts](measure-nesting.md). This batch changed what passes
between components and the shared figures, so that the four lanes can build against them
without talking to one another. It changed no component's code or tests; the only code is
[contracts/scripts/make_nesting_plates.py](../../../../contracts/scripts/make_nesting_plates.py).

Every contract section changed here that the code does not yet do is marked *to be built*
with the item's number, as the contracts' rule asks (a contract describes the code as built
unless it says otherwise). The lanes remove those marks as they build.

## What was built, item by item

- **Item 14, the spacing rule.** [The spacing rule: shadows](../../../../contracts/plate-configuration.md#the-spacing-rule-shadows):
  an instance's shadow is the union of its triangles projected onto the plate; the distance
  between two instances is the least distance over pairs of projected triangles, 0 when they
  touch or overlap; each check within 0.005 mm of that; the margin and height rules keep the
  footprint and the height; figures 5 mm and 12 mm, with the measurement behind them. Eight
  new shared plates (nested corners with supports off and on, a spacer in a ring's hole, two
  ledges overhanging towards each other) and three new parts (`corner.stl`, `ring.stl`,
  `ledge.stl`), written by the new script, which also checks every plate of the folder on
  shadows. Limits and Checks name shadows.
- **Item 20, sizes.** [Sizes a user reads](../../../../contracts/README.md#sizes-a-user-reads),
  the one rule for every size shown (kB of 1,024 bytes, MB of 1,048,576, rounded up to a
  tenth). A part at most 7,864,320 bytes and 157,284 triangles; the front server refuses from
  7,864,321 bytes; the sliced file's limit reads "50 MB". In the part set, the plate
  configuration's limits, both HTTP contracts, the relay's caller and the sliced file.
- **Item 21, failure sentences.** [The error report](../../../../contracts/error-report.md)
  rewritten: two kinds of failure, the service's one message and remedy, what a user never
  reads, what Details may hold, and the kind of every code of the slice service, the front
  server, printer delivery and the wizard. Seven examples rewritten, one added
  (`error-report-service.json`). The plan's standing requirements "Errors" and "Words" say
  the same.
- **Item 18, four waiting.** Both HTTP contracts and the architecture: one running, four
  waiting, the fifth told busy.
- **Item 19, the slice service's lines at a deploy.** [Gathered before it exits](../../../../contracts/slice-http-interface.md#gathered-before-it-exits)
  in the slice service's HTTP interface, with the new field `stopping` of `GET /log` and its
  example; gathering every 5 seconds. [The architecture's section](../../../architecture.md#the-slice-services-lines-at-a-deploy)
  rewritten as decided and moved under "Restarts and deploys"; the table of state, the
  crash paragraph and "Where it goes" follow it. The plan's phase 3 holds the hosted tests.
- **Item 27, the four text settings.** [The table of settings](../../../../contracts/settings-table.md#how-it-is-made)
  marks them not offered with their reasons, 334 settings; the plate configuration refuses
  them as it refuses the others not offered. The plan's "keep every slicing setting
  reachable" reworded in phase 1 and phase 2.
- **Item 15, the seconds expected.** [A slice job's reports](../../../../contracts/progress-report.md#a-slice-jobs-reports):
  still sent and logged, shown by no user interface; the plan's standing requirement
  "Progress" says so.
- **Item 9, the term.** "advanced settings" in every contract that named advanced mode
  (settings table, configuration, the wizard and the front server).
- **Item 24, groups.** The contract states how groups are carried (the cookie lists them), so
  [`GET /api/me`](../../../../contracts/wizard-front-server.md#get-apime) and "The current
  group" state the cap by size: 3,800 bytes, Onshape's order, the rest dropped, a log line.
- **The plan's future work.** Arrange packing true outlines (14); a better estimate of
  slicing time (15); profiles for the real printer with the High Flow speeds and what the
  feedback records of Orca 2.5, unverified (28), and the item "Taking Orca 2.5.x" pointing
  to it. The answered owner's question on the slice service's lines removed from phase 2.
- **Item 1, in passing.** The plate configuration's contract and the architecture said a
  plate begins at "New plate"; they now say when the user removes all parts.

## Decisions made

1. **A second term, "shadow".** The spacing rule measures the *shadow* (the true outline);
   *footprint* keeps its meaning, the convex hull, which the margin rule, the centre and
   Arrange use. One word for each thing, rather than "footprint" meaning two things.
2. **The figures stay 5 mm and 12 mm**, measured on shadows, as the measurement supports: 5 mm
   has 4 mm to spare with supports off, and 8.5 mm let nested supports cross with supports on.
3. **The tolerance is 0.005 mm for each check** against the exact definition, so the checks
   agree outside a band of 0.005 mm and the plates' 0.01 mm step is twice it. A tighter bound
   would forbid a check in single precision or with outlines simplified to 0.001 mm.
4. **New parts for the nested plates**, not the bracket: two brackets nested 12.01 mm apart no
   longer have overlapping hulls, so they would not try what the owner asked. The corner (an
   L of 60 mm arms) gives overlapping hulls at both figures.
5. **The overhang plates give the same verdict on hulls and on shadows** (a ledge's hull is its
   shadow); they guard against a check that measures the first layer, which would pass the
   failing one. The nested and ring plates are those that fail on hulls.
6. **The new plates are written by a script under `contracts/scripts/`**, standard library
   only, since this batch may not change `slice/scripts/make_placement_parts.py`. Its
   `--check` measured the thirteen older plates on shadows too: each gives the same answer,
   so none of them changes.
7. **Sizes are rounded up, never to the nearest,** so a file over a limit never reads as the
   limit and one within it never reads as more (the wizard already rounded up its over-size
   notification). Under 1,024 bytes a size is in bytes; kB give way to MB when the rounded
   kB reach 1,024.
8. **The part's byte limit is 7,864,320 exactly,** the owner's 7.5 x 1,024 x 1,024, not
   84 + 50 x 157,284 = 7,864,284; the largest binary STL is 36 bytes under it. The front
   server's refusal is "one more than the limit", the rule of today.
9. **The over-size sentence states only the limit in MB** ("larger than 7.5 MB"), dropping the
   triangle count, which no longer equals the byte limit.
10. **The two kinds are named "a failure the user can act on" and "a failure of the
    service".** The service's words: "Something went wrong inside PenguinSlicer." and
    "Nothing you did caused it; if it happens again, tell the PenguinSlicer team." The remedy
    never offers to try again; a user interface offers it by its button (Slice again) or its
    quiet retry only when `retryable` is true.
11. **Kinds of the doubtful codes.** The service's: `slice.orca_crashed` (the owner named
    "what crashed"), `slice.bad_plate_configuration`, `slice.bad_units`,
    `slice.part_missing` without `missing_parts`, `slice.profile_unreadable` (so it leaves the
    wizard's Back to Settings row), `delivery.request_too_large`. The user can act on:
    `slice.out_of_memory` ("This plate is too large to slice.", no figure), `slice.timeout`,
    `slice.busy`, `slice.stopping`, `front.onshape_unreachable`, every other `delivery.*`
    (the printer and the computer beside it are the user's group's).
12. **`slice.bad_overrides` for a setting outside the table** says "The setting ... cannot be
    changed here." and puts the reason in the detail, since the reasons ("it names a file on
    the server") speak of the inside. The classification file's reasons stay as written,
    for the detail.
13. **`slice.part_missing` with `missing_parts`** says "2 of this plate's parts must be sent
    again.", not that the slicer no longer has them (a cache of the inside).
14. **Details hold only** Orca's sentence on the two gap failures, with the slice service's
    words of where to look, and a failed print's `failure_details`; never a code, the detail,
    an id or a time. A failure of the service has no Details.
15. **"The slicer" and "the server" stay allowed** in a sentence a user can act on (busy,
    slow, restarting); the banned list is of the inside: disk, files and folders, memory,
    "needs fixing", crashes, settings files, HTTP words, codes, names of components.
16. **The detail of a failure of the service starts with the component's own sentence**, the
    one a user no longer reads, so support reads the same words as before.
17. **The receipt of the slice service's lines is a `GET /log` whose `after` reaches its last
    line**; the new field `stopping` makes the front server ask again at once, so the wait is
    at most about one interval. The bound is 10 seconds: 5 for the interval, 5 of margin for
    one late gathering and the round trips. Past it the line
    `slice_service_lines_not_gathered` goes to standard error only. A second stop ends the
    wait. A front server of the previous version meets the bound, as old and new versions
    together allow.
18. **The architecture's section moved** from "What is undecided" to "Restarts and deploys",
    under the same heading, so every link to it still works; "What is undecided" now says
    nothing spanning two components is open.
19. **The kind "text" stays in the table's format** for a later Orca, though no setting of
    the pinned Orca has it. The table's new size, about 366 kB and 33 kB compressed, was
    measured by removing the four settings from today's `table.json`; the slice lane's
    generated table gives the exact figure.
20. **The page's report field value `advanced`** (the step, in `POST /api/reports/*`) is not
    renamed: it is a code value, and renaming it would break a page of the previous version.
    Links to the wizard's heading "Advanced mode" keep their anchor until the wizard renames
    it.
21. **The plan gains "Profiles for the real printer"** in its known future work, since it had
    no item for replacing the stock profiles for the feedback to point to.
22. **The plan's "Words" names one exception**, "the PenguinSlicer team", which item 21 calls
    for.

## Targets missed

- The contracts' rule "a change to a contract changes its definition, its examples and the
  tests of every component that uses it, in one commit" is not met by this batch on purpose:
  the assignment forbids changing components' tests. Until the lanes build, these tests fail
  against the new examples (checked Wed 12-02 14:13 PT):
  - slice service (7 of the four files run): `tests/test_log_buffer.py` (the field
    `stopping`), `tests/test_web.py` (the part's byte limit twice, the parts-missing
    sentence, the no-user-key example), `tests/test_errors.py` (the parts-missing example),
    `tests/test_placement_plates.py` (the set of 21 plates);
  - wizard: `tests/geometry/placement.test.js` (the count of plates; `nested-pass.json`,
    `nested-supports-pass.json` and `ring-pass.json`, which fail on hulls) and
    `tests/plate-configuration.test.js` (the count);
  - front server, not run: `tests/test_parts.py`, `tests/test_slices.py`,
    `tests/test_slice_standin.py`, `tests/slice_standin.py`, `tests/test_printer_requests.py`,
    `tests/test_printer_send.py` and `tests/test_relay_fake.py` read the changed examples;
    `wizard/tests/fakes/printer-codes.json` and `printer-cases.json` copy four of them.

## Not done

- Nothing a user sees was changed by this batch, so there are no pictures.
- The components' own documents (guides, details files) are left to their lanes, including
  the slice service's guide's "8.5 mm sliced every pair", true only of parts side by side.

## Needed from another lane

- **Printer delivery's `delivery.request_too_large`** (in `delivery/relay/penguin_delivery_relay/errors.py`)
  must carry the service's words. No lane owns `delivery/`; the front server lane is the
  nearest, since the relay runs in its process.
- **Every lane:** remove the *to be built* marks of the sections below as each is built.

## For each lane

### Slice service

- [plate-configuration.md](../../../../contracts/plate-configuration.md):
  [The spacing rule: shadows](../../../../contracts/plate-configuration.md#the-spacing-rule-shadows),
  [Shared plates for the placement checks](../../../../contracts/plate-configuration.md#shared-plates-for-the-placement-checks)
  (21 plates; `tests/test_placement_plates.py` accepts the eight written by
  `contracts/scripts/make_nesting_plates.py` and may run its `--check`;
  `make_placement_parts.py` keeps the thirteen), [Settings in phase 2](../../../../contracts/plate-configuration.md#settings-in-phase-2)
  (the four text settings refused; the sentence for a setting outside the table),
  [Limits](../../../../contracts/plate-configuration.md#limits) (`MAX_PART_TRIANGLES`
  157,284, `MAX_PART_BYTES` 7,864,320), [Checks](../../../../contracts/plate-configuration.md#checks) step 5.
- [settings-table.md](../../../../contracts/settings-table.md): How it is made, the kind
  "text", Rules (334); the classification file and the generated table.
- [error-report.md](../../../../contracts/error-report.md): Fields, Two kinds of failure,
  The service's words, What a user never reads, Every code and its kind (the slice service's
  table and its notes: `slice.out_of_memory`, `slice.bad_overrides`, `slice.part_missing`,
  `slice.part_too_detailed`, `slice.output_too_large`), Rules (the test over every code);
  examples `error-report-service.json`, `error-report-parts-missing.json`,
  `error-report-part-over-size.json`, `error-report-plate-configuration-over-size.json`,
  `slice-http/no-user-key.json`; the upload's remedies.
- [slice-http-interface.md](../../../../contracts/slice-http-interface.md): Rules for every
  request (While stopping), `POST /parts` (413 row), `POST /slices` (busy at four waiting),
  `GET /log` (field `stopping`), Gathered before it exits; example `slice-http/log.json`.
- [sliced-file.md](../../../../contracts/sliced-file.md): At most 50 MB (the sentence's "50 MB").
- [progress-report.md](../../../../contracts/progress-report.md): `expected_s`, still sent
  and logged.
- [contracts/README.md](../../../../contracts/README.md#sizes-a-user-reads): Sizes a user
  reads, for every size in a sentence.

### Front server

- [slice-http-interface.md](../../../../contracts/slice-http-interface.md): `GET /log`
  (gather every 5 seconds; ask again at once on `more`, and on `stopping` with lines),
  Gathered before it exits (the receipt it gives), `POST /slices` (busy at four, passed on).
- [wizard-front-server.md](../../../../contracts/wizard-front-server.md): The current group
  and `GET /api/me` (groups capped at 3,800 bytes of cookie, Onshape's order, a log line),
  `POST /api/parts` (refusal from 7,864,321 bytes; the 413 row), `POST /api/slices` (busy
  row), The front server's error reports (the kinds); examples
  `wizard-front/printer-state-bucket-unreachable.json`, `printer-pairing-bad-request.json`,
  `printer-send-bad-request.json`, `printer-send-not-ready.json`.
- [relay-caller.md](../../../../contracts/relay-caller.md): routing, the body bound of
  7,864,321 bytes.
- [error-report.md](../../../../contracts/error-report.md): Two kinds of failure, The
  service's words, What a user never reads, Every code and its kind (the front server's
  table, `front.sliced_file_too_large` "50 MB"; printer delivery's `delivery.request_too_large`),
  Rules (the test over every code).
- The stand-in slice service follows the slice service's examples above
  (`error-report-*.json`, `slice-http/no-user-key.json`, `slice-http/log.json`).
- [contracts/README.md](../../../../contracts/README.md#sizes-a-user-reads): Sizes a user
  reads, for its sentence of 50 MB.

### Wizard panel

- [contracts/README.md](../../../../contracts/README.md#sizes-a-user-reads): Sizes a user
  reads, one function for every size (a part's row, Download's notification, the over-size
  notification), and the part's limits 7,864,320 bytes and 157,284 triangles in its own
  check and sentences ([part-set.md](../../../../contracts/part-set.md) Rules).
- [error-report.md](../../../../contracts/error-report.md): Two kinds of failure, The
  service's words, What a user never reads (the wizard's own sentences too), Details, Codes a
  user interface acts on (the two new rows; `slice.profile_unreadable` and
  `slice.bad_plate_configuration` leave the Back to Settings and Back to Layout rows), The
  wizard's own.
- [progress-report.md](../../../../contracts/progress-report.md): A slice job's reports (the
  time elapsed only: no time left, no "taking longer").
- [settings-table.md](../../../../contracts/settings-table.md): 334 settings, the kind "text"
  kept; the term "advanced settings".
- [wizard-front-server.md](../../../../contracts/wizard-front-server.md): `POST /api/slices`
  (four may wait), `GET /api/me` (a dropped group is never offered), the printer codes'
  examples above (`wizard/tests/fakes/printer-codes.json` and `printer-cases.json`).
- [plate-configuration.md](../../../../contracts/plate-configuration.md): The plate and the
  submission (a plate begins when the user removes all parts).

### Wizard layout

- [plate-configuration.md](../../../../contracts/plate-configuration.md):
  [The spacing rule: shadows](../../../../contracts/plate-configuration.md#the-spacing-rule-shadows)
  (the definition, the 0.005 mm tolerance; the margin rule and the centre keep the footprint;
  Arrange keeps packing footprints), [Shared plates for the placement checks](../../../../contracts/plate-configuration.md#shared-plates-for-the-placement-checks)
  (all 21 plates, the counts in `tests/geometry/placement.test.js` and
  `tests/plate-configuration.test.js`), [Coordinates](../../../../contracts/plate-configuration.md#coordinates)
  step 2, [Limits](../../../../contracts/plate-configuration.md#limits) (`SPACING_MM`,
  `SPACING_SUPPORTS_MM` between shadows).

## For the owner to look at

- The service's words (decision 10): "Something went wrong inside PenguinSlicer." and
  "Nothing you did caused it; if it happens again, tell the PenguinSlicer team."
- `slice.orca_crashed` as a failure of the service (decision 11): a crash Orca meets on one
  part's geometry now tells the user nothing to change; its old remedy (another orientation
  or other settings) is gone with it.
- The size rule rounds up (decision 7): a 7,500,084-byte file reads "7.2 MB", one byte over
  7.5 MB reads "7.6 MB".
