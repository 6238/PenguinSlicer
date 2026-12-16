# How Orca Slicer presents printer, filament and process profiles

Research for [the wider profile catalog](../specs/2026-12-15-wider-profile-catalog-design.md):
how Orca Slicer lets its user choose which printers and filaments appear, and how its
preset menus show them. Orca's source was read on the web on Tue 2026-12-15, at the tag of
the version PenguinSlicer pins, 2.4.2, together with the three files of that version's
source kept in the repository's pinned copy. The source was read to learn what Orca does;
nothing here is Orca's code (Orca is AGPL, PenguinSlicer MIT), and each behaviour is told
in plain words.

Addresses. `GH` stands for `https://raw.githubusercontent.com/SoftFever/OrcaSlicer/v2.4.2/`.
`PINNED` stands for the pinned source the slice service's `orca-source` target fetches
(`src/libslic3r/Preset.cpp`, `src/libslic3r/PrintConfig.cpp`, `src/slic3r/GUI/Tab.cpp`).
Each finding says whether it was read in Orca's source or only in documentation.

## Short answer

- **Orca's user picks filaments, not filament profiles.** Its filament page folds every
  printer-specific copy of a filament into one row, named by the part of the profile's
  name before `@` ("Bambu PLA Basic"), and ticking the row enables every copy. That is how
  about 2,000 filament profiles become a list a person can read.
- **Printers are picked by model.** The printer page ticks a model and enables all its
  nozzle sizes; the main screen then shows one entry per model, with the nozzle chosen in
  two small menus beside it, "Diameter" and "Flow".
- **Process profiles have no list to enable.** Orca shows every process profile that fits
  the chosen printer and nozzle; a Bambu Lab printer profile has a handful of them.
- **High Flow is not a separate profile.** One printer, filament or process profile holds a
  value for each nozzle flow, and the printer's flow setting picks which applies.
- **What does not fit is hidden.** The menus never list a profile that does not fit the
  printer, unless a developer preference is turned on.

## The printer page

Seen in source: `GH resources/web/guide/21/index.html`, `GH resources/web/guide/21/21.js`,
`GH resources/web/guide/21/common.js`; the same page serves the standalone dialog
`GH resources/web/guide/24/index.html`; both are hosted by
`GH src/slic3r/GUI/WebGuideDialog.cpp`.

- The page is titled "Printer Selection". A sidebar titled "Vendors" lists the vendors;
  clicking one scrolls to its block.
- A search box ("Search...") splits what is typed on spaces; every word must appear in the
  model's name or the vendor's name, case ignored.
- Each vendor's block shows a count, "selected / total" ("2 / 14"), and a box that ticks or
  clears every model of the vendor.
- Each model is a card with a picture, its name and one box. A small mark lists its nozzle
  sizes ("0.4 · 0.2 · 0.6 · 0.8"). Ticking a model enables all its nozzle sizes; there is no
  box for each nozzle in 2.4.2.
- Ticking a model also ticks the filaments its maker lists as the model's defaults
  (`default_materials`; the H2S lists eight Bambu Lab filaments).
- With nothing ticked, the page refuses to go on: "At least one printer must be selected."

## The filament page

Seen in source: `GH resources/web/guide/22/index.html`, `GH resources/web/guide/22/22.js`,
`GH resources/web/guide/22/common.js`; the standalone dialog
`GH resources/web/guide/23/index.html` and `GH resources/web/guide/23/23.js`;
`GH src/slic3r/GUI/WebGuideDialog.cpp`.

- **Four columns:** "printer" (the models ticked on the printer page), "filament type",
  "vendor", and the filaments. Each of the first three has a search field, an "all" box and
  a box for each value, all ticked to start. Types start with PLA, ABS, PET, TPU and PC;
  vendors start with Generic.
- **The filament column** has a text filter, a choice of "Checked" or "Unchecked" that
  shows only ticked or only unticked rows, and a count "checked / total [shown]"
  ("37 / 412 [58]"; the bracketed figure appears only while a filter hides rows). Its
  "all" button ticks only the rows shown, and its caption says so; "Clear all" clears them.
- **One row a filament.** Rows are keyed by vendor, type and the name before `@`. The row
  keeps every full profile name behind it, and saving writes all of them to the list of
  enabled filaments.
- **Only filaments that fit a ticked printer are listed.** Changing a column's boxes shows
  or hides rows; it never removes one.
- With nothing ticked, the page asks whether to use the printers' default filaments.
- The standalone dialog adds a second tab, "Custom Filaments", for the user's own filament
  profiles, with "Create New".
- `GH src/slic3r/GUI/CreatePresetsDialog.cpp` holds Orca's other place that groups one
  filament across printers: its dialog for editing a filament lists "Filament presets
  under this filament", one for each printer.

## The menus of the main screen

Seen in source: `GH src/slic3r/GUI/PresetComboBoxes.cpp` (the printer, process and filament
menus share one class), `GH src/slic3r/GUI/Plater.cpp`, `PINNED src/slic3r/GUI/Tab.cpp`.

- **Printers:** one entry for each model, not one for each nozzle. The nozzle is chosen
  beside it, in "Diameter" and, on the H2D and H2S, "Flow". A diameter with no printer
  profile behind it is reported as "Configuration incompatible".
- **Filaments:** shown by the name before `@`, under a submenu for each vendor ("Bambu Lab"
  shortened to "Bambu"). A fixed list of popular Bambu Lab filaments comes first, then the
  user's own, Bambu Lab's and the generic ones, then by type, then alphabetically.
