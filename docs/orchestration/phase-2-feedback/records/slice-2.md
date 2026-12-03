# Record of batch "slice-2": the spacing rule between shadows in the slice service

Built on Wed 12-02, finished Wed 12-02 17:58 PT, on the branch `feedback/slice` in the
worktree `.worktrees/fb-slice`, from [the owner's feedback](../../../phase-2-review-feedback.md),
item 14 (the slice service's half), against
[The spacing rule: shadows](../../../../contracts/plate-configuration.md#the-spacing-rule-shadows)
as [the batch "contracts"](contracts.md) left it and [the measurement of nested parts](measure-nesting.md).
Every change is in `slice/`, but this record.

## What was built

- **The check measures shadows.** `plate.check_placement` decides the spacing rule between
  instances' shadows, the union of each placed part's triangles projected onto the plate,
  as the contract defines it, in three steps: the footprints' distance first (a spatial
  index of the footprints gives every pair within the spacing; every other pair passes), then
  the two outlines' distance, then, for footprints that meet and outlines that stay apart,
  whether a piece of one outline lies inside the other's shadow. The outline is taken from
  the mesh's edges (`slice/src/penguin_slice/shadow.py`): every edge but one whose two
  triangles lie on its two sides, so the shadow's boundary lies on the outline and the
  outline in the shadow. The margin and height rules keep the footprint and the height. The
  refusal still names both instances (`slice.placement_too_close`, `where` with `instance`
  and `other_instance`), with the same sentences.
- **Shared plates.** `slice/tests/test_placement_plates.py` runs all 21 plates through the
  HTTP interface, holds the eight new plates and their three parts to
  `contracts/scripts/make_nesting_plates.py` byte for byte, runs that script's own check of
  every plate on shadows, measures each deciding distance from the code's shadows (each
  0.01 mm from its figure), and shows that the nested and ring plates that pass meet as
  footprints and that the failing overhang plate's first layers are 44.99 mm apart.
- **The real Orca.** `slice/tests_orca/test_nested_plates.py` slices the four nested
  plates that pass (`nested-pass`, `nested-supports-pass`, `ring-pass`, `overhang-pass`) and
  two real Elevator Block Tops nested like bricks 12.01 mm apart with supports on; all slice.
  11.99 mm apart the bricked Tops are refused before Orca runs.
- **Speed.** Measured with `slice/trials/nesting/measure_placement_check.py`, `POST /slices`
  alone, on an aarch64 Linux machine with 8 CPUs shared with other agents (load 2 to 3),
  three runs each, Wed 12-02 17:21 to 17:26 PT, before (commit `584c026`) and after:
  - the heaviest plates of real parts the repository has (mixed, four-each-a and -b with
    supports, twelve Bottom Inners, 150 pulleys, two Tops bricked): 0.001 to 0.023 s after,
    0.001 to 0.42 s before (150 pulleys went from 0.41 s to 0.01 s);
  - made-up worst cases, dense corners of exactly 157,284 triangles (an L 24 mm square, its
    outline in 39,321 points): 150 nested in chains 1.15 to 1.29 s; the same over 25
    different parts 3.29 to 3.88 s; 150 on one spot (refused) 0.38 to 0.40 s; 150 nested,
    each laid by a rotation of its own, 6.28 to 6.87 s, against 6.52 to 6.55 s before (then
    refused at its first pair, the time all footprints).
  The guide's figure for accepting the largest plate was up to 5.8 s, given as a measurement,
  not a target; every plate stays under it but the one of 150 rotations.
- **Documents.** The guide's account of footprints and shadows, how the shadow is measured,
  Arrange (the wizard's) still packing footprints and never nesting, Orca's warning "too
  close to others" on nested plates that print well, the 21 shared plates, the nested
  measurements behind 5 and 12 mm, and the check's time; the details file's new
  [Shadows](../../../../slice/README-details.md#shadows) with every name, figure and test,
  "Spacing" with the nested measurement, the cost table, the error code's row and the
  module table.

## Decisions made

1. **The shadow is never built as a polygon.** The union of a part's 157,284 triangles took
   GEOS 2 to 5 s for one turn; the rule needs only the outline (for the distance) and one
   point of each piece of it (for one shadow inside another), both from the mesh's edges,
   about 22 ms a turn.
2. **An edge is left out only when it is certainly inside**: exactly two triangles, their
   third corners on opposite sides by more than 1e-9 mm² of doubled area. Keeping an edge too
   many is always safe (it lies in the shadow); an edge of three triangles or more is kept
   even when two of them are on opposite sides.
3. **One inside the other is asked only when it can be**: the footprints meet, the outlines
   stay apart, and an anchor lies more than the spacing less 0.01 mm inside the other's
   footprint (the 0.01 mm for footprints kept to 0.001 mm). Each piece's anchor is its
   rightmost corner in the turned part's frame, on the edge of its footprint, which another
   shadow seldom reaches far inside; the triangles are then read again from the part store
   and each turn projected once.
4. **A sure answer without measuring**: an end of each outline in one square of a grid of
   side spacing / sqrt(2) means the two are within the spacing. It makes 150 instances on one
   spot cost 0.4 s rather than a minute.
5. **Memory kept near the old peak**: each part's outline per turn is kept once, in single
   precision about the footprint's centre (a few hundred-thousandths of a millimetre), and an
   instance's outline is placed when asked for; meshes are dropped once the outlines are made.
   Peaks after: 142 MB for 150 dense corners (139 before), 345 MB with 25 parts (321 before,
   mostly the uploads), 217 MB for 150 rotations (151 before).
6. **The hull is found from its candidates** (the points outside the quadrilateral of the
   four extreme points, and the four; a point within a nanometre of its sides dropped), which
   made the 150 footprints of 150 rotations about seven times cheaper and pays for the
   outlines there.
7. **`dwithin` (at most) for "closer than"**: the check decides "distance at most the
   spacing less 1e-6 mm", where it decided "less than the spacing less 1e-6 mm" before; the
   two differ only at exactly that distance.
8. **The measurement script lives in `slice/trials/nesting/`**, beside `measure_nesting.py`,
   not in `slice/scripts/`, since it reads the real parts' plates from `slice/tests/` and
   the bricked layout from `measure_nesting.py`, which the slice service's independence test
   forbids in `scripts/`.
9. **The real-Orca suite slices the four nested plates that pass and the bricked Tops**, not
   the old passing plates again (the rotation plates are never sliced; the others were
   sliced already by the suite's own pairs at the spacing).
10. **No pictures**: nothing in `slice/` is a screen; what a user sees change (nested plates
    accepted) is the wizard's and the joined suite's.

## Suites run

- Fast suite: on 2 workers in random orders (seeds 11, 22, 33), 2,024 passed each; after
  the last three tests were added, 2,027 passed under coverage, 100 % of lines and branches
  (Wed 12-02 17:30 PT).
- Real Orca, under the lock, the whole of `tests_orca/`: 128 passed in 485 s (finished by
  Wed 12-02 17:20 PT, before the last speed-up of the outline); run again after it, 128
  passed in 277 s (finished by Wed 12-02 17:56 PT).
- By hand: `plate.EPS_MM` made 0.02 mm fails the nine failing plates of the margin and
  spacings, made -0.02 mm the ten passing ones; the check on footprints alone fails 14 tests
  (every nested passing plate among them); one-sided containment fails the ledge test; a
  wrong side sign fails 7.

## Targets missed

- The plate of 150 instances each laid by a rotation of its own takes 6.3 to 6.9 s, over the
  guide's 5.8 s (a measurement, not a target); before the change it took 6.5 s.

## Not done

- Nothing of the assignment.

## Needed from another lane

- **The contracts** (`contracts/plate-configuration.md`, the integrator's): the *to be built*
  marks of item 14 can go once the wizard lane builds its half: the note under "The spacing
  rule: shadows", `SPACING_MM`'s "(as built, between their footprints)" in Limits, Checks
  step 5's "to be built; as built, the footprints are measured", and "Eight are of nested
  parts and wait for the spacing rule on shadows in both components" under Shared plates.
  The slice service measures shadows as built.
- **The wizard lane**: the slice service's half agrees with all 21 plates; the guide now says
  that Arrange still packs footprints.

## For the owner to look at

- Nested plates that print well carry Orca's warning "<instance> is too close to others, and
  collisions may be caused." in the sliced file's summary (the corners and the ring of the
  shared plates did).
- A part tucked wholly under another's overhang is refused: their shadows overlap, though
  nothing of them is near at any one height.
