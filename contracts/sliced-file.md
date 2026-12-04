# Sliced file

What the slice service returns for a [plate configuration](plate-configuration.md): one
file, ready to send to the printer, and its summary. The file is what Orca Slicer exports
for a sliced plate, a `.gcode.3mf` archive. The slice service's HTTP interface serves the
file alone at `GET /slices/<job>/file`, and the summary, a JSON object, on its own at
`GET /slices/<job>/summary` ([The HTTP interface](../slice/README-details.md#the-http-interface)
in the slice service's details file). The Orca release is the one the slice service pins
([Orca Slicer](../slice/README-details.md#orca-slicer) in the same file).

The routes that carry the sliced file and its summary are those of
[the slice service's HTTP interface](slice-http-interface.md#the-sliced-file), and need the
user key. Everything in this file but its last section,
[To be built](#to-be-built-printer-delivery-after-the-first-prints), is true of the code as
built.

## Name

`<first part>[_plus<N>]-<YYYYMMDD-HHMM>.gcode.3mf`, for example
`Bracket_plus1-20261009-1432.gcode.3mf`:

- `<first part>` is the name of the part of the plate configuration's first instance,
  reduced to letters, digits, `-` and `_` (every other character becomes `_`, at most 40
  characters, `part` when nothing is left);
- `_plus<N>` is there when the instances use more than one part: `N` is the number of the
  other parts;
- `<YYYYMMDD-HHMM>` is the plate configuration's `local_time`, or the slice service's UTC time when
  `local_time` is missing or not in that form.

The name never ends in `-j` and seven or eight hexadecimal digits before the extension, so
it cannot be mistaken for a name that already carries a printer delivery's job suffix.
`GET /slices/<job>/file` offers the file under this name (its `Content-Disposition`).

## Contents

The archive is a zip. The slice service reads, and a printer delivery may rely on, these
entries:

| Entry | Meaning |
|---|---|
| `Metadata/plate_1.gcode` | The G-code of the plate. There is always exactly one plate, plate 1, and its header carries `; total layer number: <n>`. |
| `Metadata/slice_info.config` | Orca's slice summary: the predicted print time, the filament weight and length. |
| `Metadata/plate_1.json` | The objects sliced onto the plate. Its `bbox_objects` list holds one object per instance, named as the instance (`Bracket #1`), each name once and none blank. |

The profiles the plate was sliced with travel inside the archive, so a printer delivery
never needs to know the printer, filament, plate or nozzle.

## Summary

| Field | Type | Meaning |
|---|---|---|
| `file` | string | The sliced file's name (see Name), the name `GET /slices/<job>/file` offers it under. |
| `instances` | integer | The number of instances on the plate. |
| `print_time_s` | number or null | Orca's predicted print time, in seconds. |
| `filament_m` | number or null | The filament used, in metres. |
| `filament_g` | number or null | The filament used, in grams. |
| `layer_count` | integer or null | The number of layers. |
| `warnings` | array of strings | Orca's warnings for the plate, each as Orca wrote it, each once, sorted with the numbers in them read as numbers (`Block #2` before `Block #10`) so the same plate gives the same list every time; at most 300. Read from Orca's `result.json` and its debug log (the `result.json` of the pinned Orca holds only one of them). Empty when there are none. When a timeout or the memory watchdog stopped Orca after it wrote the sliced file but before it wrote `result.json`, the list holds only the warnings its debug log had by then (the slice service's log says so in `stop_note`). |
| `part_warnings` | array of objects | The slice service's own warnings about the parts, found on each part when it was uploaded, by itself, to the part store, each with `where` naming the part as the plate configuration names it; empty when there are none. Each has `code` (for example `slice.part_not_watertight`; the guide lists them), `message` (a sentence for the user), `where` (`part`) and `detail` (the evidence for the log). |

A number Orca did not report is `null` rather than a failure: the sliced file is still
good.

## Rules

- A sliced file is returned only when Orca sliced every instance: the slice service fails
  with `slice.left_off_plate` when an instance is missing from `Metadata/plate_1.json`,
  because Orca leaves an instance that is entirely off the plate out without an error.
- A sliced file is returned only when every entry of the archive passes its checksum: a
  file Orca cut short or damaged anywhere fails with `slice.unreadable_output`.
- A complete sliced file is returned even when a timeout or the memory watchdog stopped
  Orca in the moment after it wrote the file: complete means it is under its final name,
  opens as a zip with its directory intact, has `Metadata/plate_1.gcode` and
  `Metadata/plate_1.json`, and every entry passes its checksum. A cancel discards it.
- **At most 50 MB.** A sliced file larger than 52,428,800 bytes (50 x 1,024 x 1,024, read
  "50 MB" by [the rule for sizes](README.md#sizes-a-user-reads)) is never returned:
  the slice job fails with `slice.output_too_large` (stage `saving`, `retryable` false), whose
  sentence is the slice service's own and states the limit as "50 MB" ("The sliced file of
  this plate is larger than the 50 MB a sliced file may be."), and whose
  remedy is to remove some instances and print them later. The front server refuses a larger file too, as
  `front.sliced_file_too_large`, as a second defence, its sentence also saying "50 MB". The
  largest measured is 14,129,734 bytes, 14.1 MB in megabytes of 1,000,000 bytes, as it was
  measured, and 13.5 MB by [the rule for sizes](README.md#sizes-a-user-reads).
- **The copy is deleted once stored.** The slice service keeps a done slice job's sliced file
  only until the front server says it has stored it (`DELETE /slices/<job>/file`); then it
  deletes its copy at once, and the file and the summary answer `slice.file_gone` (HTTP 410)
  while the slice job's record lasts, two hours after it ended. A sliced file nobody collects
  goes with its record.
- **No uploads are kept with a slice job.** A slice job holds its parts by a hold on the part
  store's files while it runs, and keeps none of them once its plate is sliced; the part
  store keeps each part by its own rule
  ([Keep each part once](../slice/README.md#keep-each-part-once-the-part-store)). The slice
  service slices in a scratch folder and removes that folder whether the slice succeeds or
  fails ([The HTTP interface](../slice/README-details.md#the-http-interface) in the slice
  service's details file).

## Example

See [examples/sliced-file.json](examples/sliced-file.json), the summary the slice service
gave for the first three instances of
[examples/plate-configuration-phase-2.json](examples/plate-configuration-phase-2.json): the
plate of [examples/plate-configuration-before-phase-2.json](examples/plate-configuration-before-phase-2.json),
the same plate in the form before phase 2, from which this example was made.

## To be built: printer delivery after the first prints

Fixed by [the design of Thu 2026-12-03](../docs/specs/2026-12-03-printer-after-first-prints-design.md)
and not yet built ([shapes not yet built](README.md#shapes-not-yet-built)). The pull request
of [the plan](../docs/plans/2026-12-04-printer-after-first-prints-plan.md#the-pull-requests)
that builds it, PR-13, moves this text into the body above and its examples over the
as-built ones. Until then the body above holds, and no component's test reads these
examples, which are under [examples/to-be-built/](examples/to-be-built/README.md).

**What the plate needs.** The summary gains three fields, which the slice service reads
from the profiles the plate was sliced with:

| Field | Type | Meaning | Built in |
|---|---|---|---|
| `material` | string or null | The filament profile's `filament_type[0]`, as written (`PETG`). | PR-13 |
| `nozzle_diameter_mm` | number or null | The printer profile's `nozzle_diameter[0]` as a number (`0.6`). | PR-13 |
| `nozzle_flow` | `"standard"`, `"high_flow"` or null | From the printer profile's own `nozzle_volume_type[0]`: `Standard` is `"standard"` and `High Flow` is `"high_flow"`; any other value is null. | PR-13 |

A value missing or unreadable is null, never a failure: the sliced file is still good. The
example plate, sliced for the H2S with a 0.4 mm nozzle and PLA Basic, reads `"PLA"`, `0.4`
and `"high_flow"`
([to-be-built/sliced-file.json](examples/to-be-built/sliced-file.json)). The front server
passes the summary to the page unchanged, so the page's answers that carry it carry the three
fields too
([to-be-built/wizard-front/slice-done.json](examples/to-be-built/wizard-front/slice-done.json),
[slice-summary.json](examples/to-be-built/wizard-front/slice-summary.json) and
[slice-events.txt](examples/to-be-built/wizard-front/slice-events.txt)), and keeps them with
the sliced file's details to give to the relay with each send.

**The sentence on the profiles,** under Contents, is to read: "The profiles the plate was
sliced with travel inside the archive. Printer delivery never opens the sliced file: what
the plate needs of the printer, its filament's material and its nozzle's diameter and flow,
it reads from the summary."