- **Sections:** the profiles kept in the project, the user's own, those of installed
  bundles, then Orca's own ("System presets").
- **What does not fit is left out.** A section "Unsupported presets", whose entries cannot
  be picked, appears only when a developer preference is on; it is off by default. The
  settings tabs have a switch to show profiles that do not fit, but its button is commented
  out in 2.4.2 (`PINNED src/slic3r/GUI/Tab.cpp`).
- **A profile that is chosen stays visible** even when it is no longer enabled, and a chosen
  profile that no longer fits is marked with a red flag.
- **The last entry of each menu leads to the page that changes it:** "Add/Remove filaments"
  under the filaments, "Select/Remove printers (system presets)" and "Create printer"
  under the printers.
- **A connected printer leads the filament menu** with the filaments its AMS slots report.

## How Orca decides what fits

Seen in source: `PINNED src/libslic3r/Preset.cpp`.

- A filament or process profile fits a printer profile when its list of printers
  (`compatible_printers`) names that printer profile exactly, or the list is empty, or, with
  no list, a condition written in the profile holds. Every Bambu Lab filament and process
  profile of 2.4.2 carries a list and no condition (counted from the profile files for the
  design).
- The nozzle size is part of the printer profile's identity (`Bambu Lab H2S 0.4 nozzle`), so
  the process menu shows only the process profiles for that size; there is no separate
  nozzle filter.
- The nozzle's flow plays no part in fit. A filament profile with values for the standard
  nozzle only is listed on a High Flow nozzle too. Which values Orca then slices with is
  not settled by this reading: PenguinSlicer's catalog build believes it takes the first,
  the standard nozzle's, and one slice would show it.
- Fit is worked out again each time the printer changes. A chosen profile that stops
  fitting is replaced by the first one that fits.

## High Flow and the standard nozzle

Seen in source: `PINNED src/libslic3r/PrintConfig.cpp`, `GH src/slic3r/GUI/Plater.cpp`
(about lines 1357 to 1368 for the reading of a printer's nozzles).

- The printer profile's `nozzle_volume_type` holds "Standard" or "High Flow" for each
  nozzle. Profiles carry a list of the nozzle flows they serve
  (`printer_extruder_variant`, `filament_extruder_variant`, `print_extruder_variant`) and,
  for some settings, one value for each.
- Which settings keep a value for each nozzle flow is a fixed list in 2.4.2. Filament
  settings do (flow ratio, flow limit, temperatures, retraction and more). Process speeds
  do not: the speeds are commented out of the process list, so a process profile's list of
  speeds is read as one value, the first, which is the standard nozzle's.
- When Orca reads the nozzles from a connected printer, the flow starts as standard and is
  taken from the printer only when the printer supports flow types. A printer that does not
  support them is therefore treated as standard. A printer that supports them but leaves a
  nozzle's flow unset is not guessed at: Orca shows a warning asking for the nozzle types to
  be set and does not take the printer's nozzles. A 0.2 mm nozzle is always treated as
  standard (a comment there calls it a stopgap). On a printer with two nozzles, Orca's own
  comment names the right nozzle as the main one.

## Where Orca keeps what is enabled

Seen in source: `GH src/libslic3r/AppConfig.cpp`, `PINNED src/libslic3r/Preset.cpp`.

- **Printers:** by vendor, model and the set of nozzle sizes enabled.
- **Filaments:** a flat list of full profile names. A profile Orca has renamed is still
  found under its former name (`renamed_from`; 12 Bambu Lab files of 2.4.2 carry one).
- **Process profiles:** no list. A process profile is shown whenever it fits the printer.

## Orca's documentation

Read on the web: https://www.orcaslicer.com/wiki (the old
https://github.com/SoftFever/OrcaSlicer/wiki points there) has no page for users on choosing
printers or filaments. Its page for profile makers,
https://orcaslicer.com/wiki/developer_reference/how_to_create_profiles.html, explains that a
profile marked as not instantiable is never shown, that the name before `@` is the
filament's alias, and the fields `inherits`, `compatible_printers`, `renamed_from` and
`default_materials`. Guides by printer makers (for example
https://wiki.elegoo.com/neptune/neptune-4-series-orcaslicer-parameter-configuration-import-tutorial)
only say to use the last entry of the printer or filament menu.

## After 2.4.2

Read on the web from the commit history of the files above since the 2.4.2 tag: the two
pages changed in styling, translation and a placeholder picture for a printer with none;
the menus gained fixes. Nothing seen changes how printers and filaments are chosen. Orca
2.5 packs the Bambu Lab profiles in one file, which is PenguinSlicer's own finding, not
this reading's.

## Ideas for a web screen

1. Fold filaments to the name before `@`: one row a filament, every printer-specific
   profile behind it.
2. List only what fits the printers in use, with a way to see the rest.
3. Filter by vendor, by material and by printer, with a text search where every word must
   match, and a filter that shows only what is enabled.
4. Show a count "enabled of total, shown".
5. Pick printers by model, then the nozzle size and flow beside it.
6. Treat High Flow as a property of the printer's nozzle, not as another profile.
7. Give process profiles no list to enable: show those that fit the printer and nozzle.
8. Keep a chosen entry visible and marked when it stops being available, rather than
   dropping it.
9. End each menu with the way to change what it lists.
10. Start a new printer's filaments from its maker's defaults.
