# Import from Bambu Studio or Orca Slicer: design

Fri 2027-01-01. A user who tuned a filament or a way of printing in Bambu Studio or Orca Slicer brings
it into a configuration, without typing it again and without losing anything unawares.

Both programs call a saved set of settings a **preset**. A **filament preset** holds a filament's
settings, a **process preset** the print settings, a **printer preset** a printer's. Its **parent** is
the preset it is based on, and a preset with a parent usually holds only what differs from it.

## What the user does

The configuration area has the section **Import from Bambu Studio or Orca Slicer**, after Add a
filament. The user presses **Choose files** and picks one or more files. The screen then lists:

- **Filaments**, a row for each filament preset, and **Profiles**, a row for each process preset. A row
  has a box to tick and a name that can be changed. It says what the preset is based on, how many changed
  settings are taken, and which are not taken with the reason. A profile's row also gives its Layers and
  has a menu for the filament it goes under.
- **Cannot be added**, every preset and file that cannot be taken, each with the reason.

**Add** saves everything ticked at once and opens the filament it added to. The History shows one
entry, and Put back undoes it.

The screen starts with every preset ticked that fits the limits of 20 filaments and 20 profiles. Of
several filament presets with one name, as the programs keep one for each printer, only the first is
ticked, one for a printer of the configuration before the others. A name already used gets the next free
number. A profile goes under the filament the same file brought, else the first filament of the import,
else the first of the configuration.

## Reading the files

The page reads the files. Nothing of them is sent but the names of the presets that others are based
on, and then the values the user adds.

A file is a JSON preset, or a zip archive of them under one of five endings (`.zip`, `.bbscfg`,
`.bbsflmt`, `.orca_printer`, `.orca_filament`). What a file holds decides which of the two it is, since
some archives' endings are found on plain JSON. The archive's directory gives its entries; those ending
in `.json` are unpacked by the browser, and a path in the archive is only ever text to compare. The
archive's own list of contents, which holds the exporter's user id, is not read.

| Limit | Figure |
|---|---|
| Entries in one archive | 1,000 |
| Bytes unpacked, over all the files chosen | 32 MB |
| One preset | 1 MB |

A file that is damaged, locked, too large, empty of presets or of another kind is listed with that
reason, and the other files are still read. A fault of the page itself, or a browser that lacks what the
reading needs, ends the reading with "PenguinSlicer could not read these files." and reaches the log as
any error of the page does.

## Reading a preset

The mark of its kind (`print_settings_id`, `filament_settings_id`, `printer_settings_id`) says what a
preset is. Its settings are kept under their names in a structure where a name such as `__proto__` is a
name like any other. Names and values are shown as text only.

## Names and values of other versions

Orca Slicer renames the settings and values of older versions, and of Bambu Studio, when it loads a
preset. The page does the same for the names in PenguinSlicer's table of settings, from a list of facts
read in Orca's source. A name neither list holds is told as not taken.

Values kept for each extruder variant are read by the variant's name: the standard one is the value for a
standard nozzle, and the High Flow one for a High Flow nozzle. In a list, `nil` is the parent's value. A filament preset
that names no variants changes the first one only, the standard nozzle's, as both programs do. In a
process preset that names none, the values go by their place: the first is the standard nozzle's and the
second the High Flow nozzle's.

A preset that names no parent is complete: a setting it leaves out has Orca's own default. The table of
settings carries those defaults to the page. A page that opened before a deploy brought them reads the table
once more when it meets such a preset, and with a slice service of before says to try again in a few
minutes.

## Finding what a preset is based on

- **A preset with a parent** is found in PenguinSlicer's catalog by the parent's name. A filament
  preset becomes a filament on that catalog filament. A parent the catalog lacks is a refusal that names
  it, and so is a parent that is another of the user's own presets.
- **A filament parent in Bambu Studio's own naming**, such as "Generic PLA @BBL X1C", which the catalog
  holds as "Generic PLA", is taken when the name before the "@" is a catalog filament's and exactly one of its
  profiles fits the printer named. With none or more than one it is refused, as is a printer PenguinSlicer
  does not have ("@BBL H2C"). The row names the preset it is based on and the filament of PenguinSlicer
  used, and says that the settings not changed can differ.
- **A process preset without a parent** is taken when the printers it names include one of the catalog.
  Its settings are compared with that printer's print settings, and a setting it leaves out has Orca's default.
- **A filament preset without a parent** is taken when its vendor and type name one catalog filament,
  and is otherwise refused. The user is not asked to choose one.

How far the two programs' filaments differ was compared on 38 filament presets of Bambu Studio 01.07.00.18
against the catalog's of Orca 2.4.2. Generic PLA and its kinds differ only in the softening temperature, 55
against 45 °C. Others differ in values that matter to a print:

| Filament | Bambu Studio | PenguinSlicer's catalog |
|---|---|---|
| Generic ABS, most volume a second | 16 mm³/s | 15 mm³/s |
| Generic ASA, bed | 90 °C | 100 °C |
| Generic PETG, shortest layer time | 8 s | 12 s |
| Generic PETG-CF, highest fan speed | 30 % | 40 % |
| Generic PA, nozzle | 280 °C | 260 °C |

