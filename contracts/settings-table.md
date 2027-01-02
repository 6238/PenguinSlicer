# Table of settings

*Built in phase 2: the slice service supplies it, the front server passes it on and the
wizard's advanced settings offer its settings. The four text settings are not offered, and
the table holds 334 settings.*

The **table of settings** describes every setting a plate configuration may change: each
setting of Orca's that is a parameter with a value, with what Orca allows for it, Orca's own
words for it and the value each process profile gives it. With it come the profile
catalog's names: the printer, filament and process profiles the slice service can slice
with, and each printer's plate. The [slice service](../slice/README.md#accept-settings)
holds the table, checks every plate configuration's settings against it and supplies it;
the [front server](../front/README.md#the-list-of-settings-and-the-profile-catalogs-names)
asks the slice service for it and passes it to the [wizard](../wizard/README.md#advanced-settings)
unchanged, keeping no copy from one start to the next, so that the table always matches the
slice service that is running.

The wizard draws advanced settings from it: the sections, the setting groups, the labels and
explanations, and a control for each setting made from its kind. The changes box, the change
details and the plate summary take the profile's value of a setting from it, and the Layout
step takes the plate's size and height from the printer it names.

## How it is made

- **From Orca's source, never by hand.** Each time an Orca version is integrated, the
  table is generated from that version's source: each setting's name, kind and permitted
  values, and Orca's own label, page, group and explanation for it, in Orca's order. The
  process profiles' values, and the profile catalog's names, come from the profile catalog
  of the same version. Taking a new Orca version therefore needs that version's source as
  well as its release ([Taking a new Orca version](../slice/README.md#taking-a-new-orca-version)).
- **Programmatic settings never appear in it.** A setting that runs a program, one that
  names a file on the server, and custom G-code are classified as programmatic and left
  out. So are the settings of the filament and printer profiles, which a plate configuration
  may not replace, and the process settings Orca does not offer: those it shows on no page
  of its process settings (the profile's own bookkeeping among them), the one that holds
  a list of values, which no entry's kind can describe, and the four that hold text in a form
  of Orca's own, which no entry can check: `notes` (free text kept with the profile),
  `extra_solid_infills` (a list of layers), `sparse_infill_rotate_template` and
  `solid_infill_rotate_template` (templates of angles). Each process setting of the pinned
  Orca is classified, as a parameter, as programmatic or as not offered, by the person or
  agent doing the work; the programmatic and the not offered are listed in the slice
  service's folder by name, each with its reason. A setting classified nowhere fails the
  check against a new Orca version, so no setting is ever offered without someone having
  looked at it.
- **What the table holds is what the slice service accepts.** A setting is in the table
  exactly when a plate configuration may set it, and a value is accepted exactly when it
  fits the setting's entry ([Settings in phase 2](plate-configuration.md#settings-in-phase-2)).
  A plate configuration that sets a setting not offered, the four text settings among them,
  is refused as one that sets a programmatic setting is (`slice.bad_overrides`).

## Fields

| Field | Type | Required | Meaning |
|---|---|---|---|
| `format` | integer | yes | The number of the table's format. These fields are format `1`'s; [Format 2](#format-2) gives the other. |
| `orca_version` | string | yes | The version of Orca the table was made from, for example `2.4.2`. |
| `settings` | array | yes | One entry for each accepted setting (see Setting), in Orca's order: by page, then by setting group, then as Orca lists them within a group. |
| `process_values` | object | yes | For each process profile of the profile catalog, under its name, an object that gives every setting of `settings` its value in that profile (see Process values). |
| `catalog` | object | yes | The profile catalog's names (see The profile catalog's names). |

### Setting

| Field | Type | Required | Meaning |
|---|---|---|---|
| `name` | string | yes | Orca's own name for the setting, the key a plate configuration's `overrides` uses (`sparse_infill_density`). |
| `kind` | string | yes | `"choice"`, `"number"` or `"text"`. |
| `label` | string | yes | Orca's label for the setting, as Orca shows it ("Sparse infill density"). |
| `section` | string | yes | The page of Orca's process settings it is on ("Strength"), which is the section of advanced settings. |
| `group` | string | yes | The setting group it is in on that page ("Sparse infill"). |
| `explanation` | string | yes | Orca's explanation of the setting, its tooltip in Orca, as Orca wrote it. Empty when Orca has none. |
| `unit` | string | no | Orca's word for the unit shown after the value ("mm", "mm/s", "%"). Left out when Orca shows none. |
| `per_variant` | boolean | yes | Whether Orca keeps one value of the setting for each extruder variant (the standard and the High Flow nozzle). A plate configuration gives such a setting one value, which the slice service writes for every variant. At the pinned Orca 2.4.2 it is `false` for every setting: the only process settings Orca keeps for each variant are the profile's own list of variants and its map of them, which are not offered. |
| `for_one_part` | boolean | on `settings` only | Whether one part of a plate may have a value of its own for it, in the part's `overrides` ([The settings of one part](plate-configuration.md#the-settings-of-one-part)): `true` when Orca holds the setting for an object or for a region of one, `false` when it holds it for the whole plate. Taken from Orca's source; `true` for 266 of the 334 settings at the pinned Orca 2.4.2. In format 2 only. A reader takes an entry without it as `false`. |
| `choices` | array | with `kind` `"choice"` | The permitted values, in Orca's order, each an object with `value` (the string Orca writes, `"tree(auto)"`) and `label` (Orca's words for it, "Tree (auto)"). An on-and-off setting has the two choices `"0"` and `"1"`, labelled "Off" and "On", since Orca draws it as a box to tick and gives no words. |
| `number_form` | string | with `kind` `"number"` | How the number is written: `"integer"` (`"3"`), `"decimal"` (`"0.24"`), `"percent"` (always with its sign, `"40%"`), or `"decimal_or_percent"` (either; a percentage is of a figure Orca names in the explanation, often the nozzle's width). |
| `min` | number | no | With `kind` `"number"`: the least value Orca allows, when it sets one. For a percentage, in percent. |
| `max` | number | no | With `kind` `"number"`: the greatest value Orca allows, when it sets one. |
| `max_length` | integer | with `kind` `"text"` | The most characters the value may hold: the length of the longest text value of that setting in the profile catalog, and never less than 1. |

The kind `"text"` stays in the format, for a setting a later Orca version may add, though at
the pinned Orca 2.4.2 no setting of the table is of that kind once the four text settings are
not offered.

A field not listed for an entry's kind is left out of that entry.

### Process values

`process_values` maps each process profile's name to an object that maps each setting's
`name` to its value in that profile, as a string written as Orca writes it, of the form its
entry describes. It is the value Orca slices with when nothing replaces it: the profile's own
value, or Orca's default when the profile holds none; for a setting with `per_variant`, the
value for the extruder variant the profile's printer uses (the High Flow variant for the
0.6 mm nozzle of the default set). A profile may hold a list of values for a setting Orca
keeps once (Bambu Lab's profiles list a speed for each variant); Orca then slices with the
first value of the list, the standard nozzle's, whatever the printer's nozzle, and that
first value is the one given. Every process profile of `catalog.processes` has an entry, and
every entry holds every setting of `settings`.

What the wizard shows as **the profile's value** of a setting (in advanced settings' "Profile
0.24 mm · Reset" and in the change details) is the configuration profile's own override of
that setting when it has one, and otherwise this value of its process profile
([the configuration](configuration.md#profile)).

### The profile catalog's names

`catalog` holds three lists, each in the profile catalog's order:

| Field | Type | Meaning |
|---|---|---|
| `printers` | array | One object for each printer profile (see Printer). |
| `filaments` | array | One object for each filament profile: `name`, its Orca name, and `printers`, the names of the printer profiles it fits. |
| `processes` | array | One object for each process profile: `name` and `printers`, as for a filament. |

#### Printer

| Field | Type | Required | Meaning |
|---|---|---|---|
| `name` | string | yes | The printer profile's Orca name (`Bambu Lab H2S 0.6 nozzle`). |
| `printable_area` | array | yes | The plate's printable area, as the profile gives it: its corners in order, each an array of two numbers, x and y in millimetres (`[[0, 0], [340, 0], [340, 320], [0, 320]]`). |
| `printable_height` | number | yes | The tallest a print may be, in millimetres (`340`). |

The Layout step draws the plate of the printer the configuration names, from these two
figures, and the placement checks of the wizard and of the slice service use the same two.

## Rules

- **One table for one slice service.** The table changes only when the Orca version moves,
  and then the slice service, its checks and its table change together. The front server
  passes on what the slice service that is running supplies.
- **Names are Orca's.** A setting's `name`, a choice's `value` and every profile name are
  Orca's own, compared exactly. A setting's `label`, `section`, `group`, `explanation` and a
  choice's `label` are Orca's words, in English, shown as they are; PenguinSlicer writes none
  of them, except the "Off" and "On" of an on-and-off setting.
- **334 settings.** The pinned Orca 2.4.2 has 355 process settings, of which 334 are
  parameters, 3 programmatic and 18 not offered; the table with every process profile's
  values is about 366 kB, about 34 kB compressed, and it is served compressed.
- **A format number.** A change that a wizard of the previous version could not read takes
  a new `format`; a field added with a meaning when it is left out does not.

## Example

See [examples/settings-table.json](examples/settings-table.json). It is shortened and written
by hand to show the shape: nine settings, one of each number form and several choices, with
only some of Orca's infill patterns; the 0.6 mm nozzle's printer and three of its process
profiles, with their values from the profile catalog; and three filaments. The real table
is generated and holds every accepted setting, every choice and every profile of the
catalog, and its words are Orca's own, where the example's labels, explanations and ranges
are only of the kind Orca gives. The example marks `outer_wall_speed` `per_variant` with a
High Flow value of 500 to show how such a setting is written; at the pinned Orca 2.4.2 no
setting is `per_variant` (see `per_variant` above), and the real table gives that profile
120, the value Orca slices with.

## Format 2

Format 2, as [the wider profile catalog](../docs/specs/2026-12-15-wider-profile-catalog-design-details.md#the-table-of-settings-format-2)
and [profiles an Onshape group makes for itself](../docs/specs/2026-12-15-group-profiles-design-details.md#the-table-of-settings-contractssettings-tablemd-the-wider-catalogs-format-2)
fixed it, is asked for by name: `GET /settings-table?format=2` on the slice service and
`GET /api/settings-table?format=2` on the front server, passed on as format 1 is (signed in,
for no Onshape group, compressed when accepted). Without `format`, both answer format 1 as
above, from a copy of the stored table of before kept beside the new one
(`slice/src/penguin_slice/settings/table-format-1.json`), for pages of before, until it is
retired by the rule for shapes kept for pages of before (7 days of logs without a request).
Format 2 holds no values of any profile: a profile's values come from the catalog entries
([the slice service's HTTP interface](slice-http-interface.md#the-wider-catalog-and-profiles)).
Its example is [settings-table-2.json](examples/settings-table-2.json),
hand-written: four settings, five filament settings and five printer types and nozzles.

| Name | Shape |
|---|---|
| The table, format 2 | `format` `2`; `orca_version` and `settings` as in format 1; `filament_settings`; `catalog` with `printers` only. No `process_values`, and no filament or process list |
| `filament_settings` | An array of Setting entries, the same fields as `settings`, for the filament settings a profile or a plate may change; `section` is one of Orca's filament pages ("Filament", "Cooling", "Setting Overrides", "Advanced", "Multimaterial"). A filament setting's entry takes one value, which the slice service writes as a list of one, or of the filament profile's variant count when `per_variant` |
| `default` | Optional on a Setting entry of `settings` or `filament_settings`, string: Orca's own default, as Orca writes it in a profile, which a preset of Orca or Bambu Studio that names no parent means by leaving the setting out. Left out for the three settings whose default the slice service does not know (`layer_height`, `reduce_crossing_wall`, `raft_layers`), and by a slice service of before Fri 2027-01-01 for every setting: a page that needs the defaults and finds none asks for the table again |
| `nil_allowed` | Optional on a Setting entry, boolean, left out meaning `false`: the value `"nil"` is accepted and means someone else's value is used |
| `nil_label` | With `nil_allowed`: `"printer"` or `"process"`, whose value `"nil"` leaves in place |
| `min_exclusive` | Optional on a Setting entry of `settings` or `filament_settings`, boolean, left out meaning `false`: `min` itself is refused |
| `follows_nozzle` | Optional on a Setting entry of `settings`, boolean, left out meaning `false`: the setting stays offered on a plate but is never written into a profile's `overrides` (layer height and the line widths at least; the exact list is the slice service's `classification.json`) |
| `catalog.printers` | One object for every printer type and nozzle of the catalog, sorted by `name` then `nozzle_flow` (`"standard"` first): `name` (Orca's printer profile), `nozzle_flow` (`"standard"` or `"high_flow"`), `model` (Orca's `printer_model`, "Bambu Lab H2S"), `nozzle_diameter_mm` (number), `usable_area` (the corners, as format 1's `printable_area`: the main extruder's printable area where Orca gives one, else the printable area), `usable_height` (millimetres), `keep_clear` (the corners, in the form of `usable_area`, of the area of the plate Orca keeps clear: the front left corner, 18 by 28 mm, of the P1P, P1S, X1, X1 Carbon and X1E. Left out for a printer with none, and by a slice service of before Sat 2027-01-02, which a reader takes as none; the rule is the placement check's, [the plate configuration](plate-configuration.md#checks), step 5), `default_process` (Orca's `default_print_profile`), `offered` (boolean: false when the offered list names the pair), `build_plates` (the words of the build plates the printer takes, [the plate configuration](plate-configuration.md#the-build-plate); left out for a printer whose profiles make no difference between them) |

The real table is about 215 kB compact and 37 kB compressed, of which the defaults are 7 kB and 1 kB.
