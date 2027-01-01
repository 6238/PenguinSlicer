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
user key. Everything in this file is true of the code as built.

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

The profiles the plate was sliced with travel inside the archive. Printer delivery never
opens the sliced file: what the plate needs of the printer, its filament's material and its
nozzle's diameter and flow, it reads from the summary.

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
| `material` | string or null | What the plate needs: the filament profile's `filament_type[0]`, as written (`PETG`). For a printer that takes G-code, whose file holds the printer's own word for the plastic (`FLEX`), the catalog filament's `material` (`TPU`). |
| `nozzle_diameter_mm` | number or null | What the plate needs: the printer profile's `nozzle_diameter[0]` as a number (`0.6`), read from a number or a text that is wholly a positive number. |
| `nozzle_flow` | `"standard"`, `"high_flow"` or null | What the plate needs: from the printer profile's own `nozzle_volume_type[0]`, `Standard` is `"standard"` and `High Flow` is `"high_flow"`; any other value is null. |
| `printer_model` | string or null | Orca's `printer_model` of the printer profile sliced for, the printer type ("Bambu Lab H2S"), or null when the profile names none ([The printer type sliced for](#the-printer-type-sliced-for)). |
| `build_plate` | string | The build plate the plate was sliced for, a word of [the plate configuration](plate-configuration.md#the-build-plate) (`textured_plate`). Left out for a printer whose profiles make no difference between build plates (a Prusa), and in a summary stored before this field: the slice was then for Textured PEI. |
| `filament_id` | string or null | The filament profile the plate was sliced for: its `filament_id` (`GFG99`), the id a Bambu printer reports for a spool set to that profile (its `tray_info_idx`). |
| `filament_profile` | string or null | That filament profile's `name` without the printer it is for, from ` @` on (`Generic PETG @BBL H2S` is `Generic PETG`). |

A number Orca did not report is `null` rather than a failure: the sliced file is still
good. The fields of what the plate needs are read from the profiles the plate was
sliced with; a value missing or unreadable is `null`, never a failure, for the same reason.
A summary of a sliced file stored before `filament_id` and `filament_profile` were written
lacks the two fields; a reader takes a field missing as `null`.

## Filament profile names

[examples/filament-profile-names.json](examples/filament-profile-names.json) holds each
`filament_id` of the slice service's profile catalog with its profile's name, shortened as
`filament_profile` is (`"GFG60": "PolyLite PETG"`): the data of the catalog's filament
profiles, the ones it takes from Orca and the ones the slice service writes itself
(`"PMPE20": "Polymaker G-Flex PETG"`). Printer delivery's relay names a spool's profile by it; an id the table does not
hold is named by its material alone. The slice service writes it from its catalog
(`slice/scripts/write_filament_profile_names.py`) and its fast suite fails while the two
disagree; the relay holds a copy that its fast suite holds to this one.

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
the same plate in the form before phase 2, from which this example was made. Sliced for the
H2S with a 0.4 mm nozzle and PLA Basic, it needs `"PLA"`, `0.4` and `"high_flow"`, and its
filament profile is `"GFA00"`, `"Bambu PLA Basic"`.

**What the plate needs, at the relay.** The front server passes the summary to the page
unchanged, so the page's answers that carry it carry the five fields and `printer_model` too
([wizard-front/slice-done.json](examples/wizard-front/slice-done.json),
[slice-summary.json](examples/wizard-front/slice-summary.json) and
[slice-events.txt](examples/wizard-front/slice-events.txt)). It keeps the summary with the
sliced file's details and gives the three fields to the relay with each send, and with each
ask of the printer's status that names the slice job
([the relay and its caller](relay-caller.md)).

## The printer type sliced for

`printer_model` names the printer type the plate was sliced for, as the printer profile
gives it ([the wider profile catalog](../docs/specs/2026-12-15-wider-profile-catalog-design-details.md#the-sliced-file)),
for the relay's check of a send to another model, which does not read it yet. `nozzle_flow` is the flow the plate
configuration's `nozzle_flow` chose, since the slice service writes `nozzle_volume_type`
with that flow for every extruder when it assembles the printer profile. Its example is
[examples/sliced-file.json](examples/sliced-file.json), `"Bambu Lab H2S"`.

## A plate for a Prusa

The sliced file of a plate for a Prusa is Orca's archive as for every printer. The summary
gains one field:

| Field | Type | Meaning |
|---|---|---|
| `printer_file` | string | What the printer itself takes: `"gcode"`, the plain text of `Metadata/plate_1.gcode`. Left out: the sliced file as it is |

The printer connector and the front server's download take that text out of the archive; nothing stores it.
The slice service reads the word from the printer type's entry in its catalog. Example:
[sliced-file-prusa.json](examples/sliced-file-prusa.json).

**The comments of the G-code** come in two forms, and a reader takes both. Orca writes the first for a Bambu Lab
printer and the second for every other:

| What it marks | Bambu Lab | Every other |
|---|---|---|
| A new layer | `; CHANGE_LAYER` | `;LAYER_CHANGE` |
| The layer's height above the plate | `; Z_HEIGHT: 0.2` | `;Z:0.2` |
| The layer's thickness | `; LAYER_HEIGHT: 0.2` | `;HEIGHT:0.2` |
| What a line is part of | `; FEATURE: Outer wall` | `;TYPE:Outer wall` |
| The width of a line | `; LINE_WIDTH: 0.45` | `;WIDTH:0.45` |
