# Contracts

The shapes that pass between components. A component depends on these and on nothing else
outside its own folder.

| Contract | Passes from | To | Defined in |
|---|---|---|---|
| Part set | The Onshape integration, or a file upload | Wizard | [part-set.md](part-set.md) |
| The wizard's requests and the front server's answers | Wizard | Front server, and back | [wizard-front-server.md](wizard-front-server.md) |
| The Onshape integration and the front server: a pick turned into a part, the lines of the page in Onshape's panel, the small scripts of signing in there, and the browser half's interface to the wizard (phase 4) | The Onshape integration's browser half | Front server, and back; and the wizard | [onshape-front-server.md](onshape-front-server.md) |
| Claude and the front server: signing in, the tools, the files Claude sends and the following of a print | Claude | Front server, and back | [claude.md](claude.md) |
| The front server and the plate engine: the messages with the program that runs the wizard's code for Claude | Front server | Plate engine, and back | [plate-engine.md](plate-engine.md) |
| Configuration | Front server | Wizard | [configuration.md](configuration.md) |
| Table of settings | Slice service, through the front server | Wizard | [settings-table.md](settings-table.md) |
| Plate configuration | Wizard, through the front server | Slice service | [plate-configuration.md](plate-configuration.md) |
| Sliced file | Slice service | Front server, then printer delivery | [sliced-file.md](sliced-file.md) |
| The slice service's HTTP interface: the front server's requests and the slice service's answers | Front server | Slice service, and back | [slice-http-interface.md](slice-http-interface.md) |
| The relay and its caller: the calls the relay offers inside the front server's process, what the front server supplies, and the relay's records (phase 5) | Front server | Printer delivery's relay, and back | [relay-caller.md](relay-caller.md) |
| The connector and the relay: the connector's requests to the relay under `/printer/` and the relay's answers, the two halves of printer delivery, which deploy at different moments (phase 5) | Printer delivery's connector | Printer delivery's relay, and back | [connector-relay.md](connector-relay.md) |
| Error report | Every component | Its caller | [error-report.md](error-report.md) |
| Progress report | Every component | Its caller | [progress-report.md](progress-report.md) |
| Sentry's kinds and attributes: the errors and log lines sent to Sentry, their tags and attribute names | The front server, the slice service and the deploy command | Sentry, read back by the deploy command's Sentry commands | [sentry-events.md](sentry-events.md) |

A contract describes the code as built unless it says otherwise; what a later phase adds
(hosting, signing in with Onshape and signing out in phase 3, the Onshape panel in phase 4,
printers in phase 5) is marked where it appears, with its phase. Each name and shape here is fixed
for the builders of both sides: no contract leaves a name for one builder to settle alone.

## Rules

