# Plate configuration

What the slice service slices: the parts, where each instance of a part sits on the plate
and how it is turned, and the printer, filament and process profiles with the settings
that replace the process profile's values. It is a description, not work: one plate
configuration is one plate and gives one [sliced file](sliced-file.md). Slicing it is a
slice job of the slice service. An instance is one placement of a part on the plate; a
part printed once has one instance.

A plate configuration is a JSON object, sent to the slice service's HTTP interface
([its contract](slice-http-interface.md#post-slices--submit-a-plate-configuration)). The
wizard makes it, on the Preview step, and the front server passes it on with the user key
of the signed-in user.

**What is built.** The slice service reads one form, the one built in phase 2, which
[The form built in phase 2](#the-form-built-in-phase-2) describes with every one of its
subsections, from [Fields in phase 2](#fields-in-phase-2) to
[Shared plates for the placement checks](#shared-plates-for-the-placement-checks): parts named by hash with their units, no files sent with the
plate configuration, the plate's id and the submission's value, an instance turned by a
rotation, and every setting of the table of settings under Orca's own name. Its example is
[examples/plate-configuration-phase-2.json](examples/plate-configuration-phase-2.json),
which the slice service accepts once its two parts are uploaded.
[Instance](#instance), [Coordinates](#coordinates), [Profiles](#profiles), [Limits](#limits)
and [Checks](#checks) hold for that form too, with the changes each names in its first line. [Fields](#fields), [Part](#part),
[Overrides](#overrides) and [Example](#example) describe the form before phase 2, which the
slice service no longer reads; they are kept because the sliced file's example was made
from that plate, and their example file is named for it,
[examples/plate-configuration-before-phase-2.json](examples/plate-configuration-before-phase-2.json).
Sent as it is, the slice service refuses it (`slice.bad_plate_configuration`).

<a id="to-be-built"></a>

## The form built in phase 2

Built in the slice service in phase 2, all of it: parts named by hash with their units, no
files sent, `plate_id` and `submission_id` required and logged, an instance's `rotation`,
the parts missing from the part store listed in one report, the limits of
[Limits in phase 2](#limits-in-phase-2), every setting of the table of settings under
Orca's own name ([Settings in phase 2](#settings-in-phase-2)), the repeat and the
replacement of [The plate and the submission](#the-plate-and-the-submission), and the shared
plates of [Shared plates for the placement checks](#shared-plates-for-the-placement-checks).
The wizard makes this form and the front server passes it on.

How it differs from the form before phase 2, in short:

- **A part is named by the SHA-256 hash of its bytes and its units label,** and no file is
  sent with the plate configuration. Each part is uploaded once, by itself, when the user
  adds it; the slice service checks it then and keeps it in its part store under the user
  key, the hash and the units. Slicing again uploads nothing.
- **The page makes an id for each plate and a value for each submission,** and the plate
  configuration carries both. A later slice of the same plate replaces that plate's earlier
  unfinished slice job; a repeat of one submission is answered with the first attempt's
  slice job.
- **Every setting the table of settings accepts** may replace a value of the process
  profile, under Orca's own name; the four overrides with their listed values go.
- **An error report lists the parts missing from the part store,** and the wizard uploads
  those parts again and submits again.
- **An instance may lie any way,** not only with one of the part's six axes up: it may carry a
  general rotation in place of an axis, so that a part laid on any face of its convex hull
  can be sliced.
- **One shared set of plates** keeps the wizard's placement check and the slice service's in
  agreement.

### Fields in phase 2

| Field | Type | Required | Meaning |
|---|---|---|---|
| `plate_id` | string | yes | The id the page made for this plate (see The plate and the submission). |
| `submission_id` | string | yes | The value the page made for this submission (see The plate and the submission). |
| `parts` | object | yes | The parts, each under a key of its own (see A part in phase 2). Only parts an instance names are read. |
| `instances` | array | yes | The instances on the plate (see [An instance in phase 2](#an-instance-in-phase-2)): at least one and at most `MAX_INSTANCES`, using at most `MAX_PARTS` different parts. |
| `printer` | string | no | The printer profile's name, from the profile catalog. Left out: the default set (see [Profiles](#profiles)). |
| `nozzle_flow` | string | no, and only with `printer` | `"standard"` or `"high_flow"`: the flow of the printer type and nozzle sliced for, the pair (`printer`, `nozzle_flow`) naming one of the catalog's printer types and nozzles. Left out: `"high_flow"`, but `"standard"` when the printer profile's nozzle is 0.2 mm (see [The nozzle's flow and the filament's changes](#the-nozzles-flow-and-the-filaments-changes)). |
| `build_plate` | string | no, and only with `printer` | The build plate sliced for, one of six words; left out: Textured PEI ([The build plate](#the-build-plate)). |
| `filament` | string | with `printer` | The filament profile's name, from the profile catalog, fitting the printer. |
| `process` | string | with `printer` | The process profile's name, from the profile catalog, fitting the printer. |
| `overrides` | object | no | Settings that replace values of the process profile, under Orca's own names (see Settings in phase 2). Left out: none. |
| `filament_overrides` | object | no | Settings that replace values of the filament profile `filament`, under Orca's own names, one value string each, already resolved for the plate's nozzle flow (see [The nozzle's flow and the filament's changes](#the-nozzles-flow-and-the-filaments-changes)). Left out: none. |
| `local_time` | string | no | As built: the caller's local time as `YYYYMMDD-HHMM`, used in the sliced file's name. |

A field not listed, in the plate configuration, a part or an instance, refuses the plate
configuration (`slice.bad_plate_configuration`), as built. The whole plate configuration
is at most 1 MB (see Limits in phase 2).

### A part in phase 2

The key of a part is, as built, 1 to 64 letters, digits, `-` or `_`; the page chooses it
and it means nothing beyond the plate configuration.

| Field | Type | Required | Meaning |
|---|---|---|---|
| `name` | string | yes | As built: the part's name, not empty, at most 200 characters (`MAX_PART_NAME_CHARS`). It names the part's instances and the sliced file. |
| `sha256` | string | yes | The SHA-256 hash of the part's bytes, as 64 lowercase hexadecimal characters: the hash the slice service answered when the part was uploaded. |
| `units` | string | yes | The part's units label: `"mm"` for millimetres, `"in"` for inches. With `sha256` it names one entry of the part store: the same bytes under the other units are another part. |
| `overrides` | object | no | **The part's settings**: for every instance of this part, values that stand over the plate configuration's `overrides`, which stand over the process profile's ([The settings of one part](#the-settings-of-one-part)). Left out or empty: none. |

A part is found in the part store under the user key of the request, its `sha256` and
its `units` together, and nowhere else: a part another user uploaded is never found, and
nobody can learn whether another user uploaded a given file. A part is not checked again
when a plate configuration names it, except that it must fit the plate's own printer in
some orientation (`slice.part_too_large`), since on arrival it was tested against the
largest printer in the profile catalog.

**Units.** The part's STL is in its units, and the slice service alone applies the scale:
a part in inches is multiplied by 25.4 about the STL's own origin, before anything else,
so that every figure after that is in millimetres. The orientation, footprint, angle and
position of an instance are then exactly as in [Coordinates](#coordinates), and an
instance's `x` and `y` stay in millimetres on the plate whatever the part's units. A part
without a units label, or with any value other than `"mm"` and `"in"`, refuses the plate
configuration (`slice.bad_plate_configuration`); the slice service never guesses units.

### An instance in phase 2

An instance has the fields of [Instance](#instance), as built, except that its turn out of the
part's own coordinates is given in exactly one of two ways:

| Field | Type | Required | Meaning |
|---|---|---|---|
| `ref` | string | yes | As built: the key of the part this is an instance of. |
| `orientation` | string | one of the two | As built: which axis of the part points up, one of the six of [Coordinates](#coordinates). |
| `rotation` | array of 4 numbers | one of the two | A general turn, for a part laid on a face of its convex hull that is not a side of its bounding box: a unit quaternion `[w, x, y, z]`, applied to the part in place of the matrix `M` of an orientation. |
| `angle` | integer | yes | As built: whole degrees, 0 to 359, turned counterclockwise about the vertical, applied after the orientation or the rotation. |
| `x` | number | yes | As built: where the centre of the instance's footprint goes on the plate, in millimetres. |
| `y` | number | yes | The same, along the plate's other axis. |

An instance with both `orientation` and `rotation`, or with neither, refuses the plate
configuration (`slice.bad_plate_configuration`). A `rotation` is refused the same way when it
has other than four elements, an element that is not a finite number, or a length
(`sqrt(w² + x² + y² + z²)`) that differs from 1 by more than 1e-6; the slice service divides
it by its length before use, and `q` and `-q` are the same turn. The page sends `orientation`
whenever the turn is one of the six, and `rotation` otherwise.

The turn of a `rotation` is the matrix of the quaternion, row-major:

    M = ((1 - 2(y² + z²),  2(xy - wz),       2(xz + wy)),
         (2(xy + wz),      1 - 2(x² + z²),   2(yz - wx)),
         (2(xz - wy),      2(yz + wx),       1 - 2(x² + y²)))

applied to each vertex `v` of the part, after its units' scale, as `v' = M v`. Steps 2 and 3
of [Coordinates](#coordinates) then hold unchanged for that `M`: the footprint is the convex
hull of the turned part's vertices seen from above, its centre the centre of the turned
part's bounding box in x and y, the instance turns by `angle` about the vertical line through
that centre, the centre goes to (`x`, `y`) and the instance's lowest point to z = 0. So the one
transform `p_plate = Rz(angle) M p_part + t` holds for both forms. The slice service writes the
same transform into the plate it gives Orca, and its placement check, the wizard's and the
shared plates below use it.

For example, a part laid on a face whose outward normal in the part's coordinates is the unit
vector `n` takes the rotation that turns `n` onto `(0, 0, -1)`, so that the face lies on the
plate.

### The plate and the submission

**The plate's id.** `plate_id` is 1 to 64 letters, digits, `-` or `_`. The page makes it
when a plate begins (a new tab with an empty plate, the user removing all parts with the
Parts step's button for it, a change of group), as a
random UUID, and keeps it with the plate in the browser's storage, through a refresh and
for as long as the plate lives. Every plate configuration the page submits for that plate
carries it. The slice service compares plate ids and never interprets them, and only
within one user key.

When a plate configuration arrives while an earlier slice job of the same user key and
the same `plate_id` is still waiting or running, the slice service ends the earlier one
early: its last [progress report](progress-report.md) has the state `cancelled` and the
reason `replaced`. The earlier slice job gives up its place before the new one is
counted, so a user who slices a changed plate while every place is taken is not refused on
account of their own earlier slice. A slice job is never ended early on account of
another plate's, or of another user key's.

**The submission's value.** `submission_id` is 1 to 64 letters, digits, `-` or `_`. The
page makes a new one, as a random UUID, each time it decides to slice: entering the
Preview step with a plate that is not yet sliced as it now stands, Slice again, and
submitting again by itself after a slice job ended because the slice service was asked to
stop or after the slice service restarted. It sends the same value again whenever it
repeats a submission whose answer did not arrive, and when it submits again after
uploading parts the slice service said were missing.

The slice service remembers each submission's value beside the slice job it started, for
as long as it remembers the slice job (two hours after the slice job ends). A plate
configuration whose user key and `submission_id` are those of a slice job it remembers is
answered with that slice job, as if it had just been accepted, and starts nothing: it does
not replace that slice job, takes no place and is checked no further. The page never uses
one `submission_id` for two different plate configurations. A submission that was refused
(a part missing, no room to wait, the slice service stopping) started no slice job, so its
value is not remembered and may be sent again.

### Settings in phase 2

`overrides` holds the settings that replace values of the process profile, each under
Orca's own name for the setting, with its value as a string written as Orca writes it in a
profile:

```json
{"sparse_infill_density": "20%", "wall_loops": "3", "enable_support": "1", "support_type": "tree(auto)", "brim_type": "auto_brim"}
```

The settings that may appear are exactly those of the [table of settings](settings-table.md)
the slice service supplies, and each value is checked against its entry there before Orca
runs:

- a **choice** must be one of the entry's values (an on-and-off setting is `"0"` or `"1"`);
- a **number** must be of the entry's form (a whole number, a decimal, a percentage written
  with its sign, or either of the last two where the entry allows both) and within the
  entry's least and greatest values, where it has them;
- a **text** must be no longer than the entry's greatest length;
- a setting that Orca keeps as one value for each extruder variant takes one value here,
  and the slice service writes it for every variant.

A setting the table does not hold is refused: a programmatic setting (one that runs a
program, names a file on the server, or holds custom G-code), a setting not offered (the four
text settings `notes`, `extra_solid_infills`, `sparse_infill_rotate_template` and
`solid_infill_rotate_template` among them, [the table of settings](settings-table.md#how-it-is-made)),
a setting of the filament or printer profile, a misspelled name. A refused setting, or a
value that does not fit, refuses the plate configuration with `slice.bad_overrides`, whose
sentence names the setting and whose `detail` says why; for a setting the table does not hold
the sentence is "The setting ... cannot be changed here." and the reason is in the `detail`
only ([Every code and its kind](error-report.md#every-code-and-its-kind)). Only the process
profile's values are replaced through `overrides`; the filament profile's are replaced
through `filament_overrides` ([The nozzle's flow and the filament's changes](#the-nozzles-flow-and-the-filaments-changes)),
and the printer profile's never are.

The wizard checks a value the user types against the same entry before it sends it, so the
two checks must agree. [examples/settings-at-bounds.json](examples/settings-at-bounds.json),
written by `scripts/make_settings_bounds.py` from the slice service's real table, holds that:
for every setting of the table, each choice and one value that is none, and for a number its
least and greatest values and one past each (or 1 where it has neither) and one text of the
wrong form, each with the value Orca is given, or `null` when the rules above refuse it. The
verdicts are the script's own, from these rules. The slice service's suite holds its check
to every one, sending the value, or the text when the value is `null`; the wizard's suite
holds what it takes from each text to the same value. `--check` fails when the file is not
what the script writes from the table as it is.

**Supports are on** when `overrides` sets `enable_support` to `"1"`, or when it does not set
it and the process profile's own value is `"1"`. That question decides the supports factor of
the estimates, as built, and with the next one the spacing.

<a id="a-raft"></a>**The plate has a raft** when `raft_layers`, read in the same way, is above
0. Orca then lays the raft under every instance and draws no brim, whatever `brim_type` says.
Both placement checks know two things of it:

- **The spacing.** With supports off, a raft asks for `SPACING_RAFT_MM` between instances
  ([The spacing rule: shadows](#the-spacing-rule-shadows)); supports ask for more, and with both
  on the supports' distance holds.
- **The height.** A raft lifts every instance by the **raft lift**, in mm:

  `initial_layer_print_height + (raft_layers - 1) x max(layer_height, 0.75 x the nozzle's diameter) + gap`

  where `gap` is `raft_contact_distance`, or 0 when `support_top_z_distance` is 0. Each value is
  the override's, else the process profile's, else Orca's own default (0.2, 0.2, 0.1 and 0.2 mm
  for the first layer, the layer height, the raft's gap and the supports'). An instance may be as
  tall as the printer's printable height less the raft lift.

With settings of one part, both questions, and each value the raft lift is worked out from, are asked for each
part: of its own `overrides`, else of the plate's, else of the process profile
([The settings of one part](#the-settings-of-one-part)).

Other settings that make an instance need more room (a wide brim, a raft widened by
`raft_first_layer_expansion` or `raft_expansion`, printing one object at a time) are not known
to the placement check.

The four quick changes of the wizard's Settings step are ordinary settings in this form:
Infill is `sparse_infill_density`, Walls is `wall_loops`, Supports is `enable_support`
(with `support_type` `tree(auto)` when on) and Bed adhesion is `brim_type`, or for its entry
Raft `raft_layers` with the values a raft needs, which the wizard works out for the plate's own
nozzle and profile ([Bed adhesion](../wizard/README-details.md#bed-adhesion)).
[examples/raft-after-a-change-of-nozzle.json](examples/raft-after-a-change-of-nozzle.json) gives
what Raft writes over Structural on the H2S's 0.6 mm nozzle, and once the nozzle is changed to the
0.8 mm one; the wizard's suite holds the wizard to it and the slice service's real-Orca suite slices it.

### The settings of one part

A part of `parts` may carry `overrides` of its own, in the form of the plate configuration's:

```json
"bracket": {"name": "Bracket", "sha256": "…", "units": "mm", "overrides": {"wall_loops": "5", "enable_support": "1"}}
```

- **What they do.** Every instance of the part is sliced with them. They stand over the plate configuration's
  `overrides`, which stand over the process profile's values; the other parts do not change.
- **What they may hold.** Each name and value is checked as one of the plate's is, and its entry in the
  [table of settings](settings-table.md) must have `for_one_part` `true`. Orca slices a plate that gives an
  object one of the others, and ignores the value without a word, so such a setting is refused.
- **A refusal** is `slice.bad_overrides`, whose sentence names the part and the setting, with the part's name
  in `where.part`. A value that is not an object is refused the same way.
- **The placement** asks each part whether it has supports and how far its raft lifts it. Between two
  instances the larger of the two spacings holds, and only an instance on a raft loses the raft lift from
  its height. Whether a part fits the printer at all (`slice.part_too_large`) is asked with its own raft lift.
- **The estimates** use the supports factor when any instance has supports.
- **The sliced file's summary** stays the plate's: Orca gives time and filament for the whole plate only, and
  the settings kept in the sliced file are the plate's.

A plate configuration in which no part carries `overrides` gives Orca the same files, to the byte, as one
of before the field. A slice service of before it refuses the field as unknown
(`slice.bad_plate_configuration`), so the slice service is deployed before a caller sends it.
[examples/plate-configuration-part-settings.json](examples/plate-configuration-part-settings.json) is such a
plate configuration.

### From a profile to a plate configuration

The wizard makes the plate configuration from the group's [configuration](configuration.md)
and the user's work:

| Field | From |
|---|---|
| `plate_id`, `submission_id` | The page, as above |
| `parts` | The plate's parts in the browser's storage: each part's name, hash and units |
| `instances` | The Layout step |
| `printer`, `filament`, `process` | The chosen profile's `printer`, `filament` and `process` |
| `overrides` | The chosen profile's own `overrides`, then the user's changes on top: a setting the user changed takes the user's value, and a change the user put back to the profile's value is left out |
| `local_time` | The browser's clock |

So the slice service never sees the configuration, and a group's own names for its
filaments and profiles never reach it.

### Parts missing from the part store

When a plate configuration names parts that the part store does not hold under the
request's user key (they were never uploaded, were removed as least recently used, passed
two hours unused, or the slice service has restarted), the slice service refuses it with
one [error report](error-report.md) that lists every missing part, and starts nothing:

| Field of the error report | Value |
|---|---|
| `code` | `slice.part_missing` |
| `where` | `stage` `checking`, and `missing_parts`: one object for each missing part, in the order of the plate configuration's `parts` (see below) |
| `action` | `refresh_parts` |
| `retryable` | `false`: the same plate configuration succeeds only after those parts are uploaded |
| `detail` | Each missing part's hash and units, for the log |

Each object of `missing_parts` has three fields: `key`, the part's key in the plate
configuration; `sha256`, its hash; and `units`, its units label. The page uploads each of
those parts again from the browser's storage, with its units, and submits the plate
configuration again with the same `submission_id`. The user sees nothing of it; its
`message` and `remedy` exist for the log and for a page that cannot upload the parts
again. See [examples/error-report-parts-missing.json](examples/error-report-parts-missing.json).

An instance whose `ref` names no key of `parts` is a fault of the page, and keeps the
code as built (`slice.part_missing`, with no `missing_parts`).

### Limits in phase 2

The limits of [Limits](#limits) stand, with these changes:

| Limit | Value | Meaning |
|---|---|---|
| `MAX_PLATE_CONFIGURATION_BYTES` | 1,048,576 (1 MB; accepted by the owner on Wed 2026-12-02) | The whole plate configuration, all its settings included. It bounds what one submission can make the slice service read. A larger one is refused (`slice.bad_plate_configuration`) before it is read. |

From phase 3, `PLATE_SLICE_TIMEOUT_S` becomes a setting of the slice service rather than a
figure fixed in the code.

### Checks in phase 2

The order of [Checks](#checks) stands, with step 4 changed: every instance's `ref` names a
key of `parts`, and every part is in the part store under the user key, its `sha256` and
its `units` (`slice.part_missing`, listing every missing part at once, as above); each part
then fits the plate's printer in some orientation (`slice.part_too_large`). The other
checks on a part (whether it can be read, is binary, is too detailed, too small or
encloses nothing) have run when it was uploaded, judged on its true size in its units, and
are not repeated. Step 1 also refuses a plate configuration without `plate_id`,
`submission_id`, or a part's `sha256` or `units`, or with one that breaks its form, and an
instance with both or neither of `orientation` and `rotation`, or with a `rotation` that is
not a unit quaternion ([An instance in phase 2](#an-instance-in-phase-2))
(`slice.bad_plate_configuration`); step 5 places each instance by its orientation or its
rotation; step 3 checks the settings as above, the plate's and then each part's
(`slice.bad_overrides`). A repeat of a remembered submission is answered before step 1.

### Old and new versions together

From phase 3 the front server and the slice service are deployed apart, and each one's
previous version must work against the other's new one. So a field added to the plate
configuration after phase 2 is optional, with a meaning when it is left out that the
previous front server's plate configurations keep; and a field is never removed or given
a new meaning while a previous front server may still send it.

### Example in phase 2

See [examples/plate-configuration-phase-2.json](examples/plate-configuration-phase-2.json),
the plate of [Example](#example) as phase 2 sends it: the same parts, named by the hashes
of [examples/parts/bracket.stl](examples/parts/bracket.stl) and
[examples/parts/spacer.stl](examples/parts/spacer.stl) in millimetres, the same profiles,
and the four settings of the built example under Orca's own names, with a fourth instance: a
bracket laid on the face of its convex hull across the L's open corner, by a `rotation`.

### The spacing rule: shadows

Both placement checks, the slice service's and the wizard's, measure the spacing rule as
this section says.

Two instances are **too close** when the distance between their shadows is less than
`SPACING_SUPPORTS_MM` (12 mm) with supports on, `SPACING_RAFT_MM` (8 mm) with supports off and a
raft, or `SPACING_MM` (5 mm) with neither
([Settings in phase 2](#settings-in-phase-2) says when supports are on and when the plate has a
raft).

**An instance's shadow** is its part's true outline seen from above, as the instance lies and
is turned on the plate: the union of all the part's triangles projected straight down onto the
plate. Each triangle of the part's STL is placed by the one transform of
[Coordinates](#coordinates) (`p_plate = Rz(angle) M p_part + t`, after the units' scale) and
projected by dropping z; its projection is the closed convex hull of its three projected
corners, which is a triangle, or a segment or a point for a triangle seen edge on, and counts
as such. A hole through the part stays a hole in its shadow, so a part can stand in a ring's
hole. An overhang counts as far as it reaches, though nothing of it touches the plate: the
shadow is the whole part's at every height, not its first layer's.

**The distance between two instances** is the least distance between their shadows: the
least, over every pair of a projected triangle of one instance and a projected triangle of
the other, of the Euclidean distance between the two closed figures in the plane, which is 0
when they touch or overlap. That is what is measured. How it is computed is each component's
own (an outline made once for each part and turn, a spatial index, the footprints' distance
as a first bound), as long as the result keeps within the tolerance below.

**The tolerance.** Each check's computed distance is within 0.005 mm of the distance as
defined above, whatever it simplifies (an outline whose points are kept to 0.001 mm,
arithmetic in single precision); a pair is too close when the computed distance is less than
the figure, the slice service deciding with a tolerance of 1e-6 mm (too close when the
distance is at most the figure less 1e-6 mm, so the two ways of saying it differ only at
exactly that distance). So the two checks give the
same answer on every pair whose distance is 0.005 mm or more from the figure. The shared
plates below keep every deciding distance 0.01 mm from its figure, twice that. Nearer a
figure than 0.005 mm the two checks may differ, and the slice service's answer is the one that
holds.

**A bound on the work.** A check may bound the work it spends measuring shadows: the pairs
of outline pieces it compares, the outline pieces it makes, and the outlines and points it
places for its pairs. Past such a bound, a pair whose footprints are closer than the figure
and that the check has not yet found to keep the spacing is decided by its footprints: too
close. A plate so decided is refused as too close though its shadows may keep the spacing;
the bounds are set far above any real plate. The slice service bounds its work so
([its details](../slice/README-details.md)); the wizard's check, which measures in its worker
and never holds the page, need not.

**The figures.** 5 mm and 12 mm, measured on shadows. They were measured with the real Orca
2.4.2 on nested parts on Wed 2026-12-02
([the record of the measurement](../docs/orchestration/phase-2-feedback/records/measure-nesting.md)).
With supports off, Orca sliced every nested plate it was given, down to 1 mm between real
parts and 0.5 mm between test parts, and refused none, so 5 mm holds with room to spare. With
supports on, Orca's supports stand under every overhang and spread at the plate, so the whole
part's shadow is the measure: 12 mm between shadows kept every support clear of the other
part, of its shadow and of its supports, while at 8.5 mm the supports of two nested
instances crossed on the first layer. Orca warns that nested instances are "too close to
others" even on plates it slices well; that warning is not a refusal and the rule does not
follow it.

**The other rules keep their measures.** The margin rule (every footprint at least
`MARGIN_MM` inside the printable area) keeps the footprint, the convex hull: the printable
area is convex, and a shape lies inside a convex area exactly when its convex hull does, so
hull and shadow give the same answer there. The height rule keeps the turned part's height.
An instance's centre stays the centre of its turned bounding box. A layout made by keeping
footprints `SPACING` apart, as the wizard's Arrange does, passes the rule, since a shadow
lies inside its footprint and two footprints a distance apart hold shadows at least as far
apart.

### Shared plates for the placement checks

The wizard's placement check and the slice service's are kept in agreement by one set of
plates, run by both components' tests
([Shared plates for the two placement checks](../slice/README.md#shared-plates-for-the-two-placement-checks)).
A change to a rule or a figure changes the set and both components' tests in one commit.

**Where.** `contracts/examples/placement/`, one JSON file for each plate, named for what it
tries (`margin-pass.json`, `margin-fail.json` and so on). The parts are those of
`contracts/examples/parts/`, named by the hashes of their files: the bracket and the spacer;
three posts written for the set, `post-338.stl`, `post-340.stl` and `post-341.stl`, boxes of
10 by 10 mm and 338.5, 340 and 341 mm tall (12 triangles each); and three parts written for the plates of
nested parts: `corner.stl`, an L seen from above, 60 by 60 mm with arms 10 mm wide, 10 mm
tall (20 triangles); `ring.stl`, a frame 80 by 70 mm round a hole of 60 by 50 mm, 10 mm tall
(32 triangles); and `ledge.stl`, a block 20 mm wide, 30 mm deep and 30 mm tall with a shelf
along its top that overhangs it by 20 mm on one side, so that its shadow is 40 by 30 mm and
its first layer 20 by 30 mm (20 triangles).

**A plate's file:**

```json
{
  "description": "Two brackets 4.99 mm apart with supports off",
  "plate_configuration": { "...": "a phase 2 plate configuration, every field" },
  "expected": {"code": "slice.placement_too_close", "instance": "Bracket #1", "other_instance": "Bracket #2"}
}
```

`plate_configuration` is a whole phase 2 plate configuration over the default set of
profiles (a Bambu Lab H2S, x from 0 to 340 mm, y from 0 to 320 mm, 340 mm tall), or over the
profiles it names, so that
the slice service can take it as it is once its parts are uploaded. `expected` is either
`{"accepted": true}` or the error report's `code` with the `instance` and, for a rule about
two instances, the `other_instance` its `where` names (for the first problem, in the order of
the checks).

**The plates.** For each rule one plate just passes and one just fails, each 0.01 mm from the
rule's figure:

| Rule | Passes | Fails |
|---|---|---|
| The 3 mm margin | A bracket whose footprint is 3.01 mm inside the printable area's edge | The same at 2.99 mm |
| The area a printer keeps clear | On a Bambu Lab P1S, a spacer 3.01 mm from the corner it keeps clear, diagonally out from that corner's own corner | The same at 2.99 mm |
| The printable height | `post-340.stl` standing up | `post-341.stl` standing up; the same post laid down passes, which a third plate shows |
| The printable height on a raft | `post-338.stl` standing on a raft that lifts it 1.50 mm, to exactly 340 mm | The same on a raft that lifts it 1.51 mm |
| 5 mm apart, supports off | Two brackets 5.01 mm apart | 4.99 mm apart |
| 8 mm apart, supports off and a raft | Two brackets 8.01 mm apart, `raft_layers` `"3"` | 7.99 mm apart |
| 12 mm apart, supports on | Two brackets 12.01 mm apart, `enable_support` `"1"` | 11.99 mm apart |
| Supports on one part | A bracket with no supports and a spacer with them by its own settings, 12.01 mm apart | 11.99 mm apart |
| A raft on one part | A post of 340 mm with no raft 8.01 mm from a spacer with one by its own settings, which takes no height from the post | 7.99 mm apart |
| A turned instance | A bracket at `angle` 37, 5.01 mm from another at the closest point of their outlines | The same at 4.99 mm |
| A rotation | The bracket laid on its hull face by `rotation` and at `angle` 15, 5.01 mm from a spacer | The same at 4.99 mm |
| Nested parts, supports off | Two corners, the second moved diagonally into the first's hollow, their footprints overlapping and their shadows 5.01 mm apart | 4.99 mm apart |
| Nested parts, supports on | The same with `enable_support` `"1"`, their shadows 12.01 mm apart | 11.99 mm apart |
| A part in a ring's hole | A spacer in the ring's hole, 5.01 mm from the hole's nearest side (14.99 mm from the far side, 10 mm above and below) | The same at 4.99 mm (15.01 mm from the far side) |
| An overhang | Two ledges turned so that their shelves overhang towards each other (the second at `angle` 180), their shadows 5.01 mm apart and their first layers 45.01 mm apart | Shadows 4.99 mm apart, first layers 44.99 mm |

The verdicts follow [The spacing rule: shadows](#the-spacing-rule-shadows): each passing plate
of nested parts or of the ring would fail if the footprints were measured, since they overlap;
the failing overhang plate would pass if the first layers were.

**The files.** Thirty-one plates, run by both components. Twenty-three are of parts standing
apart: `margin-pass.json`, `margin-fail.json`, `keep-clear-pass.json`, `keep-clear-fail.json`,
`part-supports-pass.json`, `part-supports-fail.json`, `part-raft-pass.json`, `part-raft-fail.json`,
`height-pass.json`, `height-fail.json`, `height-laid-down-pass.json` (`post-341.stl` with
`orientation` `+x` at `angle` 30), `height-raft-pass.json`, `height-raft-fail.json`,
`spacing-pass.json`, `spacing-fail.json`, `spacing-raft-pass.json`, `spacing-raft-fail.json`,
`spacing-supports-pass.json`, `spacing-supports-fail.json`, `angle-pass.json`,
`angle-fail.json`, `rotation-pass.json` and `rotation-fail.json`; each of them gives the same
answer whether the spacing is measured on footprints or on shadows. Eight are of nested parts,
which pass only when the spacing is measured on shadows: `nested-pass.json`,
`nested-fail.json`, `nested-supports-pass.json`, `nested-supports-fail.json`,
`ring-pass.json`, `ring-fail.json`, `overhang-pass.json` and `overhang-fail.json`, whose
instances are `Corner #1` and `Corner #2`, `Ring #1` and `Spacer #1`, and `Ledge #1` and
`Ledge #2`, all at `orientation` `+z`. Each names no `printer`,
`filament` or `process`, so it is over the default set, but for the two `keep-clear` plates,
which name a P1S (x and y from 0 to 256 mm, its `keep_clear` the corner from 0 to 18 mm in x
and 0 to 28 mm in y) with profiles that fit it; only the spacer of the four `part-` plates carries
`overrides` of its own; and its `overrides` holds only
`enable_support`, `"0"` or `"1"`, so that whether supports are on never depends on the process
profile; the raft plates add `raft_layers` `"3"`, and the height ones of them every other value
the raft lift is worked out from, so that it depends on the profile in nothing but the 0.6 mm
nozzle. Its `plate_id` and `submission_id` are fixed UUIDs, different on every plate. The
posts' parts are named `Post-338`, `Post-340` and `Post-341`; `spacer.stl` is a box of 40 by 30
by 10 mm. The height plates are 0 mm (`post-340.stl`, and `post-338.stl` on its raft, exactly
the printable height, passing) and 1 mm (`post-341.stl`, failing) from their figure, as the
table says; every other plate is 0.01 mm from its figure. The rotation plates' `rotation` is the one of
[examples/plate-configuration-phase-2.json](examples/plate-configuration-phase-2.json)
followed by 30 degrees about the vertical, which lays the same hull face on the plate; it is
not its own inverse on the bracket's footprint, so a check that turns by the transposed
matrix, or applies the `angle` before the rotation, gets another answer on one of the two
plates. The slice service's
[details](../slice/README-details.md#shared-plates-for-the-placement-checks) say how its
twenty-three plates are written and tested.

**Agreement.** On every plate of the set both checks give exactly the expected answer. The
slice service decides each rule with a tolerance of 1e-6 mm, and a spacing within the
tolerance of [The spacing rule: shadows](#the-spacing-rule-shadows); the set keeps every
distance 0.01 mm from its figure, so a check that computes in single precision, as a browser's
drawing may, still agrees. Closer to a figure than that the two checks may differ, and the
slice service's answer is the one that holds.

**Who writes it.** The twenty-three plates of parts standing apart and the posts are written by
the slice service's `slice/scripts/make_placement_parts.py`
([the slice service's details](../slice/README-details.md#shared-plates-for-the-placement-checks)).
The eight plates of nested parts and their three parts are written by
`contracts/scripts/make_nesting_plates.py`, which needs only Python 3 and computes every
distance from this contract's definitions with geometry of its own, never a component's code.
Run with `--check`, it compares its files with its output byte for byte and measures every
plate of the folder accepted or refused for the spacing on shadows, the slice service's
included: each must give its `expected`, its
deciding spacing 0.01 mm from the figure. Each component's suite runs every plate of the
folder.

## Fields

*The form before phase 2, which the slice service no longer reads: it reads
[Fields in phase 2](#fields-in-phase-2). Kept for the example of [Example](#example), which
the sliced file's example was made from.*

| Field | Type | Required | Meaning |
|---|---|---|---|
| `parts` | object | yes | The parts, each under a key of its own (see Part). Only parts an instance names are read. |
| `instances` | array | yes | The instances on the plate, at least one and at most `MAX_INSTANCES`, using at most `MAX_PARTS` different parts (see Instance). |
| `printer` | string | no | The printer profile's name, from the catalog. Left out: the default set (see Profiles). |
| `filament` | string | with `printer` | The filament profile's name, from the catalog, fitting the printer. |
| `process` | string | with `printer` | The process profile's name, from the catalog, fitting the printer. |
| `overrides` | object | no | Settings that replace the process profile's (see Overrides). |
| `local_time` | string | no | The caller's local time as `YYYYMMDD-HHMM`, used in the sliced file's name. Anything else, or left out: the slice service's UTC time. |

A field not listed here, in the plate configuration, a part or an instance, refuses the
plate configuration (`slice.bad_plate_configuration`), so a misspelled `overrides` is never
silently ignored. A `printer`, `filament` or `process` name over 200 characters
(`MAX_PROFILE_NAME_CHARS`) refuses it too: no profile name is that long.

### Part

*The form before phase 2, which the slice service no longer reads: `stl` gave way to
`sha256` and `units`, see [A part in phase 2](#a-part-in-phase-2).*

The key of a part is 1 to 64 letters, digits, `-` or `_`.

| Field | Type | Required | Meaning |
|---|---|---|---|
| `name` | string | yes | The part's name, not empty, of at most 200 characters (`MAX_PART_NAME_CHARS`; a longer one refuses the plate configuration, `slice.bad_plate_configuration`). It names the part's instances (see Instance) and the sliced file. |
| `stl` | string | yes | The part's binary STL file, in millimetres: the name of a file sent with the plate configuration, of at most 1,024 characters, with no NUL character and no piece between slashes over 255 bytes. Nothing outside the files sent with it is read. All the instances of a part share its one file. |

### Instance

*Built, with `rotation` standing in place of `orientation` when it is given: see
[An instance in phase 2](#an-instance-in-phase-2).*

| Field | Type | Required | Meaning |
|---|---|---|---|
| `ref` | string | yes | The key of the part this is an instance of. |
| `orientation` | string | yes | Which axis of the part points up: one of `+z`, `-z`, `+x`, `-x`, `+y`, `-y` (see Coordinates). |
| `angle` | integer | yes | Whole degrees, 0 to 359, that the instance turns counterclockwise seen from above. |
| `x` | number | yes | Where the centre of the instance's footprint goes on the plate, in millimetres. |
| `y` | number | yes | The same, along the plate's other axis. |

Each instance is named `<part name> #<n>`, the part name reduced to letters, digits, `-`
and `_` (every other character becomes `_`, at most 40 characters, `part` when nothing is
left), and `n` counting instances of the same reduced name from 1 in the order of
`instances`. Two different parts both named `Bracket` give `Bracket #1` and `Bracket #2`.
The printer shows these names in its list of objects to skip.

## Coordinates

*Built, with the part's STL in its units, scaled to millimetres first (see
[A part in phase 2](#a-part-in-phase-2)), and step 1 using a general rotation in place of
the six orientations when an instance gives one (see
[An instance in phase 2](#an-instance-in-phase-2)).*

**The part.** The STL's own coordinates, in millimetres, with any origin. The slice service
never moves the part's mesh itself; it only places instances of it.

**The plate.** Millimetres, z up, x and y as in the printer profile's `printable_area`
(the usable area of the printer type and nozzle, [The nozzle's flow and the filament's changes](#the-nozzles-flow-and-the-filaments-changes)).
The printable height is the profile's `printable_height` (that of the printer type and nozzle).

**An instance** is placed in three steps:

1. **Orientation.** The part is turned so that the named axis of the part points up:
   `+z` is the part as modelled, `-z` upside down, `+x` resting on its -x face, and so on.
   The turn applied to each vertex `v` is `v' = M v` with these row-major matrices:

   | Orientation | M |
   |---|---|
   | `+z` | `((1, 0, 0), (0, 1, 0), (0, 0, 1))` |
   | `-z` | `((1, 0, 0), (0, -1, 0), (0, 0, -1))` |
   | `+x` | `((0, 0, -1), (0, 1, 0), (1, 0, 0))` |
   | `-x` | `((0, 0, 1), (0, 1, 0), (-1, 0, 0))` |
   | `+y` | `((1, 0, 0), (0, 0, -1), (0, 1, 0))` |
   | `-y` | `((1, 0, 0), (0, 0, 1), (0, -1, 0))` |

2. **Footprint.** Seen from above, the turned part's footprint is the convex hull of its
   vertices. Its centre is the centre of the turned part's bounding box in x and y. (The
   spacing rule measures the shadow, not the footprint:
   [The spacing rule: shadows](#the-spacing-rule-shadows).)
3. **Angle and position.** The instance turns by `angle` about the vertical line through
   the footprint's centre, the centre goes to (`x`, `y`), and the instance's lowest point
   goes to z = 0.

As one transform: `p_plate = Rz(angle) M p_part + t`, with
`t = (x, y, 0) - Rz(angle) offset`, where `offset` is the footprint centre and the lowest z
of the turned part.

## Profiles

Profiles are named by Orca Slicer's own names. The catalog of names the slice service
knows, with the printers each filament and process fits, is
[slice/src/penguin_slice/profiles/catalog/index.json](../slice/src/penguin_slice/profiles/catalog/index.json);
from phase 2 the slice service also supplies those names in the
[table of settings](settings-table.md#the-profile-catalogs-names).

- With `printer`: the printer must be in the catalog, and `filament` and `process` must be
  catalog entries that fit it.
- Without `printer`: the default set, a Bambu Lab H2S with the 0.6 mm High Flow nozzle
  (`Bambu Lab H2S 0.6 nozzle`), `Generic PETG @BBL H2S` and
  `0.24mm Balanced Quality @BBL H2S 0.6 nozzle`. `filament` and `process` may then be left
  out or must name those two.

## Overrides

*The form before phase 2, which the slice service no longer reads: it reads every setting of
the table of settings under Orca's own name, see [Settings in phase 2](#settings-in-phase-2).
Kept for the example of [Example](#example), whose four overrides the slice service's tests
send under the Orca names in the table's last column.*

Each override is optional; its value must be one of the listed values, of the listed type.

| Override | Values | Orca setting |
|---|---|---|
| `infill` | 10, 15, 20, 30, 40, 60, 100 | `sparse_infill_density` = `<value>%` |
| `walls` | 2, 3, 4, 6 | `wall_loops` |
| `supports` | `"off"`, `"on"` | `enable_support` 0, or 1 with `support_type` `tree(auto)` |
| `brim` | `"auto"`, `"off"`, `"outer"` | `brim_type` `auto_brim`, `no_brim`, `outer_only` |

## Limits

*Built, with the limit on the whole plate configuration of
[Limits in phase 2](#limits-in-phase-2).*

| Limit | Value | Meaning |
|---|---|---|
| `MAX_INSTANCES` | 150 | Instances on one plate. |
| `MAX_PARTS` | 25 | Different parts the instances on one plate use. It bounds the parts one plate makes the slice service hold, since a plate configuration carries no file and names parts already uploaded; it is not a measured limit. |
| `MAX_PART_TRIANGLES` | 157,284 | Triangles in one part's STL, checked when the part is uploaded, by itself: the most a binary STL can hold within `MAX_PART_BYTES` (84 bytes of header and count, 50 bytes a triangle: 84 + 50 x 157,284 = 7,864,284 bytes). |
| `MAX_PART_BYTES` | 7,864,320 | Bytes in one part's STL, checked when the part is uploaded, by itself: 7.5 x 1,024 x 1,024, which a user reads as "7.5 MB" ([Sizes a user reads](README.md#sizes-a-user-reads)). A binary STL of exactly `MAX_PART_TRIANGLES` triangles is the largest part accepted, 36 bytes under it. |
| `DEFAULT_MAX_PEAK_MB` | 2,000 | The memory Orca may use while it slices the plate, unless the slice service's setting says otherwise (see Memory). |
| `MIN_PART_EXTENT_MM` | 0.1 | A part must be more than this in every direction. |
| `MARGIN_MM` | 3 | Every footprint stays this far inside the printable area. |
| `SPACING_MM` | 5 | The least distance between two instances' shadows, with supports off and no raft ([The spacing rule: shadows](#the-spacing-rule-shadows)). |
| `SPACING_RAFT_MM` | 8 | The least distance between two instances' shadows, with supports off and [a raft](#a-raft): each raft reaches 3.5 mm past its instance, and Orca refuses rafts that meet. |
| `SPACING_SUPPORTS_MM` | 12 | The least distance between two instances' shadows, with supports on: Orca's supports need more room. A user interface that arranges the plate leaves this distance between footprints when supports are on. |
| `PLATE_SLICE_TIMEOUT_S` | 240 | Seconds Orca may take to slice the plate. |

No instance may be taller than the printer's printable height, less the raft lift on a plate
with [a raft](#a-raft). A user's 10 by 10 grid of
small spacers is 100 instances of one part: well inside every limit.

### Memory

No plate configuration is refused for memory before it is sliced, nor for the triangles of
the whole plate: many instances of a detailed part are left to the memory ceiling below. While Orca slices, the
slice service samples the memory of Orca and every process it started, with the kernel's
high-water mark of each; when the peak passes the memory ceiling (the slice service's
setting `PENGUIN_SLICE_MAX_PEAK_MB`, `DEFAULT_MAX_PEAK_MB` when it is not set) it stops
Orca and the slice job fails with `slice.out_of_memory`, the measured peak in the error
report's `detail`. The ceiling protects the server from a slice that keeps growing; it is
not a promise that no delivered slice ever touched it: a slice Orca finishes, with a
valid sliced file, before the next sample has stopped it is delivered even when its peak
passed the ceiling, and the server's log line for it says so. The same code is
reported when the kernel's out-of-memory killer stopped Orca (its count of such kills
rose) or Orca said an allocation failed; any other kill is `slice.orca_killed`.

The slice service also estimates the peak, in MB, as

    (MEMORY_BASE_MB + MEMORY_PER_INSTANCE_MB x instances + MEMORY_PER_CM3_MB x volume in cm3)
      x MEMORY_SUPPORTS_FACTOR when supports are on

with `MEMORY_BASE_MB` = 170, `MEMORY_PER_INSTANCE_MB` = 3, `MEMORY_PER_CM3_MB` = 0.985 and
`MEMORY_SUPPORTS_FACTOR` = 1.4, a part's volume being its mesh's when the mesh is
watertight, else its bounding box's, summed over the instances; supports are on when the
`overrides` set `enable_support` to `"1"`, or do not set it and the process profile's own
`enable_support` is `"1"` ([Settings in phase 2](#settings-in-phase-2)), or when a part on the plate has
them by its own settings. The
estimate is rough (wrong both ways by up to four times on plates outside those it was
fitted to), so it only goes into the slice service's log; it refuses nothing.

## Checks

*Built as [Checks in phase 2](#checks-in-phase-2) changes it: step 4 finds the parts in the
part store, and the checks of a part listed in step 4 below run when it is uploaded.*

The slice service checks a plate configuration in this order and refuses it at the first
failure, before anything reaches Orca, with the [error report](error-report.md) whose code
is shown:

1. the plate configuration, every part and every instance has its fields as above and no
   other (`slice.bad_plate_configuration`);
2. at most `MAX_INSTANCES` instances (`slice.too_many_instances`), using at most
   `MAX_PARTS` different parts (`slice.too_many_parts`);
3. the profiles (`slice.unknown_printer`, `slice.profiles_not_offered`) and the overrides
   (`slice.bad_overrides`);
4. every instance's `ref` names a part whose STL file exists (`slice.part_missing`), and
   that file can be opened, is an STL, not empty, not cut off and with finite coordinates
   (`slice.part_unreadable`), binary (`slice.part_not_binary`), within `MAX_PART_BYTES`
   and `MAX_PART_TRIANGLES` (`slice.part_too_detailed`), over `MIN_PART_EXTENT_MM` in
   every direction (`slice.part_too_small`), a surface that encloses something
   (`slice.part_no_volume`), and able to stand on the chosen printer's plate in some
   orientation (`slice.part_too_large`);
5. the placement: every footprint inside the margin, and, on a printer that keeps an area of
   its plate clear, at least the margin from that area (`keep_clear` in
   [the table of settings](settings-table.md), from the printer profile's `bed_exclude_area`:
   Orca refuses a plate with a part on it) (`slice.placement_off_plate`), no
   instance too tall, on its raft when the plate has one (`slice.placement_too_tall`), no two
   instances' shadows closer than `SPACING_MM`, `SPACING_RAFT_MM` with a raft or
   `SPACING_SUPPORTS_MM` when supports are on (`slice.placement_too_close`, whose report names both instances; [The spacing rule: shadows](#the-spacing-rule-shadows)).

A part that passes but has holes in its surface (or faces laid on top of each other), a
surface facing inwards, or a size that suggests an inch file read as millimetres is
sliced, and carries a warning in the sliced file's summary (`part_warnings`, see
[sliced-file.md](sliced-file.md)).

Orca may still refuse a plate that passes these checks; the slice service's details file,
[Error codes](../slice/README-details.md#error-codes), lists every code.

## Example

*In the form before phase 2, which the slice service refuses as it is; its tests send it
with each part named by the hash of its file and its four overrides under Orca's own names.
For the form the slice service reads, see [Example in phase 2](#example-in-phase-2).*

See [examples/plate-configuration-before-phase-2.json](examples/plate-configuration-before-phase-2.json),
which places two instances of [examples/parts/bracket.stl](examples/parts/bracket.stl) and
one of [examples/parts/spacer.stl](examples/parts/spacer.stl). Each `stl` names one of
those files. [Use](../slice/README-details.md#use), in the slice service's details file,
shows how the phase 2 example is sent with `curl`.

## The nozzle's flow and the filament's changes

`nozzle_flow` and `filament_overrides`
([Fields in phase 2](#fields-in-phase-2)), as [the wider profile catalog](../docs/specs/2026-12-15-wider-profile-catalog-design-details.md#the-plate-configuration)
and [profiles an Onshape group makes for itself](../docs/specs/2026-12-15-group-profiles-design-details.md#the-plate-configuration-contractsplate-configurationmd)
fixed them. Both are optional, with a meaning when left out that a plate configuration of
before keeps ([Old and new versions together](#old-and-new-versions-together)). The example
[examples/plate-configuration-phase-2.json](examples/plate-configuration-phase-2.json) carries
both.

`filament_overrides` holds names of the table of settings' `filament_settings`, each value
fitting its entry, or a name and value a profile of the built-in default holds (G-Flex PETG's
`filament_vendor` `Polymaker`, `filament_id` `PMPE20` and the rest of its 29 values). A
`per_variant` value is written for every variant the filament profile lists.

- **Which printer type and nozzle.** The slice service checks that (`printer`, `nozzle_flow`)
  is a catalog printer type and nozzle (`slice.unknown_printer`), and that the filament
  profile and the process both fit it (`slice.profiles_not_offered`, its `detail` naming which
  and the flow); a `nozzle_flow` that is neither word, or that comes without `printer`, is
  `slice.bad_plate_configuration`. `process` must be Orca print settings of the catalog listing
  the plate's printer profile: no other name reaches Orca.
- **The usable area.** The plate's area and height are those of the printer type and nozzle:
  the main extruder's printable area where Orca gives one, else the printable area (from the
  A1 mini, 180 × 180 × 180 mm, the smallest, to the H2S, 340 × 320 × 340 mm, the largest of the
  catalog).
- **Only the process profile's and the filament profile's values are ever replaced; Orca's
  printer profile's never are.** Checks step 3 also checks `filament_overrides`
  (`slice.bad_filament_overrides`). A name outside `filament_settings` is accepted only with
  the exact value a profile of the built-in default holds for it, from the slice service's own
  copy of the built-in default's values; any other is refused, so no typed text reaches Orca.
- **How the slice service builds the filament.** In the slice job's scratch folder, under a
  file name of its own, the filament profile's flattened catalog form with each
  `filament_overrides` value written over it (a list of the profile's variant count for a
  `per_variant` setting; otherwise the value in the profile's own form, a list of one where it
  holds a list), by a JSON writer, every other field (`name`, `filament_settings_id`,
  `compatible_printers` and `inherits` among them) left as the profile's. Orca slices with that
  file in place of the catalog's.
- **The summary** keeps the catalog filament profile's `filament_profile` and `material`, and
  its `filament_id` too unless a profile of the built-in default sets it (G-Flex PETG's
  `PMPE20`).
- **The slice job's line** carries `nozzle_flow`.

## The build plate

`build_plate` names the build plate to slice for, the removable plate in the printer that parts are
printed on ([the design](../docs/specs/2027-01-01-build-plate-design.md)). It is one of six words, each the
one Orca writes as `bed_type` in the sliced file:

| Word | Name on the screens | The filament settings of its temperature (the first layer's with `_initial_layer` at the end) |
|---|---|---|
| `textured_plate` | Textured PEI | `textured_plate_temp` |
| `hot_plate` | Smooth PEI or High Temp | `hot_plate_temp` |
| `eng_plate` | Engineering | `eng_plate_temp` |
| `cool_plate` | Cool | `cool_plate_temp` |
| `textured_cool_plate` | Textured Cool | `textured_cool_plate_temp` |
| `supertack_plate` | Cool SuperTack | `supertack_plate_temp` |

- **Left out, it is Textured PEI.** The page sends it only for another build plate, so a slice job for
  Textured PEI has the same plate configuration whether or not its page knows of build plates, and
  only when the table of settings lists the word among the printer's `build_plates`.
- **What it changes.** Orca heats the bed to that build plate's temperatures and the printer's start
  G-code corrects the height of the first layer for it.
- **Refused.** Another word, or one without `printer`, is `slice.bad_plate_configuration`. A build plate
  the printer does not take, or that the filament does not support, is
  `slice.profiles_not_offered`, its sentence and its remedy naming the build plate. A filament supports a build plate when its profile with
  `filament_overrides` on top states both temperatures and neither is 0; for Textured PEI it is enough
  that neither is 0.
- **The summary** says which build plate the file is for ([the sliced file](sliced-file.md#summary)).

The codes `slice.bad_filament_overrides` and `slice.unknown_filament` are in
[Every code and its kind](error-report.md#every-code-and-its-kind).
