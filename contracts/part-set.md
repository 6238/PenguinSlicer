# Part set

A **part set** is the parts to print, as they are handed to the
[wizard](../wizard/README.md#the-parts-step): each part's name, how many of it to print,
its units and its file. Three things make part sets:

- **a file upload,** in phase 2: the wizard itself makes a part set from the STL files the
  user drops on, or chooses in, the upload area of the Parts step;
- **the Onshape integration,** from phase 4: a part the user clicks in Onshape is exported
  and handed to the wizard as a part set, with the Onshape document's units;
- **the plate engine,** which runs the wizard's code for Claude: it makes a part set from a design file
  that Claude sent, writing each part's STL itself
  ([the design](../docs/specs/2027-01-01-claude-prints-design.md#how-a-design-arrives)).

The wizard adds each part of a part set to the plate, uploads it once to be checked (the
part, with its units, passes through the front server to the slice service's part store)
and keeps it in the browser's storage. From there on the part is named by the SHA-256 hash
of its bytes, with its units ([the plate configuration](plate-configuration.md#a-part-in-phase-2)).
The part set itself is not kept: it is the handing over, not a record.

The Onshape integration's browser half makes its part sets inside the browser, each of one
part with quantity 1, from the front server's answer to a pick: the STL's bytes, with the
part's name and units beside them
([the Onshape integration and the front server](onshape-front-server.md#post-apionshapeparts--a-pick-into-a-part)).

## Fields

| Field | Type | Required | Meaning |
|---|---|---|---|
| `format` | integer | yes | The number of the part set's format. This file describes format `1`. |
| `source` | string | yes | What made the part set: `"file"` for a file upload, `"onshape"` for the Onshape integration. The plate engine gives `"file"` too. |
| `parts` | array | yes | The parts, at least one (see Part), in the order they are to appear in the Parts step's list. |

### Part

| Field | Type | Required | Meaning |
|---|---|---|---|
| `name` | string | yes | The part's name, as the Parts step shows it and as it names the part's instances and the sliced file. 1 to 200 characters (the plate configuration's limit on a part's name). For a file upload, the file's name less a final `.stl` in any case (`Gusset Plate.STL` gives `Gusset Plate`), cut to 200 characters, and `part` when nothing is left; for a part from Onshape, the part's name in Onshape; for a part of a 3MF from Claude, its object's name. |
| `quantity` | integer | yes | How many instances of the part to print, 1 to 150 (the plate's limit on instances). A file upload gives 1 for each file, and a 3MF from Claude as many as it places. |
| `units` | string | yes | The units the part's coordinates are in: `"in"` for inches, `"mm"` for millimetres. For a file upload, the setting of the switch beside the upload area when the file was added, which starts at the configuration's `upload_units` ([the configuration](configuration.md)); for a part from Onshape, the units of the Part Studio or Assembly it was picked in; for a part of a 3MF from Claude always `"mm"`, which the plate engine worked out. |
| `stl_bytes` | bytes | yes | The part's file, a binary STL, exactly as it was read or exported. |

Inside the browser a part set is an object with these fields and `stl_bytes` holds the
bytes themselves (an `ArrayBuffer`). No part set crosses a network. Written as JSON, as an
example is, `stl_bytes` is the bytes in base64 (RFC 4648, with padding, no line breaks);
[examples/part-set.json](examples/part-set.json) is that form.

## Rules

- **Binary STL only.** A part's bytes are a binary STL file: an 80-byte header, a count of
  triangles, and 50 bytes for each triangle. The Onshape integration exports binary STL
  and nothing else. A file upload puts a file's bytes into the part set unchanged, whatever
  they are; the slice service's checks on arrival refuse a text STL, or a file that is not
  an STL at all, with their own sentences, and the part is not added
  ([A part that cannot be used](../wizard/README.md#a-part-that-cannot-be-used)).
- **Never changed.** Nothing that makes, passes or keeps a part set changes a part's bytes:
  not to scale it, not to move its origin, not to mend it. Its units travel beside it as a
  label, and only the slice service applies the scale
  ([Units](../slice/README.md#units)). The hash by which the part is known is therefore the
  hash of the bytes the user chose.
- **At most 7.5 MB a part.** A part's bytes are at most 7,864,320 bytes (7.5 x 1,024 x 1,024,
  read "7.5 MB" by [the rule for sizes](README.md#sizes-a-user-reads)), and a binary STL of
  157,284 triangles, the most a part may have, is the largest that fits (the plate
  configuration's [limits](plate-configuration.md#limits)). The wizard checks the size before uploading
  and does not add a larger part. The Onshape integration refuses a part whose export
  passes that size, and does not export it again more coarsely
  ([Known future work](../docs/plans/penguin-slicer-plan.md#known-future-work)).
- **One part, one row.** The wizard knows a part by its hash and its units together. A part
  of a part set whose hash and units are those of a part already on the plate raises that
  part's quantity by the part set's `quantity` and adds no row; the same bytes under other
  units are another part. This is what makes four clicks on one part in Onshape a part
  with quantity 4.
- **At most 25 different parts on a plate.** A part set's part that would be the plate's
  twenty-sixth is not added, and the wizard says so
  ([The limits on a plate](../wizard/README.md#the-limits-on-a-plate)).

## Example

See [examples/part-set.json](examples/part-set.json): a file upload of one part, the
example [spacer](examples/parts/spacer.stl), read in millimetres.