- **Each record kept in the state bucket carries the number of its format,** in a field
  named `format`, an integer counting from 1: the group's configuration document, and every
  record the front server or the relay writes there. A component reads every format up to
  its own and refuses one it does not know, saying so in the log, so that a record written
  by an older front server is read by a newer one and a record written by a newer one is
  never misread by an older one
  ([the architecture](../docs/architecture.md#old-and-new-versions-together)). A change
  that a reader of the previous version could not read takes a new number; a field added
  with a meaning when it is left out does not. The part set and the table of settings
  carry a format number by the same rule, though neither is kept in the state bucket.
- **One name for one thing.** A field that means the same thing in two contracts has the
  same name in both: `printer`, `filament` and `process` for Orca's profile names,
  `overrides` for settings that replace values of the process profile, `units` (`"mm"` or
  `"in"`) for a part's units label, `sha256` for the hash of a part's bytes.
- **The printer connector has one name.** The program that runs on a computer that reaches
  the printer is the printer connector, in code, file names, documents and the sentences a
  user reads ([the design of Thu 2026-12-03](../docs/specs/2026-12-03-printer-after-first-prints-design.md),
  "The words a user reads"). `python3 contracts/scripts/check_no_old_name.py` (standard
  library only), run by the front server's fast suite, lists the tracked files and fails, naming the
  file and the line, when its name of before the rename is in a file's text or name, in any
  letter case. It passes over the dated records under `docs/` (specs, plans, build
  records, handoffs, research and the mockup), the words tests that spell the old name in
  their own patterns, the relay's test records written before the rename, and Python's own
  thread flag in a Python file's parsed code: the keyword argument set to `True` or `False`
  in a call to `Thread` or `Timer`, and the attribute read or set on a receiver named
  `thread`, `self` or `deadline`.
  `--self-test` plants the old name in a field, a test's name, a file's name, a JavaScript
  attribute, a module path, a Python parameter, another receiver's attribute, another
  call's keyword and a string, and fails unless the check fails on each.
- **A field is retired, never removed.** When a sender stops sending a field that was
  released, the field stays in its contract's table, marked retired with the day, saying
  what a sender of before sent in it and what a reader of each side does now: a reader of
  now goes on taking a body that carries it, and a reader of before, given nothing, reads
  the field's meaning when it is left out. Its name is never given to anything else. The
  telemetry body's `version`, retired on Sat 2026-12-05 when the printer connector's code id
  and build time took the place of its version number
  ([the connector and the relay](connector-relay.md#old-and-new-together)), is the first.
- **A change in one commit.** Example files for each contract are in `examples/`. A change
  to a contract changes its definition, its examples and the tests of every component that
  uses it, in one commit.

## Shapes not yet built

A name or shape fixed for a later pull request, before any component builds it, is written
into its contract under a heading that begins "To be built" (for printer delivery after the
first prints, "To be built: printer delivery after the first prints"), each with the pull
request that builds it. Its examples go under
[examples/to-be-built/](examples/to-be-built/README.md), whose README lists every file
there, with what it is and the pull request that builds it. No component's test reads an
example there as built, so `main` keeps working between pull requests. The pull request
that builds a shape moves its text out of "To be built" into the body of the contract, moves
its example over the as-built one of the same path under `examples/`, and deletes it from
`to-be-built/` with its row. Every shape of printer delivery after the first prints and of
the three stages of [the plan before other Onshape groups](../docs/plans/2026-12-17-before-other-groups-plan.md)
of [the user documentation's build plan](../docs/plans/2026-12-21-documentation-plan.md), of
[Prusa printers](../docs/specs/2026-12-29-prusa-printers-design.md) and of
[choosing a printer](../docs/plans/2027-01-01-printer-choice-plan.md) is built.

`python3 contracts/scripts/check_to_be_built.py` (standard library only) holds the folder to
these rules, and the front server's fast suite runs it: every file is in
the README and every row has its file; every example parses, a stream example line by line;
every error report among them has the error report's required fields, and its `message`
and `remedy` hold neither a word a user never reads nor the words of before the rename; every
code of a "To be built" table whose row names an example has that example; and no example
there has the same bytes as the as-built one of the same path. An example that a table
headed "Example" and "Keys" under a "To be built" heading names has exactly the keys its
row lists, at its top and at each key path the row lists keys under; every example under
`to-be-built/connector-relay/` has such a row.
`--self-test` plants one bad file of each kind and fails unless the check fails on each.

## Sizes a user reads

This is the one rule for every size of a file that a user reads, in a sentence of any
component and on any screen of the wizard, so that the wizard and the servers show the same
figure for the same bytes. A kilobyte is 1,024 bytes and a megabyte 1,048,576 bytes, written
"kB" and "MB". With `n` the number of bytes:

1. Under 1,024 bytes, the size is written in bytes: "1 byte", "684 bytes", "1,000 bytes".
2. Otherwise `t = ceil(10 n / 1,024)`, the size in tenths of a kilobyte rounded up, in whole
   numbers (`(10 n + 1,023) // 1,024`). If `t` is under 10,240, the size is `t` tenths of a
   kilobyte: "1 kB", "12.4 kB", "1,023.9 kB".
3. Otherwise `t = ceil(10 n / 1,048,576)` (`(10 n + 1,048,575) // 1,048,576`), and the size is
   `t` tenths of a megabyte: "1 MB", "7.5 MB", "50 MB", "51.3 MB".

The figure is written with a comma between thousands, and with its one decimal only when that
decimal is not 0 ("50 MB", never "50.0 MB"), then a space and the unit. It is always rounded
up, never to the nearest, so that a file over a limit never reads as the limit itself and a
file within it never reads as more: the part limit of 7,864,320 bytes reads "7.5 MB" and
7,864,321 bytes "7.6 MB"; the sliced file's limit of 52,428,800 bytes reads "50 MB". A
sentence that states a limit states it by this rule ("larger than 7.5 MB"), and never in
bytes. Memory is counted in the same megabyte, and every document of PenguinSlicer writes
sizes and memory in these units, "kB" and "MB".

One exception: the sizes of sliced files the documents give from measurements (0.08 to
14.1 MB on the plates measured, with 2.7, 8.8 and 10.8 MB among them) are in megabytes of
1,000,000 bytes, as they were measured, and stay so until they are measured again. By this rule each
reads about 5 percent less: the largest, 14,129,734 bytes, reads 13.5 MB.

Each component writes the rule once, in one function with tests at each boundary named above
(1,023 and 1,024 bytes; 1,048,473 and 1,048,474 bytes, where kilobytes give way to megabytes;
the two limits and one byte over each), and uses it for every size it shows.
