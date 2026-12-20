# Editing an Onshape group's configuration: details for the builders

Not needed for approval. Sectioned like
[the design](2026-12-15-editing-a-groups-configuration-design.md); read it first. Names
marked *proposed* are the builder's to settle; every shape that passes between components is
fixed here and goes into its contract under "To be built" before it is built.

## The code today, verified Wed 2026-12-16

- `front/src/penguin_front/configuration.py`: `GET` and `PUT /api/configuration`; the six
  rules in `parse`; `MAX_CONFIGURATION_BYTES = 262_144`; `MAX_FILAMENTS = MAX_PROFILES = 20`;
  `MAX_NAME_CHARS = 40`; the conditional write on `based_on` (`if_marker`, `if_absent`), the
  repeat recognised by equal canonical bytes (`_repeated`), the line `configuration_edited`
  (`group`, `user_key`, `user_name`, `revision`, `changes` as leaf paths with old and new) and
  `configuration_invalid` (`rule`, `path`, `why`, `revision`). Stored at `config/<group>.json`.
  An invalid stored document is served as the default (`_default`). `records.FORMATS
  ["configuration"]` is 1; a document of another format "is not a format this server reads".
- The revision is the store's marker: the SHA-256 of the contents in the folder form
  (`buckets.py`), the ETag (MD5 of a single-part object) in R2 (`front/README-details.md`).
  Equal contents give equal revisions.
- `front/src/penguin_front/default_configuration.json`: one printer, `Bambu Lab H2S 0.6
  nozzle`; each filament's profiles name one filament profile; the third filament, G-Flex
  PETG, names the own filament profile `Polymaker G-Flex PETG @BBL H2S`.