A parent that serves several printers is read for the printer the preset names, else one of the
configuration's, else one with a 0.4 mm nozzle.

## The values of a profile

PenguinSlicer stores a profile's changes against the Orca print settings its Layers pick. So:

1. The Layers are the one of Thin, Medium and Thick whose print settings, for the parent's own printer
   type and nozzle, have the layer height nearest to the preset's.
2. The preset's whole values are its parent's with its own changes over them.
3. The profile's changes are the whole values that differ from the print settings of those Layers.
   A preset based on "0.20mm Strength" so carries what Strength itself changes too.

A filament's changes are kept for each nozzle flow. They belong to profiles here, so every profile added
with the filament carries them. A filament with no process preset gets the profile Add a filament gives,
Standard with Medium layers, with its changes. A profile under a filament the configuration already has takes the
filament settings that all of that filament's profiles share, so that it stays that filament.

## What is not taken

Each changed setting that is not taken is named by its label with one reason. A row names at most 30 for
one reason, then says how many more there are:

| Reason | Settings |
|---|---|
| Custom G-code | Start and end G-code, and that at a change of filament or of line type |
| No scripts are run | Post-processing scripts |
| PenguinSlicer sets it | Line widths, from the nozzle and the Layers |
| One value for every nozzle | A process setting's separate value for a High Flow nozzle; the standard nozzle's is used |
| The value is not accepted | A value outside what the table of settings takes |
| No such setting | A name PenguinSlicer does not have |
| The filament's type | A type other than the catalog filament's |

When the preset's layer height is not exactly that of the Layers, the row gives both. Settings that
only keep records (vendor, colour, notes, ids, temperature ranges for display) are not told, and
neither is a value equal to the parent's or to the program's default.

## Adding

Add is one ordinary save of the configuration, with every rule of a save and the check of the profiles'
changes. Ids are made once for a press, so Save again after another user's change adds the same things
once. A save refused for a value names the preset and the setting, adds nothing, and leaves the
screen as it was.

## The log

For each choice of files the page writes one line: how many files of each kind and how many could not be
read, the program and version, how many presets were found, offered and refused and why, and the names
of settings not taken. Only names PenguinSlicer knows are written, with a count of the others, since an
unknown name could be any text. The line holds no name of a file or preset, no value, note, path or account
([the line's contract](../../contracts/wizard-front-server.md#the-pages-line-when-presets-are-read)).

## Guarantees

| Guarantee | Held by |
|---|---|
| A damaged, cut, locked or oversized file gives a reason and never stops the others | `wizard/tests/slicer-import-files.test.js`, with an archive changed at every byte |
| The limits hold on the bytes really unpacked, not on what the archive claims | the same |
| A profile carries its parent's own differences, and its Layers are the nearest | `wizard/tests/slicer-import-values.test.js` |
| Every changed setting is taken or named, and a record is never told as a loss | the same, and `slicer-import-outside.test.js`, which holds the names to the slice service's own classification |
| A complete preset's left-out settings have Orca's defaults, read from the table as it is served | the same, and `slice/tests/test_settings_table_formats.py` |
| A parent in Bambu Studio's naming is taken on one catalog filament or refused, and the row says which | the same, and `slicer-import.test.js` |
| A name such as `__proto__` does nothing | `slicer-import-values.test.js` |
| Nothing of a file is sent but the names of parents | the same; and `wizard/tests_browser/test_config_slicer_import.py` for the whole page |
| One save, the same ids when saved again, and the limits of 20 | `wizard/tests/slicer-import.test.js` |
| A refused save names the preset and the setting | the same |
| The saved changes pass the slice service's real check | `slice/tests/test_slicer_import_examples.py`, over the same request `slicer-import-values.test.js` expects of the page |
| The page reads what the slice service really answers | the same |
| The log line takes no free text | `front/tests/test_reports_slicer_presets.py`, and `slicer-import.test.js` for the names the page sends |
| A real zip picked in a browser ends as a filament and profiles saved | `wizard/tests_browser/test_config_slicer_import.py` |

## What changed elsewhere

- `POST /api/catalog/entries` passes `process_names` on to the slice service, which already took it; the
  front server dropped it before. During a deploy's overlap a front server of before still drops it, and
  the screen then says to try again in a few minutes.
- The table of settings in format 2 is served with each setting's `default`
  ([the contract](../../contracts/settings-table.md#format-2)). A page of before ignores the field.
- The log has a new line, `slicer_presets_read`.
- No new route, and no change to the configuration's form.

## Open

- **Settings outside the table that a parent itself changes are neither taken nor told.** A process preset
  on "0.08mm Extra Fine @BBL X1C" so loses that parent's 7 and 9 colour penetration layers for the 4 and 6 of
  Thin. The catalog's answers carry only the table's settings, so telling them needs a wider answer of the
  slice service.
- **A complete filament preset keeps the catalog filament's value for two kinds of setting it leaves out:**
  one that can leave the printer's or the process's value in place, whose default in Orca was not
  established, and one outside the table.

## Not proven

No imported profile has been printed or sliced with the real Orca. The file chooser inside real
Onshape's panel is believed to open, as for Put back from a file.
