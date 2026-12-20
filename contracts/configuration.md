# Configuration

A group's **configuration** is the settings shared by everyone in one group, the users who
share one configuration and one printer (one Onshape company or classroom, or a user alone
who belongs to none). It is one JSON document for each group. The
[front server](../front/README.md#the-configuration) keeps it in the state bucket and gives
it to the [wizard](../wizard/README.md#the-current-group), always for the current group;
the wizard reads from it the filaments and profiles of the Settings step, the units in
which uploaded files are read, and the printer whose plate the Layout step draws.

The document holds no secret: no token, key or pairing code. Which connector is the group's
is the paired-printer record's business, written only by pairing
([How a group and a connector are paired](../delivery/README.md#how-a-group-and-a-connector-are-paired)); the configuration names
only the Orca profile to slice for. The settings a user can change in advanced settings, and
the names of the profiles the slice service knows, come from the slice service in the
[table of settings](settings-table.md), not from the configuration.

This file describes the code as built. The sections up to the annotated example describe
format 1, which the front server still reads for pages of before and to start an Onshape
group's differences, and never writes; its last section,
[Format 2, an Onshape group's differences](#format-2-an-onshape-groups-differences), describes
the format a configuration is saved in.

## Fields

| Field | Type | Required | Meaning |
|---|---|---|---|
| `format` | integer | yes | The number of the document's format: `1` for these fields; format `2` is in [Format 2, an Onshape group's differences](#format-2-an-onshape-groups-differences). |
| `printer` | string | yes | The Orca printer profile the group slices for, by Orca's own name, from the profile catalog (for example `Bambu Lab H2S 0.6 nozzle`). The plate's size and height, for the Layout step and for the placement check, come from this profile's printable area and printable height, which the [table of settings](settings-table.md#printer) gives. |
| `upload_units` | string | yes | How a part uploaded from a file is read, since an STL file carries no units: `"in"` for inches, `"mm"` for millimetres. The wizard's switch beside the upload area starts at this value. |
| `filaments` | array | yes | The group's filaments, 1 to 20 (see Filament), in the order the Filament menu offers them. The first is the one a new plate starts with. |
| `note` | string | no | Free text for whoever writes the document by hand, at most 2,000 characters. Nothing reads it. |

### Filament

| Field | Type | Required | Meaning |
|---|---|---|---|
| `name` | string | yes | The group's name for the filament, as the Filament menu and the plate summary show it ("PETG", "Red PLA"). 1 to 40 characters, unique among the document's filaments. |
| `colour` | string | yes | The colour shown beside the filament's name where the user chooses a filament, so that two filaments of one material can be told apart: `#` and six hexadecimal digits (`#1f6fd1`). It is never used in the layer preview, which draws every plate in four fixed colours, one for each group of line types ([The result](../wizard/README.md#the-result)). |
| `profiles` | array | yes | The profiles the wizard offers for this filament, 1 to 20 (see Profile), in the order the Profile menu offers them. Each filament has its own list. The first is the one picked when the user picks this filament. |
| `note` | string | no | As for the document. |

### Profile

A **profile** is what a user picks on the Settings step: a name of the group's own, with
the three Orca profiles it stands for and any settings that replace the process profile's
values.

| Field | Type | Required | Meaning |
|---|---|---|---|
| `name` | string | yes | The group's name for the profile, as the Profile menu shows it ("Structural", "Draft"). 1 to 40 characters, unique among the filament's profiles. |
| `purpose` | string | yes | What the profile is for, in a few words, shown as the option's tooltip ("strong brackets and plates"). 1 to 120 characters. |
| `printer` | string | yes | The Orca printer profile's name. It must be the document's `printer`. |
| `filament` | string | yes | The Orca filament profile's name, from the profile catalog, fitting `printer`. |
| `process` | string | yes | The Orca process profile's name, from the profile catalog, fitting `printer`. |
| `overrides` | object | no | Settings that replace values of the process profile, each under Orca's own name for the setting, with its value written as Orca writes it, as a string (`{"wall_loops": "4", "sparse_infill_density": "40%"}`). The same rules hold as for a user's changes in [the plate configuration](plate-configuration.md#settings-in-phase-2): only settings the [table of settings](settings-table.md) holds, each value within what the table allows. Left out: none. |
| `note` | string | no | As for the document. |

The three Orca names and the overrides are exactly what goes into a plate configuration's
`printer`, `filament`, `process` and `overrides` when the user slices with this profile and
has changed nothing ([From a profile to a plate configuration](plate-configuration.md#from-a-profile-to-a-plate-configuration)).
In advanced settings the profile's value of a setting is its override when it has one, and
otherwise the process profile's own value from the table of settings; a user's change is a
departure from that value.

Names in the document are compared exactly, case and spaces included. Because filament
names are unique, and profile names unique within a filament, the wizard keeps the user's
choice in the browser's storage by those names; after the reload glyph, a choice whose
name is gone from the document falls back to the first filament or the first profile.

## When a document is invalid

The front server checks a group's document each time it reads it. A document is invalid
when any of these holds:

1. it is larger than 256 kB, 262,144 bytes (*proposed*; the default is under 3 kB), written
   in a sentence by [the rule for sizes](README.md#sizes-a-user-reads), is not JSON, or is
   not a JSON object;
2. `format` is missing, or is a number this front server does not know;
3. a field is missing that the tables above require, or a field appears that they do not
   list (a misspelled field is never silently ignored), in the document, a filament or a
   profile;
4. a value has the wrong type, or breaks its row's rule: a name empty or too long, two
   filaments of one name, two profiles of one filament with one name, a `colour` not of
   the form `#` and six hexadecimal digits, `upload_units` other than `"in"` or `"mm"`,
   no filament, a filament with no profile, more than 20 of either;
5. a profile's `printer` is not the document's `printer`;
6. an override's value is not a string, or an override's name is not a string of 1 to 100
   characters.

On an invalid document the front server serves the built-in default in its place, leaves
the saved document untouched, and writes an error to the log naming the group and the
first rule broken, with the path of the field (`filaments[1].profiles[0].purpose`). The
wizard is never given an invalid document and has no screen for one; its header names
the default, which is how the person who wrote the document sees that it was not taken
([Reading it](../front/README.md#reading-it)).

What the front server does not check: that each Orca name is in the profile catalog, and
that each override is in the table of settings with a value it allows. Those are the slice
service's checks, made when a plate configuration arrives; a document that breaks them is
served, and a slice made with the profile concerned is refused with the slice service's
sentence asking the user to choose from the lists. Who checks a configuration against the
profile catalog's names is open
([Who notices a configuration that names a profile the catalog has lost](../slice/README.md#who-notices-a-configuration-that-names-a-profile-the-catalog-has-lost));
until the first upgrade of Orca the catalog does not change.

## How it is kept

- **In the state bucket, under the group's id.** The document does not name its group, so
  a document can be placed for any group as it is.
- **Read whole and written whole.** A write is conditional: it succeeds only if the
  document has not changed since the version the edit started from, and the second of two
  edits at once is told that someone else changed the configuration and to reload; nothing
  is merged. Every edit writes a log line with the user's name and what changed.
- **A format number.** Like every record kept in the state bucket, the document carries
  the number of its format ([the contracts](README.md)). A front server reads every format
  up to its own. A change to the format that a front server of the previous version could
  not read takes a new number.
- **No page saves yet.** Until the configuration area ships, no page writes a
  configuration: every Onshape group gets the built-in default merged with its
  differences, which exist only where a document of this format, written by hand and placed
  in the state bucket through Cloudflare's console as the annotated example below shows,
  was converted at its first read
  ([The move to the new form](../front/README.md#the-move-to-the-new-form)).

## The built-in default

A group with no document, or with an invalid one, gets the built-in default:
[examples/configuration-default.json](examples/configuration-default.json). It is the
front server's own copy, and the front server's tests check that the copy it serves is
this file. It names the Bambu Lab H2S with the 0.6 mm High Flow nozzle, reads uploaded
files in millimetres, the units most STL files are written in, and offers three filaments:
PETG, PLA and G-Flex PETG, in that order. PETG has four profiles, one for each kind of
robot part, chosen from
[the research for the owner's request of Sat 2026-12-05](../docs/research/2026-12-05-print-profiles-for-robot-parts.md);
PLA has one, and G-Flex PETG one, with PETG Structural's process profile and overrides.
PETG's and PLA's profiles use the Orca filament profiles `Generic PETG @BBL H2S` and
`Generic PLA @BBL H2S`; G-Flex PETG's uses `Polymaker G-Flex PETG @BBL H2S`, a filament
profile the slice service writes itself over `Generic PETG @BBL H2S` from Polymaker's
figures ([the design](../docs/specs/2026-12-13-g-flex-petg-filament-design.md)). A
configuration names it like any other filament profile of the catalog.

| Filament | Profile | Purpose | Orca's process profile | Its overrides, besides supports on |
|---|---|---|---|---|
| PETG | Structural | bearing blocks, brackets and other parts that carry load | `0.24mm Balanced Quality @BBL H2S 0.6 nozzle` | 6 walls, 40% gyroid infill, 5 top and 5 bottom layers; supports 0.24 mm below the part and 0.5 mm beside it |
| PETG | Pulley | pulleys, gears and sprockets, where the teeth must be true | `0.18mm Balanced Quality @BBL H2S 0.6 nozzle` | 4 walls printed inner, outer, inner, with precise wall off (Orca ignores it with that order); outer wall at 60 mm/s; 40% gyroid infill, 5 top and 5 bottom layers; supports 0.5 mm beside the part |
| PETG | Mount | camera and electronics mounts, stiff, with room for inserts | `0.24mm Balanced Quality @BBL H2S 0.6 nozzle` | 4 walls, 30% gyroid infill, 5 top and 5 bottom layers; supports 0.24 mm below the part and 0.5 mm beside it |
| PETG | Draft | a quick check of shape and fit, with the least filament | `0.30mm Standard @BBL H2S 0.6 nozzle` | 10% lightning infill, 2 bottom layers; supports only under overhangs flatter than 25 degrees, with no interface where they stand on the part |
| PLA | Standard | everyday parts | `0.24mm Balanced Quality @BBL H2S 0.6 nozzle` | none |
| G-Flex PETG | Standard | tough parts that bend; Polymaker advises a standard nozzle for the strongest layers | `0.24mm Balanced Quality @BBL H2S 0.6 nozzle` | 6 walls, 40% gyroid infill, 5 top and 5 bottom layers; supports 0.24 mm below the part and 0.5 mm beside it |

Every profile turns supports on with the override `"enable_support": "1"`, so the Settings
step's Supports starts at On and the Layout step keeps instances 12 mm apart. The supports'
type is the process profile's own, tree supports placed automatically, in every profile;
the PETG and G-Flex PETG profiles set the gaps and the threshold for their kind of part. The slice
service's fast suite fails if any profile of the default turns supports off, makes them
manual, or keeps them to the plate or to critical regions only.

Every name in it is in the profile catalog of the pinned Orca and fits the printer, and
every override is one the slice service accepts; the slice service's fast suite checks
both, and its real-Orca suite slices a real part with each profile. Its first filament and
first profile name the Orca profiles of the slice service's default set
([Profiles](plate-configuration.md#profiles)), so a plate sliced with the default and no
change slices as a plate configuration that names no profile would, with the Structural
profile's overrides. The front server's
answer names the default as such ("PenguinSlicer default"), and the wizard's header shows
that name.

## An annotated example, for writing one by hand

[examples/configuration-hand-written.json](examples/configuration-hand-written.json) is a
complete document of the kind the owner places by hand for a group. JSON allows no
comments, so the explanations are here, and the `note` fields are where a writer may leave
their own.

```json
{
  "format": 1,
  "note": "Written by hand for 6238 (Popcorn Penguins), Fri 2026-11-27.",
  "printer": "Bambu Lab H2S 0.6 nozzle",
  "upload_units": "in",
  "filaments": [
    {
      "name": "Black PETG",
      "colour": "#202020",
      "profiles": [
        {
          "name": "Structural",
          "purpose": "strong brackets and plates",
          "printer": "Bambu Lab H2S 0.6 nozzle",
          "filament": "Generic PETG @BBL H2S",
          "process": "0.24mm Balanced Quality @BBL H2S 0.6 nozzle",
          "overrides": {"wall_loops": "4", "sparse_infill_density": "40%", "sparse_infill_pattern": "gyroid"}
        },
        {
          "name": "Draft",
          "purpose": "fit checks and test prints",
          "printer": "Bambu Lab H2S 0.6 nozzle",
          "filament": "Generic PETG @BBL H2S",
          "process": "0.30mm Standard @BBL H2S 0.6 nozzle"
        }
      ]
    },
    {
      "name": "Orange PETG",
      "colour": "#e8742a",
      "note": "Same material as Black PETG; the colour tells them apart in the menu.",
      "profiles": [
        {
          "name": "Structural",
          "purpose": "strong brackets and plates",
          "printer": "Bambu Lab H2S 0.6 nozzle",
          "filament": "Generic PETG @BBL H2S",
          "process": "0.24mm Balanced Quality @BBL H2S 0.6 nozzle",
          "overrides": {"wall_loops": "4", "sparse_infill_density": "40%", "sparse_infill_pattern": "gyroid"}
        }
      ]
    },
    {
      "name": "PETG-CF",
      "colour": "#5a5a5a",
      "profiles": [
        {
          "name": "Stiff bracket",
          "purpose": "stiff brackets and arms",
          "printer": "Bambu Lab H2S 0.6 nozzle",
          "filament": "Generic PETG-CF @BBL H2S",
          "process": "0.24mm Balanced Quality @BBL H2S 0.6 nozzle",
          "overrides": {"wall_loops": "4", "sparse_infill_density": "35%"}
        }
      ]
    }
  ]
}
```

Field by field:

- `format`: always `1` for a document written to this file.
- `note`: optional, anywhere a `note` is listed; say who wrote the document, for which
  group and when. Leave it out if there is nothing to say.
- `printer`: copy the name exactly from the printers of the profile catalog
  ([slice/src/penguin_slice/profiles/catalog/index.json](../slice/src/penguin_slice/profiles/catalog/index.json),
  or the [table of settings](settings-table.md#the-profile-catalogs-names)). A wrong printer
  is not caught: the group then sees a plate of that printer's size.
- `upload_units`: `"in"` or `"mm"`, how the group's STL files are usually written. The
  built-in default says `"mm"`; this group writes its files in inches, so its document says
  `"in"`. A user can still switch on the Parts step.
- `filaments`: one entry for each spool the group wants to choose between. Two entries may
  name the same Orca filament profile, as Black PETG and Orange PETG do; only `name` and
  `colour` tell them apart.
- `colour`: `#` and six hexadecimal digits, roughly the spool's colour.
- `profiles`: the first is picked when the filament is picked. `name` and `purpose` are
  what users read; `printer` repeats the document's `printer`; `filament` and `process`
  are copied exactly from the catalog's filaments and processes, each listed there as
  fitting the printer.
- `overrides`: optional. Each key is Orca's own name for a process setting, as the table
  of settings lists it, and each value is a string written as Orca writes it: whole
  numbers as `"4"`, percentages with the sign (`"40%"`), choices by Orca's value
  (`"gyroid"`), on and off as `"1"` and `"0"`. A setting of the printer profile cannot be
  replaced; a setting of the filament profile, such as another temperature, is replaced
  through a profile's `filament_overrides` in format 2
  ([Format 2, an Onshape group's differences](#format-2-an-onshape-groups-differences)).

A mistake of form (a missing comma, a misspelled field, a colour without its `#`) makes the
document invalid: the group gets the default, the header says so, and the log names the
mistake. A mistake of content that the front server cannot see (a profile name the catalog
does not hold, a setting the slice service does not accept) is met when the group slices
with that profile, as the slice service's refusal.

## Format 2, an Onshape group's differences

As [editing an Onshape group's configuration](../docs/specs/2026-12-15-editing-a-groups-configuration-design-details.md#the-built-in-default-and-an-entry)
and [profiles an Onshape group makes for itself](../docs/specs/2026-12-15-group-profiles-design-details.md#the-configuration-contractsconfigurationmd-the-editing-designs-format-2)
fixed it. A group in this section is an **Onshape group**.

Format 2 stores an Onshape group's configuration as its **differences** from the **built-in
default**, which is one file of PenguinSlicer's, so that a change PenguinSlicer developers make
to the built-in default reaches every Onshape group that has not changed that item. The front
server **merges** the two and the page reads only the merged configuration. Format 1 stays for
pages of before: `config/<group>.json` is never written again, and is read once to start an
Onshape group's differences.

| Name | Shape |
|---|---|
| The built-in default | One file of the front server, `front/src/penguin_front/default_configuration_2.json`, equal to [configuration-default-2.json](examples/configuration-default-2.json). Fields: `format` `2`; `default_version`; `upload_units`; `filaments` (1 to 20, each a filament, below); `dropped`; `changes`. It holds no `download_printers` |
| `default_version` | Derived, never written by hand: the `at` of the last item of `changes`, a full stop and the number of items (`"2026-12-14.1"`). A change to the file that adds no item to `changes` leaves it unchanged, and a fast test that recomputes it fails |
| A filament | `id`, `name` (1 to 40 characters, unique among the filaments), `catalog_filament` (the catalog filament's alias: 1 to 80 characters, never holding `" @"`), `profiles` (1 to 20 entries of a profile), `note` (optional, as in format 1). No colour and no order: every list of filaments is sorted by name after Unicode case folding, the Filament menu included. A filament's profiles keep the built-in default's order, the Onshape group's added profiles after them in the order added |
| The entry of a profile | The one shape, in the built-in default and in an Onshape group's differences alike: `id`; `name` (1 to 40, unique in its filament); `purpose` (1 to 120); `layers` (`"thin"`, `"medium"` or `"thick"`); `overrides` (optional, the process settings changed, as format 1's, never a setting of the table of settings' `follows_nozzle`: layer height and the line widths follow the nozzle and the layers); `filament_overrides` (optional, below); `note` (optional). No field names a printer type, a nozzle, a filament profile or Orca print settings: the Orca print settings come from `layers` by the table of layers' row for the plate's printer type and nozzle ([the catalog entries](slice-http-interface.md#the-wider-catalog-and-profiles)), and a profile prints with its filament's `catalog_filament`. Left out, `overrides` and `filament_overrides` mean none |
| `filament_overrides` | Filament settings changed, under Orca's names (1 to 100 characters): each value a string, or, for a setting of the table of settings' `filament_settings` that is `per_variant`, an object with `standard` and/or `high_flow`, each a string; a flow left out keeps the catalog filament's value. A plain string for a `per_variant` setting is refused (rule 10). Names of `filament_settings` only, but in the built-in default, which may also hold any name of Orca's filament options and `filament_id` (G-Flex PETG's entry holds the 29 values of its own filament profile, `filament_vendor` and `filament_id` among them). The front server checks the form; the slice service's check holds the names and values |
| Identifiers | `id` is 1 to 16 characters of `[a-z0-9]`. A filament's is unique among filaments, a profile's within its filament. **The built-in default's ids** are fixed in its file, never reused (`dropped` included), always begin with `d` and are never 8 characters long; the wizard makes exactly 8 random characters when it adds a filament or a profile, and the conversion exactly 8, so the two never meet. Never shown to a user |
| `dropped` | Entries the built-in default dropped, each a whole filament, or `{"filament": <filament id>, "profile": <entry of a profile>}`, with its content, kept for Onshape groups whose differences use them; never offered to others |
| `changes` | Items of `{"at": <a date, YYYY-MM-DD>, "lines": [<lines>]}`, newest last, each line of the history's line shape ([the history](wizard-front-server.md#the-configuration-format-2-its-history-and-the-catalog)) with the `id` of the item it names. It never names an Onshape group or a person. The source of PenguinSlicer's entries in the history |
| An Onshape group's differences | Format `2`, stored at `config-2/<group>.json` in the state bucket, kind `configuration` ([configuration-differences.json](examples/configuration-differences.json)). Fields: `format`; `saved` (optional); `upload_units` (present only when it differs from the built-in default's); `download_printers` (optional, left out meaning none); `filaments` (optional) with `added`, `removed` and `changed`, each optional, left out meaning none |
| `saved` | Written by the front server at every save, whatever the page sent: `{"save": <the save's id>, "by": {"name"}, "at": <RFC 3339 UTC>}`. Absent from a document placed by hand |
| `download_printers` | 0 to 10 printer types for download, each `{"printer": <the name of Orca's printer profile>, "nozzle_flow": "standard" or "high_flow"}`, naming the nozzle a new plate starts with. At most one entry for each printer type (model). The built-in default has none: an Onshape group with no printer and none for download slices for the built-in default's printer type and nozzle, the H2S with the 0.6 mm High Flow nozzle |
| `filaments.added`, `.removed`, `.changed` | `added`: whole filaments, as in the built-in default. `removed`: ids of the built-in default's filaments. `changed`: `{"id": <a built-in default filament's id>, "name"?, "profiles"?: {"added"?, "removed"?, "changed"?}}`, only the fields changed; a changed profile carries `id` and only what changed: `name`, `purpose`, `layers`, and `overrides` and `filament_overrides` as maps of only the settings changed, merged name by name over the built-in default's (a per-flow value flow by flow), a name mapped to `null` removing the built-in default's change of it |
| The merge | Start from the built-in default's `filaments`; drop the ids in `removed`; apply `changed` at the grain above; add `added`; for each filament or profile in `dropped` that the differences change or add a profile under, or whose leaving would leave no filament or a filament with no profile, add it back marked `"no_longer_offered": true`; settle names (below); order as above. A `removed` or `changed` id the built-in default no longer holds, even in `dropped`, is ignored |
| Names in one place | A filament or profile **holds differences** when it is added, or one of the built-in default's the Onshape group changed. Of two of one name in one place (the filaments, or one filament's profiles), one holding differences and one not, the one not holding them is left out. When both hold differences, both show, the built-in default's with `"display_suffix": " (PenguinSlicer)"`. None holding differences is ever left out |
| The merged configuration | As the built-in default's `format`, `upload_units` and `filaments` after the merge, with `download_printers` (the differences' list, `[]` when none), each filament and profile carrying `no_longer_offered` and `display_suffix` only where they apply |
| The configuration file | Kind `penguinslicer_configuration`, format 1, what History's Download saves and Put back from a file reads ([configuration-file.json](examples/configuration-file.json)): `kind`, `format`, `group`, `group_name`, `entry`, `at`, `by` (`{"name"}`), `default_version`, `differences` (format 2). It holds no printer, printer connector or nozzle, and no summary of what it holds: what it holds is worked out from its `differences`. `group_name`, `by` and `at` are its own record of where it came from and decide nothing; `at` is the entry's time in UTC, or the date alone for the file of one of PenguinSlicer's own entries. `differences` at most 256 kB, the file at most 300 kB |
| Format 1 turned into differences | At the first read with `shape=new` of an Onshape group that has no `config-2/<group>.json`, written there with `if_absent` and no history entry; never written back. The rules are [the editing design's](../docs/specs/2026-12-15-editing-a-groups-configuration-design-details.md#an-onshape-groups-differences-format-2) ("Format 1 turned into differences"): `printer` becomes `download_printers`, each `process` a `layers` word with the differing values carried into `overrides`, a filament matched to the built-in default's by `name` and `catalog_filament`, an added item's id the first 8 characters of a base-32 SHA-256 of `"f\n"` and its name (`"p\n"` for a profile), and a format 1 filament on G-Flex PETG's own filament profile matched to `dgflex` by name. **The result always passes the rules a read holds differences to** (rules 1 to 12, the size among them, and rule 4's no filament and a filament with no profile on the merged configuration), by these rules in order: a split filament's later names take the next number free among the document's filament names and the split names given before ("A" split beside "A 2" gives "A 3"), cut to fit 40 characters; a catalog filament past 80 characters is cut to 80; a profile whose filament profile names no catalog filament (its `filament` empty or beginning `" @"`) is left out, and a filament left with no profile with it; then, while a rule is still broken, the last added filament, else the last changed one, is left out. What is left out is written in the front server's line `configuration_converted_left_out` |

**Rules added to "When a document is invalid",** for format 2, numbered after the six above.
Rules 1 to 4 and 6 hold for format 2 as for format 1, rule 3 over the fields of this section;
rule 5 holds for format 1 only.

7. an `id` is missing, of the wrong form, or repeated where it must be unique, or an added
   item's id has the built-in default's form (begins with `d` and is not 8 characters);
8. `download_printers` breaks its form or its limit of 10, or holds two entries of one
   printer type;
9. a profile's `layers` is missing (in an added profile) or not one of the three words;
10. `filament_overrides` breaks its form (a name not 1 to 100 characters, a value not of the
    form above, a plain string for a `per_variant` setting);
11. `filaments` or a `catalog_filament` breaks its form, or a document holds a field this
    format does not name (a `colour`, an `order` or a profile's `processes` among them);
12. `saved` breaks its form (in a document read from storage; a page's `saved` is replaced).

The limits of 20 filaments and 20 profiles of one filament are checked on the merged
configuration at a save that adds an entry, never at a read. The front server checks no name
against the profile catalog and no override against the table of settings; at a save that adds
or changes a profile's `overrides` or `filament_overrides` it asks the slice service's check
with no printer ([the slice service's HTTP interface](slice-http-interface.md#the-wider-catalog-and-profiles)).
A stored format 2 document that breaks a rule is **unusable**: the read answers the built-in
default alone with `unusable` ([the wizard and the front server](wizard-front-server.md#the-configuration-format-2-its-history-and-the-catalog)),
and the first save replaces it.