- `wizard/src/opening.js`: `GET /api/configuration` at opening and from the reload glyph
  (`#config-refresh`, `panel.onReloadConfiguration`, lines 89-97: the configuration, then the
  table of settings when it lacks the configuration's printer); `wizard/src/index.html:29`
  draws it as `↻`, titled "Reload the configuration", at `opacity: 0.35`
  (`wizard/src/css/panel.css:70`). The header reads "Config: PenguinSlicer default" when the
  default is served (`wizard/README.md`). `settleChoice` in `wizard/src/configuration.js`
  keeps the choice by name; the sentences `CONFIG_FILAMENT_GONE`, `CONFIG_PROFILE_GONE`,
  `CONFIG_NOW_USES` in `wizard/src/sentences.js`. No `PUT` is sent.
- `contracts/wizard-front-server.md`, "The configuration" and "A page loaded before a deploy"
  (a raised format is served only to a page whose `X-PenguinSlicer-Page` names a version that
  reads it).
- `front/README-details.md`, "Two front servers at once": both front servers work on one set
  of buckets for up to about 48 seconds at a deploy.
- Built sentences that say "group" alone: `delivery/relay/penguin_delivery_relay/errors.py`
  ("No printer is paired with this group yet.", "This group already has a printer paired[,
  {name}].", "This printer is no longer paired with this group."),
  `front/src/penguin_front/errors.py` (`front.group_not_allowed`: "You are not in that group." /
  "Choose one of your own groups and try again."),
  `delivery/connector/penguin_delivery_connector/config.py` ("address your group opens
  PenguinSlicer at, and start it from there"), and the wizard's fallback for a name not known,
  `YOUR_GROUP = 'your group'` (`wizard/src/printer-sentences.js:101`), which makes "Everyone in
  your group can now send to it.".
- The service's sentence for a failure of the service, `remedy` "Tell the PenguinSlicer team
  what you were doing when it happened.", fixed character for character in
  `contracts/error-report.md` ("The service's words"), held by `check_user_words.py` and copied
  in every component.

## The configuration button and the area

- The gear replaces `#config-refresh` in the header's configuration line (id `#config-open`,
  as the mockup has it), an icon button with the panel's own tooltip "Configuration" and the
  accessible name "Configuration of <name>". Hidden inside advanced settings and the area.
  Its look is [the mockup's](../mockups/before-other-groups/README.md) (`js/wizard.js`,
  `GEAR`). The header's name is the Onshape group's always (`name` of the read), never
  "PenguinSlicer default".
- The area is a view over the panel like advanced settings (`wizard/README.md`, "Advanced
  settings"): what it covers cannot be reached by keyboard; opening puts focus on the band's
  first control; closing returns focus to the gear. Its state (open, which section, which
  item or task, the Onshape group it was opened for, the open form's draft) lives in the
  page's memory only, never the browser's storage.
- **The frame, as the mockup draws it** (`css/config.css`, `js/config.js`, rules 1 to 6 at
  its head): the band `#0b3a66`, one row of 42 px from 480 px and two rows of 62 px below
  480 px (container queries on the panel's width, as the built style sheets use); the list
  156 px wide from 480 px, the current section in solid blue; below 480 px the menu opens
  from the section's name in the band's second row, one row that never wraps, and closes on
  a choice, a click elsewhere or Escape. A long name in the band's second row is cut with
  "…", whole as its tooltip. Nothing scrolls sideways at 320 px. **The design target** is
  fewer than 10 filaments, most often fewer than 5 (the owner); up to the limit of 20 the list
  scrolls within its column from 480 px, and the menu below 480 px scrolls within the panel's
  height, the current section kept in view. A browser test draws both at 3, 9 and 20 filaments.
- **One form at a time** (*proposed* `configForm`): a draft made from the item when its screen
  opens, `dirty()` (Save off and "Changes not saved" hidden while false), `valid()` (Save off
  while a field shows a reason), `save()` and Revert, which makes the draft again. Every way
  off a form (the back button, a section, Close, a change of Onshape group) goes through one
  guard that shows the question at the top of the form when `dirty()`; Save in the question
  saves and then goes. A task's form, and the section Add a filament, is `dirty()` once any
  field holds non-blank text (in Add a filament, once a box is ticked or a word is typed in the
  search); its question is "Leave <task>? What you typed is not kept." with Leave and Keep
  going (for Add a filament, "Leave Add a filament? What you ticked is not kept.").
- **The Onshape group's name in a sentence:** every sentence of the six designs that names the
  Onshape group takes `name` of the read, or `YOUR_GROUP`, reworded to "your Onshape group",
  when none is known. One constant, tested with and without a name.
- A change of current Onshape group (the Onshape group of the Onshape document, phase 4)
  while the area is open closes it, after the question when a form is dirty. A save carries
  the Onshape group the area was opened for, never the current one.
- The new-version reload (`wizard/README.md`, "The page reloading itself for a new
  version") also waits while a form is dirty.
- The page reads `GET /api/configuration?shape=new` (*proposed* query) at every step move,
  on closing the area, on `visibilitychange` to visible and when the Filament or Profile menu
  opens (at most once a second, *proposed*), coalesced as `reloadConfiguration` is today.
  When the revision or the built-in default's version differs from the held one, it then
  reads the catalog entries the
  [wider profile catalog](2026-12-15-wider-profile-catalog-design-details.md) defines.
- The confirmation's buttons: the action's verb, then "Cancel", in place of the form's foot.
  The other designs' screens in the area use the same pair.
- **Uploaded files** keep the built switch on the Parts step outside Onshape, starting at the
  configuration's `upload_units` and kept in the browser's storage as built
  (`wizard/README.md`, "Adding a part outside Onshape"). No screen writes `upload_units`; it
  stays in both formats with its built rule.

## The built-in default and an entry

To be built in `contracts/configuration.md`. The built-in default is one file in the
repository (*proposed* `front/src/penguin_front/default_configuration_2.json`, beside today's
file, which stays for pages of before), with the example
`contracts/examples/to-be-built/configuration-default-2.json` equal to it.

```json
{
  "format": 2,
  "default_version": "2026-12-14.1",
  "upload_units": "mm",
  "filaments": [
    {
      "id": "dpetg",
      "name": "PETG",
      "catalog_filament": "Generic PETG",
      "profiles": [
        {
          "id": "dpetgstruct",
          "name": "Structural",
          "purpose": "bearing blocks, brackets and other parts that carry load",
          "layers": "medium",
          "overrides": {"enable_support": "1", "wall_loops": "6"},
          "filament_overrides": {}
        }
      ]
    }
  ],
  "dropped": [],
  "changes": [
    {"at": "2026-12-14", "lines": [{"what": "filament", "how": "added", "name": "G-Flex PETG", "profiles": ["Standard"]}]}
  ]
}
```

| Field | Rule | Filled by |
|---|---|---|
| `default_version` | Derived, never written by hand: the `at` of the last item of `changes` and the number of items (`"2026-12-14.1"`), so a change to the file that adds no item to `changes` leaves it unchanged and a fast test that recomputes it fails; the page compares it to know the configuration changed when the Onshape group's revision did not | this design |
| `upload_units` | `"in"` or `"mm"` | this design |
| `filaments[]` | 1 to 20; `id`, `name` (1 to 40, unique), `catalog_filament` (the catalog's alias: 1 to 80 characters, no `" @"`), `profiles`, `note`?. No colour and no order: every list of filaments is sorted by name after Unicode case folding, the Filament menu included | this design |
| `filaments[].profiles[]` | 1 to 20; **the entry of a profile**, below | this design (shape), [Onshape group profiles](2026-12-15-group-profiles-design.md) (screens and the filament settings) |
| `dropped[]` | Entries the built-in default dropped, each a whole filament or `{filament, profile}` with its content, kept for Onshape groups whose differences use them; never offered to others | this design |
| `changes[]` | `at` (a date), `lines` (the history's line shape, each naming the item's `id`); newest last; the source of PenguinSlicer's entries. It never names an Onshape group or a person | this design |
| (no `download_printers`) | The built-in default holds no printer type for download; a group's `download_printers` is its whole list | this design |

**The entry of a profile** (the one shape, in the built-in default and in an Onshape group's
differences alike): `id`, `name` (1 to 40, unique in the filament), `purpose` (1 to 120),
`layers` (`"thin"`, `"medium"` or `"thick"`, shown as the profile's Layers, Thin, Medium,
Thick), `overrides` (the settings changed, as today's, never layer height or a line width,
which follow the nozzle and the layers: the profiles design's list), `filament_overrides` (filament settings changed: each
value a string, or for a setting Orca keeps for each nozzle flow an object with `standard`
and/or `high_flow`, each a string; a flow left out keeps the catalog filament's; a plain
string for such a setting is refused, rule 10; in the built-in default only, names the page
does not offer are allowed, as the [profiles design's details](2026-12-15-group-profiles-design-details.md#g-flex-petg-as-an-entry-of-the-built-in-default) say),
`note`?. No field names a printer type, a nozzle or Orca print settings: the Orca print
settings come from `layers` by [the profiles design's table of layers](2026-12-15-group-profiles-design-details.md#the-table-of-layers).
A profile prints with its filament's `catalog_filament`; no other field names a filament
profile. **The built-in default's profiles** are written in this shape by PenguinSlicer
developers by the conversion's rule below, and the real-Orca suite slices each once; the
example above is Structural's (it named 0.24mm Balanced Quality @BBL H2S 0.6 nozzle, Medium's
Orca print settings there, so it keeps no layer height).

**Identifiers.** `id` is 1 to 16 characters of `[a-z0-9]`. **The built-in default's ids** are
fixed in the file and never reused, `dropped` included, and always begin with `d` and are never
8 characters long; the wizard makes exactly 8 random characters when it adds a filament or a
profile, and the conversion exactly 8, so the two spaces never meet (a fast test over the
default's file, and one over the wizard's id maker and the conversion). A filament's is unique
among filaments, a profile's within its filament (the stored plate keeps both). Never shown
to a user. A filament or profile the built-in default adds again under a new id shows again,
even for an Onshape group that removed the earlier id.

## An Onshape group's differences, format 2

To be built in `contracts/configuration.md`, format `2`, at `config-2/<group>.json`
(*proposed*); example `contracts/examples/to-be-built/configuration-differences.json`.

```json
{
  "format": 2,
  "saved": {"save": "q7m2c9xk4h8d1v6tz3pa", "by": {"name": "Alex Chen"}, "at": "2026-12-15T23:32:04Z"},
  "upload_units": "in",
  "download_printers": [
    {"printer": "Bambu Lab X1 Carbon 0.4 nozzle", "nozzle_flow": "standard"}
  ],
  "filaments": {
    "added": [
      {"id": "k3v9q2ma", "name": "Orange PETG",
       "catalog_filament": "Generic PETG", "profiles": [ <entry of a profile> ]}
    ],
    "removed": ["dpla"],
    "changed": [
      {"id": "dpetg", "name": "Black PETG",
       "profiles": {"added": [ <entry of a profile> ], "removed": ["dpetgdraft"],
                    "changed": [{"id": "dpetgstruct", "layers": "thick",
                                 "filament_overrides": {"fan_max_speed": "50"}}]}}
    ]
  }
}
```

| Field | Rule |
|---|---|
| `saved` | Written by the front server at every save, whatever the page sent: `save`, `by.name`, `at` (RFC 3339 UTC). Absent from a document placed by hand |
| `upload_units` | Present only when it differs from the built-in default's |
| `download_printers[]` | 0 to 10 printer types for download (10 is the document's bound only: one entry for each printer type, of the nine the catalog offers), each a printer type with the nozzle a new plate starts with, written `{printer, nozzle_flow}`: `printer` the name of Orca's printer profile (the model and the nozzle's size), `nozzle_flow` `"standard"` or `"high_flow"`. At most one entry for each printer type (model): two whose printer profiles name one model break rule 8, and the page refuses the second with "Bambu Lab X1 Carbon is already under For download.". The built-in default has none: an Onshape group with no printer and none for download slices for the built-in default's printer type and nozzle (the H2S, 0.6 mm High Flow) by the [several printers design's rule](2026-12-15-several-printers-design.md#which-printer-a-plate-starts-on) |
| `filaments.added[]` | Whole filaments, as in the built-in default |
| `filaments.removed[]` | Ids of the built-in default's filaments |
| `filaments.changed[]` | `id` of a built-in default filament, and only the fields changed: `name`, and `profiles` with its own `added`, `removed` and `changed`. A changed profile carries `id` and only what changed, at the smallest grain a user changes: `name`, `purpose`, `layers`; `overrides` and `filament_overrides` as maps of only the settings changed, merged name by name over the built-in default's (a per-flow value flow by flow), a name mapped to `null` removing the built-in default's change of it. So one changed setting never stops the built-in default's later values for the others |

**Order.** Filaments are sorted by name after Unicode case folding, wherever they are listed.
A filament's profiles keep the built-in default's order, with the Onshape group's added
profiles after them in the order added; no screen moves a profile.

**Merging** (*proposed* `configuration_merge.merged(default, differences)`, in the front server
only; the wizard never merges): start from the built-in default's `filaments`; drop the ids in
`removed`; apply `changed` at the grain above; add `added`; for each filament or profile in
`dropped` that the differences change or add a profile under, or whose leaving would leave no
filament or a filament with no profile, add it back marked `no_longer_offered: true`; settle
names (below); order as above. A `removed` or `changed` id the built-in
default no longer holds, even in `dropped`, is ignored. The read answers the merged
configuration with `default_version`.

**Names in one place** (the filaments, or one filament's profiles), after the merge, so rule
4's "two of one name" never arises from the merge: a filament or profile **holds
differences** when it is added, or one of the built-in default's the group changed. Of two of
one name, one holding differences and one not, the one not holding them (always the built-in
default's) is left out. When both hold differences (one of the built-in default's the group
changed, renamed by a later default to a name the group's own holds), both show, the built-in
default's with `display_suffix` " (PenguinSlicer)" after its name. None holding differences
is ever left out. Tests, one for each order: the group renames, then the default adds that
name; the default renames one to a name the group's renamed one holds; the default renames
one the group changed to a name the group's added one holds.

**Rules added to "When a document is invalid"** (numbers continue the contract's):

7. an `id` is missing, of the wrong form, or repeated where it must be unique, or an added
   item's id has the built-in default's form (begins with `d` and is not 8 characters), which
   the page and the conversion never make, so a later default id cannot meet a stored one;
8. `download_printers` breaks its form or limit, or holds two entries of one printer type;
9. a profile's `layers` is missing (in an added profile) or not one of the three words;
10. `filament_overrides` breaks its form (a name not 1 to 100 characters, a value not of the
    form above);
11. `filaments` or a `catalog_filament` breaks its form, or a document holds a field this
    format does not name (a `colour`, an `order` or a profile's `processes` among them);
12. `saved` breaks its form (in a document read from storage; a page's `saved` is replaced).

The limits (20 filaments, 20 profiles of one filament) are checked on the merged
configuration at a `PUT` that adds an entry, never at a read, so a filament PenguinSlicer adds
never makes a stored document invalid. Rule 5 of format 1 applies to format 1 only. The front
server checks no name against the profile catalog and no override against the table of
settings: those are the slice service's checks, and a lost filament is the wider profile
catalog's case.

**The slice service's check at a save.** A `PUT` whose merged configuration adds or changes a
profile's `overrides` or `filament_overrides` (compared by profile id with the merged
configuration it replaces) is sent first to the slice service's check of the
[Onshape group profiles design](2026-12-15-group-profiles-design-details.md) with no printer:
it holds names, forms and the table of settings' own bounds only, **never a printer's or a
nozzle's limit**, which the Settings step checks where the printer and nozzle are known. A save
is refused only for what is wrong whatever the printer: a value outside the table's bounds
(`422 front.configuration_invalid` with the check's report), or a name taken (rule 4). The
slice service unreachable is today's `503 front.slice_unreachable` (a failure of the service,
retryable), with nothing written. A change of `layers` alone needs no check. A new profile whose two
override maps are empty (the one profile of a filament added from the catalog) is not sent,
so "Add a filament" goes through while the slice service is unreachable (a front server
test). **A `PUT` with `put_back` is never sent to the check and never refused by the limits
of 20**: it restores differences once accepted, and the lost and no-longer-offered marks
cover a filament or setting the catalog has lost since (a test: a Put back holding a setting
the table no longer has, with the fake check refusing, is written). **A `PUT` with
`from_file` is a save like any other:** checked by the rules, the limits and the slice
service's check of every profile whose overrides differ from the merged configuration it
replaces.

**Format 1 turned into differences** (*proposed* `configuration_formats.differences_of`) at
the first `shape=new` read of an Onshape group that has no `config-2/<group>.json`, written
there at once with `if_absent` (a lost race reads the winner's), with no history entry, and
never written back to `config/<group>.json`; nothing converts back. First upgraded as before
(each filament's `catalog_filament` = its profiles' filament profile's name before `" @"`;
a filament whose profiles name filament profiles of two catalog filaments split into one
filament per catalog filament, the later ones named "<name> 2", "<name> 3"; the colour and a
top-level `note` dropped, since format 2 names neither). **`printer` becomes
`download_printers`:** `[]` when it is the built-in default's printer profile, or one
the catalog lacks; else `[{printer, "high_flow"}]`, but `"standard"` for a 0.2 mm nozzle or a
model with one flow, the catalog's flow for that nozzle. The flow of the plate's printer type
and nozzle below is the same. **Each profile's `process`** becomes a `layers` word on that
printer type and nozzle (the built-in default's, H2S 0.6 mm High Flow, when `printer` gave no
entry): the word whose row of the table of layers names exactly those Orca print settings;
else the word whose set's layer height is nearest (a tie to Medium). Then `overrides` gains
every value in which the named Orca print settings differ from the word's, at the value Orca
reads (after `inherits`), but for layer height and the line widths, which follow the nozzle
and the layers; a user's own override of a setting wins. **A `process` the catalog lacks**
gives `"medium"` and no added override. Then compared with the built-in default: a filament matching a
built-in default filament by `name` and `catalog_filament` becomes a `changed` entry of that id,
its profiles matched by `name` the same way; every other filament or profile is `added`, with
an id derived as the first 8 characters of a base-32 SHA-256 of `"f\n" + name` (or `"p\n" +
profile name`), a collision broken by replacing the last character by a digit in document
order (still 8 characters). **A field is a difference only where it differs from today's
format 1 default file** (`default_configuration.json`, which stays in the repository): a field
the old document holds equal to that file is never `changed`, so it follows the built-in
default as it moves. **A built-in default filament or profile the old document lacks is not
put in `removed`.** **The one rule for an own filament profile:** a
format 1 filament whose profiles name an own filament profile (today only `Polymaker G-Flex
PETG @BBL H2S`) matches, by `name` alone, the built-in default filament that replaced it
(`dgflex`, "G-Flex PETG"), whatever its `catalog_filament`, and its fields equal to today's
default file are no differences; it is never `added`. Tests: today's default file, saved as an
Onshape group's format 1 document, converts to no differences, and its G-Flex PETG is the
built-in default's entry with its `filament_overrides`; a copy of today's default file
converted against a format 2 default whose PETG purpose has changed shows the new purpose; a
profile on "0.24mm Balanced Quality @BBL H2S 0.6 nozzle" becomes `"medium"` with no added
override, one on "0.30mm Standard @BBL H2S 0.6 nozzle" `"thick"` with none, one on "0.18mm
Balanced Quality @BBL H2S 0.6 nozzle" (Pulley) `"thin"` with none; a profile naming Orca
print settings its row does not hold (a made-up set at 0.21 mm in the test's catalog) takes
the nearest word, Medium, with its other differing values and no `layer_height`; a second
read after the first wrote nothing new. **One test for each shape format 1 allows that the
catalog does not:** a `process` the catalog lacks (`"medium"`, no override); a `printer` the
catalog lacks (no `download_printers` entry, `layers` taken on the built-in default's); a 0.2 mm `printer` (its entry `"standard"`); a top-level `note`
(dropped, the differences valid by rule 11); a document invalid in format 1 (below).
**A format 1 document that is invalid** (served as the built-in default today) gives no
differences and nothing written: the `shape=new` read answers the built-in default with
`unusable` from the format 1 rule broken, as for an unusable format 2 document, and the first
save replaces it with the line `unusable_replaced`.

**The requirement on the built-in default's profiles, held by a real-Orca test, without
exception.** After the conversion every built-in default profile slices to the same result as
before on the printer type and nozzle it was made for (the H2S, 0.6 mm High Flow):
Structural, Mount, PLA Standard and G-Flex PETG's Standard (0.24mm Balanced Quality, now
Medium), Draft (0.30mm Standard, now Thick) and Pulley (0.18mm Balanced Quality, now Thin)
give G-code equal but for the lines that name the profiles, and the existing test that holds
G-Flex PETG's sliced output equal still passes (*proposed*
`test_converted_default_profiles_slice_as_before`). How a converted profile differs is so
counted from Orca's files, not left to test prints.

## Storage, and the move during a deploy

- **Today's document** `config/<group>.json` (format 1) is never written by this release or
  any later one. It is read once to start an Onshape group's differences, and served as it is
  to a page of before.
- **The differences** are at `config-2/<group>.json` (*proposed*), kind `configuration`,
  format 2.
- `GET` with `shape=new`: the merge of the built-in default with `config-2/<group>.json` when
  present (the built-in default alone, with `unusable`, when it breaks a rule), else with
  `config/<group>.json` turned into differences and written as above, else with no
  differences (`revision: null`). `revision` is the stored differences' marker or `null`.
- `GET` without it (a page of before): exactly today's behaviour on `config/<group>.json`, or
  today's default file.
- `PUT`: `based_on: null` writes `config-2/<group>.json` with `if_absent`; otherwise
  `if_marker`.
- **Retiring the read for pages of before:** the first release after the log shows no `GET
  /api/configuration` without `shape=new` for 7 days stops answering it in today's shape.
  `config/<group>.json` stays, read for an Onshape group's start. The own filament profile of
  G-Flex PETG leaves in the release after that one, never in the same, so no deploy order is
  needed ([the profiles design's details](2026-12-15-group-profiles-design-details.md#g-flex-petg-as-an-entry-of-the-built-in-default)).

**Requirement and its tests.** No front server serves the default, or a document it cannot
slice with, because of a document's format, during the overlap; no order of releases is
relied on. Front server, fast suite: after a first
save, every kind of change, a Put back and a repeat, the bytes of `config/<group>.json` are
unchanged and no other key under `config/` is written; a request without `shape=new` gets
today's document byte for byte; `config-2/` is never read without `shape=new`. Wizard, Node:
an answer in format 1 to a `shape=new` read, or a save answered `422` with rule 2, from an
answer whose `X-PenguinSlicer-Version` is older than the page's own, is a quiet retry. **A
configuration answer from a front server older than one the page has already heard from**
(by the same header) is ignored, so a filament the newer release adds never comes and goes
during the overlap: a test alternates answers of two versions, one holding a filament the
other lacks, and the plate on it never moves.

**Contract amendment.** `contracts/wizard-front-server.md` says a raised format is served
only to a page whose version reads it. This design amends that sentence to "a format the
page asks for": a page states what it reads, and the server keeps no table of versions.

## Reading and saving

To be built in `contracts/wizard-front-server.md`, "The configuration".

**`GET /api/configuration?shape=new`**: `configuration` (the merged configuration, format 2
filaments as in the built-in default, each entry from `dropped` marked `no_longer_offered`),
`differences` (the stored differences, or the converted ones, or `null`), `default_version`,
`name`, `revision`, and `unusable`: `null`, or `{"why": "<the reason a person writing by hand
understands>"}` when the stored differences break a rule. Who saved last is `saved`; no history
read is made.

**`PUT /api/configuration`** takes `{differences (format 2), based_on, save}` and optionally
`put_back` (a save's id, only with Put back) or `from_file` (only with Put back from a file:
`{"file_name", "group", "group_name", "entry", "at", "by"}`, copied from the file; never
both). `file_name` is held to the rule every name follows before it is stored: 1 to 120
characters after trimming, none a control, format or direction character; `group_name` and
`by.name` likewise; every other field of the file's own form; any other is `400
front.bad_request`. **The wizard edits the `differences` object it
read directly, by id,** applying the user's one change to it; it never computes differences
from a built-in default, which no route returns. A built-in default change arriving between a
page's read and its save is therefore harmless (a wizard test: a save based on a read of
before a default change writes only the user's one change). `save` is required: 20 characters of `[a-z0-9]`, made by
the page once for each press of Save and sent unchanged with every try; any other form is `400
front.bad_request` before any read. The front server writes `saved` into the document, so every
saved document's contents, and so its revision, differ from every earlier one of the Onshape
group. Answers:

- `200 {revision, name}` after the conditional write and the history entry.
- **A repeat.** The stored document's `saved.save` equals `save`: answered `200` with its
  revision; the entry is written if missing. An entry `config-history/<group>/<save>.json`
  already exists while the stored document has moved on: answered `200` with the current
  revision and `"repeated": true`; the page then reads the configuration.
- `409 front.configuration_changed` otherwise when `based_on` is stale. The page reads the
  configuration again and composes the message from the newer document's `saved` and from
  comparing the item its screen edits, by `id`, in the two merged configurations. A newer
  document without `saved` (placed by hand) gives the sentence "Another user of <Onshape group
  name> saved a change after you opened this screen."
- `422 front.configuration_invalid` (rules 1 to 12; format 1 refused with rule 2: no page
  writes it), `429 front.too_many_requests` past 20 saves a minute by one user (with
  `Retry-After`), and the slice service's check above.

Every refusal a screen can cause is prevented on the screen: the last filament, the last
profile of a filament, a taken or empty name, each limit, and a value outside the table of
settings' bounds (refused in its row as typed, by `settings-at-bounds.json`). The slice
service's check at a save holds nothing else: no printer's or nozzle's limit is ever checked
at a save. So a `422 front.configuration_invalid` that still arrives on a save from a screen
is shown as a failure of the service with the front server's `detail` under Details (a wizard
test). A save from a file is answered `front.configuration_file_invalid` instead (below).

## The history

**Storage** in the state bucket, kind `configuration_history`, format 1 (`records.FORMATS`),
under `config-history/<group>/` (*proposed*):

- `<entry>.json`, the head: `format`, `entry`, `at`, `user` (`{"id", "name"}`), `kind`
  (`"save"` or `"printers"`), `revision`, `based_on` and `default_version` (the built-in
  default's version the save was merged over; saves only), `put_back` (or `null`),
  `lines` (at most 50, then `{"what": "more", "count": n}`), at most 16 kB.
- `<entry>.document.json`: the differences as saved, for every save.
- `<entry>.unusable`: the unusable document's bytes, copied unchanged on the save that
  replaced it, at most 256 kB (a larger stored file is not read today and is not copied);
  deleted with its head. Never offered for Put back.

A save's entry id is its `save`. A printer entry's id is made by the relay, in the same form,
20 characters of `[a-z0-9]` from a cryptographic generator, and stored with the change in the
printer record's `history_due` so a repeat and a restart name the same entry
([several printers' details](2026-12-15-several-printers-design-details.md#the-printers-section));
the front server makes none. One form for every entry, so the history routes' check of the
form accepts them all.

- Written after the conditional write succeeds: the document file, then the head.
- After writing, heads beyond the newest 100 (by `at`) are deleted with their files. Worst
  case for an Onshape group: 100 × (16 kB + 256 kB) + 256 kB, about 27 MB; a document of
  differences is a few kilobytes as expected.
- A failure to write the entry after the configuration was written is the line
  `configuration_history_failed` (*proposed*) and does not fail the save; a repeat of the save
  writes it. With no repeat the entry is lost (accepted).

**PenguinSlicer's entries** are not stored per Onshape group: the history route works them out
at each read from the built-in default's `changes`, each with `by` `{"name": "PenguinSlicer"}`,
`kind` `"default"` and no document, never offered for Put back and not counted among the 100
entries kept. **One is
shown to an Onshape group only when its change appeared in that group's merged configuration:**
an `added` line only when the filament or profile, by its `id`, is in the merged configuration
and not left out by a name; a `removed` line only when it left (not kept as
`no_longer_offered`); a `changed` line only when the group's own value does not hold that
field. A line that did not reach the group is dropped, and an element of `changes` with no
line left shows nothing. Only elements dated after the group's first entry are shown (its
oldest kept head, once the 100 roll over); a group with no head sees none. An entry carries
its date with no time and is placed before that day's heads. Tests in the front server: for
each of the three kinds, one group it reached and one it did not (removed, held by its own
name, own value), and a group made after the element's date.

**Printer entries.** The several printers design calls, in the front server's process (the
relay runs there), `configuration_history.record_printers(group, user, entry, lines)`
(*proposed*), with lines `{"what": "printer" | "printer_connector" | "nozzle", "how": "added" |
"renamed" | "removed", "name", "old_name"?, "connector_name"?, "nozzle"?}`, the one shape of
[several printers' details](2026-12-15-several-printers-design-details.md#the-printers-section).
`entry` is the identifier the relay makes, in the save id's form (above); an entry already
written answers done and writes nothing, so a repeated call writes one entry. Never a serial
number, IP address or access code: the function takes no other field. A printer entry is not
counted in the 20 saves a minute.

**Lines.** The front server compares the old and new merged configurations: filaments and
profiles by `id`, `download_printers` by printer type. Each line is `{"what", "how", "name",
"old_name"?, "filament"?, "profiles"?, "printer"?, "nozzle_flow"?, "value"?, "file_name"?}`
with `what` one of `filament`, `profile`, `profile_layers`, `profile_purpose`,
`profile_settings`,
`download_printer`, `unusable_replaced`, `put_back`, `put_back_file`, `replaced_from_file`,
`section`, `printer`,
`printer_connector`, `nozzle`, `more`; and `how` one of `added`, `removed`, `renamed`,
`changed`. A change no row covers is `section` `changed` with the section's name. The wizard
turns lines into the design's sentences, which name a profile with its filament
(`filament` `added`, with `profiles` the names of its profiles: "Added the filament Generic
PETG, with the profile Standard." or "Added the filament PA6-CF, with the profiles Structural
and Draft.", a filament added always naming its profiles, as the mockup's entries do;
`profile` `renamed`: "Renamed the profile Draft of PETG to Quick."; `profile_layers`, with
`value` the word: "Changed the layers of Structural of PETG to Thin."; `profile_purpose`: "Changed what
Structural of PETG is for."; `profile_settings`: "Changed the settings of Structural of
PETG.", which names the filament and stands over the mockup's "Changed the settings of Low
fan."; `download_printer` `added`: "Added Bambu Lab X1 Carbon, 0.4 mm standard nozzle under
For download."; `unusable_replaced`: "Replaced the saved configuration that could not be
used."; `put_back`: "Put back this Onshape group's changes as they were on <time>.";
`put_back_file`, a file of this Onshape group: "Put back this Onshape group's changes from the
file <file_name>."; `replaced_from_file`, a file of another Onshape group (`from_file.group`
not the current one), with `value` its `group_name`: "Replaced this Onshape group's filaments
and profiles with those of <group_name>, from the file <file_name>."); the
other designs add `what` values and their sentences. The log line `configuration_edited`
carries these lines in place of leaf paths.

**`GET /api/configuration/history`**: `{"entries": [ {"entry", "at", "by": {"name"}, "kind",
"put_back", "has_document", "lines"} ]}`, newest first, every kept entry and the built-in
default's `changes`; reads heads only. Signed in, Onshape group checked, repeat safe.

**`GET /api/configuration/history/<entry>`**: `{"entry", "differences"}`. An `<entry>` not of
the save id's form is refused before any read; a form-valid id the Onshape group has no
document for is `404 front.configuration_save_unknown`. The page then sends `PUT` with those
differences, `based_on` the current revision, a new `save` and `put_back` the entry; the merge
puts them over the built-in default as it is now. The newest save's entry offers no Put back.
The question adds `PUT_BACK_DEFAULT_MOVED` (*proposed*), "PenguinSlicer's own changes since
then stay.", when the entry's head `default_version` differs from the current one (a wizard
test for both forms). A `409` on it shows the question again under "<name> saved a change at
<time>, after you opened the History." from the newer document's `saved`.

**Download.** Every entry the history route lists has Download, PenguinSlicer's and printer
entries included: the configuration as it was after that entry is the document of the
newest save at or before it (for an entry with none kept, the empty differences). The page
reads `GET /api/configuration/history/<entry>/file` (*proposed*) and saves the answer through
the browser under the name the answer gives, `penguinslicer-<group id>-<YYYY-MM-DD of the
entry, Pacific>.json`, then shows "Saved <name> to this computer." under the entry. **The
configuration file**, kind `penguinslicer_configuration`, format 1 (*proposed* names; its
example `contracts/examples/to-be-built/configuration-file.json`):

```json
{
  "kind": "penguinslicer_configuration",
  "format": 1,
  "group": "6238",
  "group_name": "6238 (Popcorn Penguins)",
  "entry": "q7m2c9xk4h8d1v6tz3pa",
  "at": "2026-12-15T23:32:04Z",
  "by": {"name": "Alex Chen"},
  "default_version": "2026-12-14.1",
  "differences": { <format 2 differences> }
}
```

It holds no printer, no printer connector, no nozzle and nothing of the printers' records, and
no summary of what it holds: what the question says the file holds is worked out from its
`differences` (below), so a file edited by hand cannot claim one thing and hold another. Its
`differences` are at most 256 kB, as the document; the file, with its heading, at most 300 kB,
so a configuration at the limit downloads a file Put back from a file takes. `group_name`,
`by` and `at` are the file's own record of where it came from, shown as such; they decide
nothing (a file of another `group` is taken as any other).

**Put back from a file.** The page reads the chosen file with the browser's file reader, at
most 300 kB, and parses it as JSON: a file that is not JSON, or whose `kind` is not
`penguinslicer_configuration`, or whose `format` the page does not read, shows "<file name>
is not a PenguinSlicer configuration, so nothing was put back." and sends nothing. Otherwise
it sends the file's `differences` to *proposed* `POST /api/configuration/file-preview` (body
`{"differences", "from_file": {"group", "entry"}}`; signed in, Onshape group checked, repeat
safe, counted with the page's reads), which runs the same rules, limits and slice service's
check as the `from_file` save below, merges over the built-in default as it is now, writes
nothing, and answers `200 {"filaments": [<names, sorted>], "profiles": <count>}` or the
save's own refusal (below). The page shows the question from that answer and the file's
`group_name`, `by` and `at` (the time in the page's form, Pacific), the main design's words,
which stand over the mockup's: for a file whose
`group` is the current Onshape group's, "<file name> holds the configuration of <group_name>
after <by>'s change of <time>: the filaments <names>, with <n> profiles. Put back this Onshape
group's changes as they were in this file? Put back undoes later changes. The History keeps
them." with **Put back**; for another Onshape group's, "<file name> holds the configuration of
<group_name> after <by>'s change of <time>: the filaments <names>, with <n> profiles. Replace
the filaments and profiles of <current Onshape group> with those in this file? Printers stay
as they are. The History keeps what is replaced." with **Replace** (*proposed*
`FILE_PUT_BACK_QUESTION` and `FILE_REPLACE_QUESTION`). Either sends `PUT` with the file's
`differences`, `based_on` the current revision, a new `save` and `from_file`. The front server checks the differences by rules 1 to
12, the limits and the slice service's check above, and refuses a file of a `group` other
than the current one in nothing: it takes any PenguinSlicer configuration, and writes the
history line `put_back_file` or `replaced_from_file` by whether `from_file.group` is the
current Onshape group. Differences over 256 kB are refused by the document's limit. Every
refusal of a file, by the preview or by the save, is `422 front.configuration_file_invalid`
with `why`: `"rule"` for the rules and limits, which the page shows as "<file name> is not a
PenguinSlicer configuration, so nothing was put back.", the rule under Details; `"value"` for
the slice service's check (a value outside the table of settings' bounds, never a printer's
limit), which the page shows as "<file name> holds a value PenguinSlicer does not accept, so
nothing was put back." over "<profile> of <filament>: <the check's sentence>" (*proposed*
`FILE_VALUE_REFUSED`), as "Structural of PETG: Nozzle temperature must be at most 350, not
2400.". The
entry's head keeps `from_file` with the file's `group` and `entry`, never its bytes; the log
line `configuration_edited` gains `from_file_group` and `from_file_entry` and carries its
lines without `file_name`, so neither the file's contents nor its name reach the log or
Sentry.

## A plate that is open

- The stored plate (`plates/<plate_id>`) keeps `settings.config_filament_id` and
  `settings.config_profile_id` (the configuration's identifiers, named apart from Orca's
  `filament_id`) beside the names; `settleChoice` finds by id first, then by name (a plate stored before this
  release has names only). A removed filament falls to the first filament that fits the
  plate's printer type and nozzle, as the wider profile catalog's stored plate does.
- The page keeps the configuration it took in `state.configuration`, and a newer read in
  `state.configurationWaiting` (*proposed*) while a slice runs or exists for the plate; the
  result and the Send step show `CONFIG_CHANGED_AFTER_SLICE` (*proposed*) with Slice again,
  which takes the waiting one, as does moving to the Parts, Settings or Layout step. A read
  with a revision and `default_version` equal to the held ones changes nothing.
- The plate's target and nozzle follow the
  [several printers design's rule](2026-12-15-several-printers-design.md#which-printer-a-plate-starts-on);
  this design states none. The page takes the plate size from the table of settings' entry
  for the printer type and nozzle, as today.
- The filament and profile notifications are today's, reworded: `CONFIG_NOW_USES` reads "The
  parts now use <filament> · <profile>." in place of "The plate now uses …", by the rule that
  "plate" is not the user's word for the user's work.

## Error codes

| Code | Status | Kind | When | Retryable |
|---|---|---|---|---|
| `front.configuration_changed` | 409 | Can act on | As today | false |
| `front.configuration_invalid` | 422 | Failure of the service, changed from "Can act on": every case a screen can cause is prevented there (the save's check holds the table's bounds, which the screen holds as typed, and never a printer's limit), and a person writing by hand reads the `detail` | As today, with rules 7 to 12 | false |
| `front.too_many_requests` | 429 | Can act on, as today | Past 20 saves a minute by one user | true |
| `front.slice_unreachable` (existing) | 503 | Failure of the service, as today | The slice service's check at a save cannot be made | true |
| `front.configuration_save_unknown` | 404 | Can act on | A history entry with no kept document (Put back only); message "That earlier configuration is no longer kept.", remedy "Choose a newer save from the History." | false |
| `front.configuration_file_invalid` | 422 | Can act on | A `PUT` with `from_file`, or the file's preview, whose differences break a rule or limit (`why` `"rule"`: "<file name> is not a PenguinSlicer configuration, so nothing was put back.", the rule under Details) or hold a value the slice service's check refuses (`why` `"value"`: "<file name> holds a value PenguinSlicer does not accept, so nothing was put back." over the check's sentence) | false |
| `front.group_not_allowed` (existing) | 403 | As today | As today, its sentences reworded: "You are not in that Onshape group." / "Choose one of your own Onshape groups and try again." | false |

The wizard's sentences (the conflict messages, the screens' reasons, the line after a slice)
go in `wizard/src/sentences.js` and pass `check_user_words.py`. The lines
`configuration_invalid` and `configuration_history_failed` are failures of the service for
the [Sentry design](2026-12-15-sentry-design-details.md) to list.

## Tests

Each at the lowest level that shows it; no joined test is added, since the front server and
the wizard already run joined and nothing here needs real processes to show.

- **Front server, fast suite:** rules 7 to 12 each broken on purpose with its path; the merge:
  an entry added to the built-in default appearing for an Onshape group with no differences
  and for one with differences that do not name it, absent for one that removed it; a changed
  field kept over a built-in default change to that field, an unchanged field following it; a
  changed setting or Layers of a profile leaving the built-in default's later change to
  another setting of it reaching the group; a filament moved to `dropped` kept and marked for
  an Onshape group that changed it or added a profile under it, and for one it would leave
  with no filament or a filament with no profile, gone for another; the three orders of a
  name clash above; filaments sorted by name in every answer. **The conversion:** today's default and the
  hand-written example in format 1 turned into differences, merged, give every filament and
  profile of the old document with their settings, plus any built-in default entry the old
  document lacked; a filament split by two catalog filaments; derived ids stable across reads
  and unique on a collision; the format 1 shapes and the real-Orca requirement on the built-in
  default's profiles, above. The storage requirement's tests above; `saved` written by the
  server over a page's; X, then Y, then X again by hand and X by Put back, with the Put back's
  answer lost and repeated: four entries, four different revisions; a Put back after the
  built-in default gained a filament keeps that filament; a repeat after another user's save
  answered `repeated`; a save id or entry id of the wrong form (a path separator among them)
  refused before any read; the 101st entry deletes the oldest head and its document; an
  unusable document's bytes kept on the first save; the history entry's failure not failing
  the save; each `lines` kind from a pair of merged configurations; PenguinSlicer's entries
  shown only where they reached the group (the tests above) and never offered for Put back;
  `default_version` recomputed from `changes`;
  printer entries refuse any field but theirs; `429` past the limit; the slice service's check
  called with no printer for a save that adds or changes a profile's settings, not for
  `layers` alone, and `503` with nothing written when it is down; a save whose value passes
  the table's bounds and exceeds a printer's limit, in an Onshape group with an H2S and an A1,
  written (*proposed* `test_save_never_checks_printer_limits`, the profiles design's); the history route newest first; the document
  route and `404`; the file route's answer for a save, a printer entry and PenguinSlicer's
  entry, holding no printer field; a `from_file` save: another Onshape group's file accepted,
  a file breaking rule 11 refused with `front.configuration_file_invalid` `why` `"rule"`, the
  check refusing one with a setting out of bounds with `why` `"value"` and the check's report,
  differences of 256 kB plus one byte refused; the file's preview answering the names and
  count worked out from the differences (a file whose heading claims other filaments shows
  only those its differences give), each refusal of the save, and writing nothing; a
  `file_name` holding a control or direction character refused `400`, the line
  `replaced_from_file` for another Onshape group's file and `put_back_file` for its own, the
  log line without the file's name; a second entry of one printer type in `download_printers`
  refused by rule 8; a printer entry's id from the relay accepted by the history routes.
- **Wizard, Node:** the guard on every way off a dirty form (back button, section, Close,
  change of Onshape group) and its three answers; a task's question only once something was
  typed, and Add a filament's once a box is ticked or a word typed; the file's two questions,
  Put back for its own Onshape group's file and Replace for another's; Escape closing only the menu; Save off until dirty and while a field shows a reason,
  Revert making the draft again; the sections in order with the filaments sorted; Put back
  absent on the newest save's entry and on PenguinSlicer's and printers' entries; Download on
  every entry and its line; a chosen file that is not JSON, of another `kind` or of an unread
  `format` refused with the sentence and nothing sent; the file's question from the preview's
  answer and the file's `group_name`, `by` and `at`; both refusal sentences of a file;
  each check and limit of a filament's form; the three conflict messages from fake answers,
  Save again applying the one change to the new document by id and Revert taking theirs; one
  save id across the retries of one press, a new one for the next press; the plate rules:
  rename by id, removal before and after a slice, the waiting configuration and its line, the
  user's own save re-slicing; reads at step moves, on becoming visible and on opening a menu
  coalesced, followed by the catalog entries' read; no self-reload with a dirty form; the
  history lines to sentences, an unknown `what` as "Changed <section>.".
- **Wizard, browser:** the gear at 320 px with the longest Onshape group's name and in the
  Onshape group details' line; the band, the list and the menu, and each screen of this
  design at 320 px, 479/480 px and 640 px, no sideways scroll, Close always visible; keyboard
  focus in and out.
- **Pictures:** a `look-configuration` target draws the header with the gear and every screen
  of this design at 320 and 640 px beside
  [the mockup's pictures](../mockups/before-other-groups/README.md) of the same screen
  (`screens/<setup>-<screen>-<width>.png`).
- **Contracts:** the format 2 examples under `to-be-built/` held by `check_to_be_built.py`
  until built; the built-in default's file equal to its example.

**Fakes.** The wizard's fake front servers (`wizard/tests/fakes/`) answer `shape=new` with a
merged configuration and its differences, keep history entries, can answer the next save `409`
after applying another user's document, and can answer as a front server of before. The front
server's fake of the slice service's check answers yes, a refusal or unreachable. The fake of
R2 needs nothing new: conditional writes, listing and deleting are seen in the R2 calibration
run of Sat 2026-12-05.

## Principles the design touches

| Principle | Conforms or amends |
|---|---|
| Standing requirement "Errors": every failure an error report with a test | Conforms: two new codes, one code's kind changed, each with its test |
| "Words": no student, mentor or team; "administrator" only where a permission differs | Conforms: no permission differs, so no sentence says "administrator" |
| "Deploys": no user interrupted; a page of the previous version keeps working | Conforms: today's document never written, served to pages and front servers of before; quiet retry against an older front server; a change to the built-in default reaches every Onshape group at its deploy |
| "Retrying": one policy | Conforms: saves and reads use the page's request module |
| "Supportable from the server" | Conforms: `configuration_edited` kept with the history's lines; history-write failure logged |
| "Tests" | Conforms: no real time, no joined test |
| Architecture, security: every user of an Onshape group may do everything | Conforms; nothing added that tells users of an Onshape group apart |
| Architecture, security: nothing read from the state bucket starts a print | Conforms: the configuration and the history start nothing |
| Owner's direction: printer serial, address and access code never on the server | Conforms: no field holds them, unknown fields are refused (rule 3), printer entries take names only |
| Contract rule: a format raise is served only to a page whose version reads it | Amends, to "a format the page asks for" |
| Configuration contract: a saved document is a whole configuration | Amends: it is the Onshape group's differences from the built-in default |

## Adversaries each mechanism defends against

| Mechanism | Adversary | Kept? |
|---|---|---|
| The check of the Onshape group on every configuration and history request (existing) | A signed-in user of another Onshape group | Yes |
| The save id's and entry id's exact form, checked before any read | A signed-in user naming another Onshape group's history file | Yes |
| The conditional save and the conflict message | No adversary: two honest users of one Onshape group at once | Yes, as correctness |
| The history and Put back | No adversary: a user's mistake | Yes, as recovery; nothing in it stops a user of the Onshape group |
| 100 entries, 20 saves a minute, 256 kB (300 kB for a file) | Any signed-in stranger (an Onshape group of one) filling the state bucket or writing to it by a script | Yes |
| The front server deriving the history's lines and doing the merge | No adversary of the Onshape group; it keeps the lines and the merged configuration true without trusting page text | Yes, as correctness |
| A file put back read only as the configuration's form, checked by the rules and the slice service's check | A file crafted by anyone and handed to a user (a file "from another Onshape group") | Yes: it reaches Orca only as a checked save can; its name is held to the names' rule before another user sees it, and its name and contents never reach the log |

Nothing defends against a user of the same Onshape group or the owner, as the owner directs.

## Assumptions about outside systems

| Assumption | Rests on | Seen or believed | If wrong |
|---|---|---|---|
| R2 refuses a write whose `If-Match` ETag is stale, and keeps the earlier winner | The R2 trial of Sat 2026-12-05 and the calibration run that evening | Seen | Two saves could both succeed and one be lost silently; the conflict message would never show |
| R2 lists a prefix of about 200 files (101 heads, 100 documents, an unusable copy) in one answer | The bucket interface's listing tests in the same calibration run | Seen for listing; that count not tried | Retention could skip some entries; storage grows past its bound |
| Onshape gives a user's name at sign-in and it identifies the person to the Onshape group | The sign-in as built (`/api/me`) | Seen in real Onshape for the owner's account only | The history shows a name other users do not recognise |
| Onshape's right panel can be as narrow as 320 px | The plan's narrowest panel | Believed | The area's rows would wrap; nothing breaks |
| Chrome lets a page save a file it made inside Onshape's panel | The sliced file's Download, which works in the panel today | Seen | Download of a configuration would not work inside the panel; it works in a browser tab |
| Chrome opens a file chooser from a page inside Onshape's panel | No built code opens one there; the fake Onshape's frame has no `sandbox` attribute, so no suite can show it | Believed; tried by hand in real Onshape during the build | Put back from a file would not work inside the panel; the user opens PenguinSlicer in a browser tab and puts the file back there |
| Railway's clock is right to a second or so | Railway's hosting | Believed | Entry times are off by the clock's error; the order of heads by `at` could swap two saves made within that error |

## Differences from the code as built

Everything below is built across the three stages of
[the plan](../plans/2026-12-17-before-other-groups-plan.md) (stage 3 on Sun 2026-12-20, its
choices in [the wizard's details](../../wizard/README-details.md#the-history) and the build
records 3W1, 3W4, 3W5 and 3J), but for the line kinds and texts "from the text before the mockup
rounds", which are not built. Stage 3's departures from this text: the page line
`config_file_chosen` records the file chooser's first use (the plan's decision 8); a date alone in
`from_file.at` is taken; the History sends its own `PUT` with `put_back` or `from_file` and reads
the built-in default's version from the entry's file; Put back is offered only where
`has_document`; `takesWaiting` also takes the waiting configuration when the slice it waited for
goes away; and nothing records a Download of an entry's file. What follows is the list as written
before the build.

- `configuration.py`: the differences at `config-2/<group>.json` and their rules, the merge,
  the conversion, `shape=new`, `saved`, the save id and its repeat, the slice service's check,
  the history heads, documents and retention, the unusable copy, the save limit, printer
  entries, PenguinSlicer's entries; the history routes. `_repeated` by bytes is replaced by the
  save id. The built-in default gains its second file with fixed ids, `dropped` and `changes`.
- `records.FORMATS["configuration"]` 1 → 2; a new kind `configuration_history`.
- The wizard: the gear in place of `#config-refresh`; the header's name always the Onshape
  group's; the area with its band, list, forms and guard, a filament's section and History
  with Download and Put back from a file; filaments sorted by name in the Filament menu;
  reads at step moves, on visibility and on opening a menu; ids in the stored plate; the
  waiting configuration and its line; `CONFIG_NOW_USES` reworded; new sentences.
- **From the text before the mockup rounds** (what the builders of an earlier reading would
  look for): the header with its muted line `CONFIG_SHARED_BY`, the sections' summaries,
  Close configuration and Back to configuration; `colour`, `order` and `profile_order`; a
  profile's `processes` and rule 9's old meaning; the line kinds `profile_process`,
  `upload_units` and `moved`; the section Uploaded files; a converted profile keeping its
  layer height as an override; a printer entry's id made by the front server; several
  entries of one printer type in `download_printers`. None is built.
- Sentences reworded to say "Onshape group": the three of the relay's listed above (those the
  [several printers design](2026-12-15-several-printers-design.md) keeps), the front server's
  `front.group_not_allowed`, the printer connector's line in `config.py`, and the wizard's
  `YOUR_GROUP`, "your Onshape group".
- The service's words: `remedy` "Tell PenguinSlicer developers what you were doing when it
  happened." in `contracts/error-report.md` (and its sentence "They name the PenguinSlicer
  team"), `check_user_words.py`'s copy of the two sentences, and every component's copy (the
  slice service, the front server, the relay, the wizard), with each example that carries them.
- Contracts: `configuration.md` (the built-in default's file, the differences, rules 7 to 12,
  the merge, the annotated example; the passages "after the reload glyph" and "A fixed set,
  until the edit screens exist"), `wizard-front-server.md` (the reads, the save, the history
  routes and the file route, `from_file`, the new codes, the amended format rule), their
  examples and the configuration file's, `error-report.md` (the codes' kinds and the reworded
  sentences).
- Documents rewritten: `front/README.md` "The fixed set, until the edit screens exist" and the
  accepted risk "no second copy" (now: no second copy of the bucket, a history of saves);
  `wizard/README.md` "The current group" (the reload glyph, "Config: PenguinSlicer default"),
  "Adding a part outside Onshape" (the switch stays: no screen of the configuration area sets
  the units) and the invalidation passage ("whatever the configuration changes when it is read again");
  `docs/architecture.md` "The configuration"; the plan's backlog entry "Edit screens for the
  configuration", removed when built.

## Adversarial review (folded in)

This design was reviewed once on its own and twice as part of the set of six, before the
owner read it, and revised to every finding judged material; the body of both files states
the result. The records:
[the review of this design](../orchestration/before-other-teams/reviews/editing-a-groups-configuration-review.md),
[the review of the six as a set](../orchestration/before-other-teams/reviews/whole-set-review.md),
[the rulings that settled where the six met](../orchestration/before-other-teams/rulings-after-review.md)
and [the check of the revised set](../orchestration/before-other-teams/reviews/whole-set-check-2.md).
