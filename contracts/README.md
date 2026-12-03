# Contracts

The shapes that pass between components. A component depends on these and on nothing else
outside its own folder.

| Contract | Passes from | To | Defined in |
|---|---|---|---|
| Part set | The Onshape integration, or a file upload | Wizard | [part-set.md](part-set.md) |
| The wizard's requests and the front server's answers | Wizard | Front server, and back | [wizard-front-server.md](wizard-front-server.md) |
| Configuration | Front server | Wizard | [configuration.md](configuration.md) |
| Table of settings | Slice service, through the front server | Wizard | [settings-table.md](settings-table.md) |
| Plate configuration | Wizard, through the front server | Slice service | [plate-configuration.md](plate-configuration.md) |
| Sliced file | Slice service | Front server, then printer delivery | [sliced-file.md](sliced-file.md) |
| The slice service's HTTP interface: the front server's requests and the slice service's answers | Front server | Slice service, and back | [slice-http-interface.md](slice-http-interface.md) |
| The relay and its caller: the calls the relay offers inside the front server's process, what the front server supplies, and the relay's records (phase 5) | Front server | Printer delivery's relay, and back | [relay-caller.md](relay-caller.md) |
| Error report | Every component | Its caller | [error-report.md](error-report.md) |
| Progress report | Every component | Its caller | [progress-report.md](progress-report.md) |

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
- **A change in one commit.** Example files for each contract are in `examples/`. A change
  to a contract changes its definition, its examples and the tests of every component that
  uses it, in one commit.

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
