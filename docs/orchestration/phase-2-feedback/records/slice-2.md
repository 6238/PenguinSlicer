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

## Review round 1

Started Wed 12-02 by 18:14 PT, finished Wed 12-02 18:58 PT, on `feedback/slice`. Every
finding was checked by hand before it was changed; each fault has a test that failed
before its fix (by the mutant the reviewer named where the fault was a missing test).

### Blocking findings

1. **The sure-answer test does not test** (`plate._cells`). True: the property test drew
   ends that were within 5 mm anyway. Added
   `TestShortcuts.test_two_ends_more_than_the_spacing_apart_never_share_a_square`, 300 pairs
   of ends more than 5 mm and up to 12 mm apart, anywhere within 300 mm of the origin, at any
   angle: never in one square. The reviewer's mutant (side `limit * 1.3`) fails it at once;
   the real code passes. Commit `1500173`.
2. **The depth of the one-inside-the-other filter is untested.** True. Added
   `TestTheRule.test_a_part_just_over_the_spacing_inside_anothers_overhang_is_too_close`:
   a 4 mm box 10.5 mm from the ledge's block and 5.5 mm from its shelf's end, its every
   corner only 5.5 mm inside the ledge's footprint, refused from either side. The box is
   drawn at (60, 40) in its own file, far from its origin, so the anchors' place matters:
   the depth mutant (`limit + 1.0`) and the reviewer's anchor shift (anchors moved by a
   tenth of the footprint's centre) each fail both cases. Commit `1500173`.
3. **A hostile plate makes the check take minutes.** True, and wider than the finding: a
   second hostile plate (long thin triangles laid over a ring, 0.3 mm into its hole) made
   the outlines' distance, not the containment, take 47 seconds for one pair even after the
   containment was fixed, and GEOS's own prepared `dwithin` did not finish it in five
   minutes. Fixed in three parts (commit `bc72769`):
   - the containment asks one anchor for each square of side half the spacing of the other
     footprint (`plate._contained`; exact, see decision R1), and only those deep inside the
     footprint, now a look-up in the footprint moved in rather than a sum over every side
     (a ring's hull of 2,000 sides against 39,321 anchors took 50 s in that sum alone);
   - a point is asked of the triangles whose box holds it (`shadow.Triangles`, every box for
     up to 8 points, an STR tree of the boxes for more), and the outlines' pairs come from
     an STR tree of boxes and are measured together in numpy (`plate._paired_distances`);
   - every check measures at most `plate.WORK_PAIRS`, 10,000,000 pairs (decision R2).
   Tests: `TestTheContainmentWork` (four), `TestTheWorkBound` (six), and
   `TestTriangles` in batches. Measured (Wed 12-02 18:39 to 18:42 PT, three runs, the
   plates added to `slice/trials/nesting/measure_placement_check.py`): one ring and its dust
   0.58 to 0.61 s (23.1 s and 1,957 MB before), 13 rings 3.44 to 3.64 s accepted (114 s
   before), 72 rings 3.92 to 4.26 s refused once the bound runs out, one fan ring 2.31 to
   2.56 s refused, 72 fan rings 2.84 to 3.17 s refused. The reviewer's own probe
   (`probe_dust.py 36 39321 1` and `... 4`): 0.38 s and 0.48 s, accepted (13.4 s and
   36.5 s before). The guide and the details file state the bound and these figures.

### Minor findings

4. Item 14 otherwise as the contract defines: no change.
5. The 150-rotation plate: now 6.16 to 6.46 s (it was 6.28 to 6.87 s), still over the
   guide's 5.8 s; the guide says so with the figure.
6. The equivalent mutants: `uses >= 2` left (still correct, as the reviewer says). The
   clockwise branch of the point-in-triangle test now has a test
   (`TestTriangles.test_a_triangle_seen_from_below_holds_its_points_too`, an open surface
   of one clockwise triangle, by both ways of finding boxes); the mutant fails it.
7. One name for each thing: in the guide the footprint is "the shape of the turned part
   seen from above with its hollows filled in", the shadow "the shape the whole part would
   cast", and **outline** is named once, the kept edges, as in the details file; "a face of
   its outline" (a turn's face) is now "a face of its convex hull", and the details file's
   two "outline" of a first layer are now its "first-layer edge".
8. Decision 7's "at most" against the contract's "less than": the contract is not this
   lane's; under "Needed from another lane".
9. `service._min_width` (pre-existing): fixed, since the fix is small. The width and the
   diameter now come from rotating calipers, in time and memory that grow with the hull's
   corners: a hull of 19,660 corners takes 0.04 s, and a cylinder of 19,660 sides uploads in
   0.16 s under a 4 GB address-space limit. Tests: 40 random hulls either way round against
   every pair measured, and a 3,000-corner hull under 5 MB of Python allocations (216 MB
   before, which failed it). Commit `2b638a4`.
10. No pictures: still nothing a user sees in `slice/`.

### Decisions made in this round

- R1. **Anchors closer than the spacing share their answer**, so one per square of side
  `limit / 2` stands for them all. An anchor of j in i's shadow lies more than the limit from
  i's outline (the two outlines are apart), so more than the limit inside the shadow; one not
  in it lies more than the limit from the shadow. Two anchors closer than the limit cannot
  differ. The square's diagonal is 0.71 times the limit, leaving 1.46 mm of the 5 mm for the
  single-precision outline and the footprint's rounding, which are thousandths. This holds
  across all of i's partners at once.
- R2. **Past the work bound, a pair not yet found apart is too close.** Exactness on every
  plate cannot be bounded in time: two outlines with many segments within a few millimetres
  of each other cost their product, whatever the index. The bound is a count of pairs, not
  a clock, so a plate gets the same answer on any machine and the tests are exact. The
  answer past it is the footprints' (every pair measured has footprints within the spacing),
  which never lets a pair closer than the spacing through, and names the pair with the usual
  report. 10,000,000 is about two seconds of measuring, 34 times the heaviest made-up plate
  (297,648) and 800 times the heaviest real one (12,236). No new error code: the refusal is
  `slice.placement_too_close`.
- R3. **The numpy distances replace GEOS's `dwithin` on the index path**, since GEOS's
  answer cannot be counted before it is spent; their error is far inside the contract's
  0.005 mm (the property test against GEOS still passes).
- R4. **`_deep_inside` is the footprint moved in with mitred corners**, exactly the points
  that far from every side of a convex polygon, and returns which points, not whether any.

### Suites run in this round

- Fast suite on 2 workers: seeds 5150 and 271828, 2,041 passed each (Wed 12-02 18:46 PT);
  after the last fixes, 2,084 passed under coverage, 100 % of lines and branches (Wed 12-02
  18:50 PT).
- By hand: the reviewer's three mutants each fail the new tests; the squares' side made
  `limit * 1.2` fails `test_anchors_more_than_the_spacing_apart_are_asked_apart`; the
  out-of-work fallback removed fails three tests; the passed pairs not kept fails one; the
  clockwise branch removed fails two.
- Real Orca, under the lock, the whole of `tests_orca/`: 128 passed in 242 s (Wed 12-02
  18:46 to 18:50 PT, at commit `8a540bd`); again at `2b638a4`, 128 passed in 235 s (Wed
  12-02 18:51 to 18:55 PT).

### Targets missed in this round

- The 150-rotation plate stays over the guide's 5.8 s (6.16 to 6.46 s).
- A hostile plate within the bound that also has the 150-rotation plate's fixed cost would
  take their sum, about 8 seconds; not measured.

### Needed from another lane

- **The contracts** (integrator): [The spacing rule: shadows](../../../../contracts/plate-configuration.md#the-spacing-rule-shadows)
  says a pair is too close when the computed distance is "less than the figure, with a
  tolerance of 1e-6 mm"; the slice service decides "at most the figure less 1e-6 mm". The
  two differ only at exactly that distance; the sentence could say so. And the contract
  could say that past a bound on its work a check may decide a pair by its footprints
  (decision R2), which the wizard's check need not do.

### For the owner to look at

- A plate made to defeat the check (tens of thousands of separate specks in a ring's hole,
  more than a dozen times over) is now refused as too close after about four seconds,
  though its shadows keep the spacing. No real part comes within a factor of 800 of the
  bound.

## Review round 2

Fixed Wed 12-02 between 19:05 and 19:20 PT. Each finding was checked first; all three
blocking findings are true.

### Blocking findings

1. **No test guards the outline being cut to the right partners' regions.** True: the
   mutant `regions[i][:1]` in `service._shadows.outline_of` passed every test. Added
   `TestTheRule.test_the_pair_too_close_is_found_past_an_instances_first_partner`, the
   reviewer's plate (spacer A at (150, 150), the corner B at (123, 128) whose footprint but
   not its shadow comes within 5 mm of A, spacer C 3 mm to A's right), in two orders: C as
   A's second partner and as its first. Both refuse Spacer #1 and Spacer #2; A and B alone
   pass. The mutant fails the first order. Commit `3930034`.
2. **The depth of the one-inside-the-other filter is guarded only to about 0.5 mm.** True.
   The ledge test now runs with the box's every corner 5.5 mm and 5.02 mm inside the shelf's
   end. The mutant `limit + 0.3` fails both 5.02 mm cases; the test holds the depth to
   within 0.03 mm of `limit - 0.01`. Commit `3930034`.
3. **Hostile plate: the check is not bounded by the work bound.** True: making the outlines
   was counted by nothing. Measured first (`/var/tmp/fb-slice-2r2/time_outline.py`): a turn
   costs about 10 ms for the part's edges and 0.33 µs for each segment kept, so the cost
   is the segments kept; the dust keeps 117,963 a turn, a dense corner 39,321. Fixed by a
   second bound (decision R5): `plate.OUTLINE_SEGMENTS`, 8,000,000 segments made in all;
   `service._shadows` counts each outline as it is made and past the figure drops the mesh
   and raises `plate._OutOfWork`, and `plate.check_placement` then refuses every pair whose
   footprints come within the spacing. Anchors are now kept in single precision too.
   Tests: `TestTheWorkBound.test_past_the_outline_bound_every_near_pair_is_refused_by_its_footprints`
   (nested corners pass at 6 segments, refused by name at 5; in two turns, 12 and 11) and
   `test_no_outline_is_made_past_the_outline_bound`; each fails without the fix
   (`AttributeError` first, then the fix made them pass). The reviewer's plate is now
   `dust-150-turns` in `slice/trials/nesting/measure_placement_check.py`, with
   `dust-150-flat`. Measured Wed 12-02 19:11 PT, load 2 to 3, three runs each in its own
   process: `dust-150-turns` refused in 5.18 to 5.36 s, peak 275 to 285 MB (15.4 s and
   775 MB before this round, 7.0 s and 150 MB before the batch), stopping after 68 of 150
   outlines; `dust-150-flat` refused in 3.07 to 3.17 s, 277 to 286 MB. Every other plate of
   the table measured again Wed 12-02 19:07 to 19:10 PT, same answers: the real parts in
   0.001 to 0.025 s; 150 dense corners each laid by a rotation of its own still accepted,
   6.38 to 7.04 s (they make 5,898,150 segments, under the bound); the heaviest real plate
   makes 9,437 segments (two Tops bricked). The guide and the details file now state the
   second bound, its figures and the true worst case. Commits `edb8d99`, `f2a96cf`.

### Minor findings

4. The equivalent mutants: agreed. The reviewer's reasoning on the squares is right and
   the documents understated the margin: an anchor in the shadow and one outside it are
   more than twice the limit apart, not merely the limit. `plate._contained`'s docstring
   and the details file now say "closer than twice the limit share their answer", the
   square's diagonal 0.71 times the limit well within it. No code change.
5. Decision R2 against the contract's 0.005 mm: already under "Needed from another lane";
   the second bound is added there below.
6. The contract still marks item 14 "to be built" in four places: the integrator's, as the
   round 1 record says.
7. `_min_width` fuzzed clean: nothing to do.
8. No pictures: `slice/` has no screen (decision 10).

### Decisions made in this round

- R5. **The outlines a check makes are bounded by a count of segments, past which every
  near pair is decided by its footprints.** A count, not a clock, as in R2, so the answer is
  the same on any machine. 8,000,000 is 1.36 times the heaviest made-up plate (5,898,150)
  and 850 times the heaviest real one (9,437); it holds the outlines to about 128 MB of
  segments and the work of making them to about 3 s. The whole plate's near pairs are
  refused, not only the instances whose outlines were not made: an outline is made per part
  and turn, so there is no pair "found apart" yet when it runs out. The same refusal,
  `slice.placement_too_close`, naming the first near pair; no new error code.
- R6. **Turns that differ only about the vertical are not made to share one outline.** They
  could (the kept edges depend only on the matrix's third row), but a hostile plate tilts
  each turn slightly and defeats it, so the bound is what protects the service; the sharing
  would only speed up a plate no real use makes.

### Suites run in this round

- Fast suite, `slice/tests`, 2 workers: random seeds 1203 and 77, 2,090 passed each (13.4 s
  and 14.3 s, Wed 12-02 19:12 PT); under coverage, 2,090 passed, 100 % of lines and
  branches.
- By hand: the reviewer's mutants `regions[i][:1]` and `limit + 0.3` each fail the new tests
  (3 failures), then reverted.
- Real Orca under `real-orca.lock`: `tests_orca/test_nested_plates.py` 6 passed (8.1 s,
  Wed 12-02 19:13 PT), covering the nested shared plates that just pass, sliced; then the
  whole of `tests_orca/`, 128 passed in 222 s (Wed 12-02 19:13 to 19:17 PT).

### Targets missed in this round

- The 150-rotation dense corners stay over the guide's 5.8 s (6.4 to 7.0 s under load).

### Needed from another lane

- **The contracts** (integrator): beside R2's sentence, the contract could say that a check
  may also decide its near pairs by their footprints past a bound on the outlines it makes
  (decision R5).

### For the owner to look at

- A plate of 150 instances of a part made of tens of thousands of separate specks, each
  laid a different way, is refused as too close after about five seconds without its
  shadows being measured. No real plate comes within a factor of 800 of that bound.

## Review round 3

Fixed Wed 12-02 between 19:22 and 19:50 PT. The one blocking finding was checked first and
is true.

### Blocking findings

1. **The two work bounds do not bound the check.** True. Reading `plate._close_pairs`:
   every pair placed the partner's whole outline (`service._shadows.outline_of`, whose
   `shadow.near` looks at the whole outline and, past 8 boxes, keeps nearly all of it) and
   built an `_Outline` of it, and `plate._contained` held every partner's anchors for every
   outer instance at once; neither `WORK_PAIRS` nor `OUTLINE_SEGMENTS` counted any of it.
   Profiling the reviewer's lattice of 20 confirmed the time was in `within_box`,
   `_Outline` and `near`, none counted. Fixed (decisions R7 to R9):
   - a third bound, `plate.PLACING_WORK`, 40,000,000 segments and anchors: every outline
     asked for (once per instance for its squares, once per pair it is measured in, and
     each time the first instance of a run of pairs changes) is counted at its whole size
     (`Shadows.sizes`, the outline as made for its part and turn, before it is cut) before
     it is placed; every instance's anchors are counted once, and every square handed to a
     partner once per partner; past it, `_OutOfWork`, and every pair not yet found apart is
     too close, as for `WORK_PAIRS`;
   - `plate._contained` gathers each instance's anchors once per check, cuts them to one a
     square (`plate._one_a_square`), cuts each outer instance's partners' squares again,
     and keeps only the owners of the points it asks, so its memory no longer grows with
     the pairs times the anchors;
   - `plate._Outline` keeps each column of the segments' boxes on its own and
     `shadow.near` tests columns, which halved the time per pair.

   Tests, each failing before the fix: `TestTheWorkBound.test_each_outline_placed_and_anchor_gathered_is_counted`
   (four instances of a small lattice, three tetrahedra 1 mm across at the corners of a
   triangle 60 mm across on a grid 7 mm square: with a third of the placing it needs, it is
   refused naming Lattice #1 and Lattice #2, having placed no more than the bound and one
   outline; before the fix "DID NOT RAISE"),
   `test_each_instances_anchors_are_gathered_once` (before: each instance's anchors gathered
   three times), and `TestTheContainmentWork.test_every_anchor_gathered_and_square_handed_on_is_counted`
   (exactly the work needed passes, one less is out of work); plus
   `test_a_lattice_of_overlapping_footprints_passes_by_its_outlines`. Mutants by hand: the
   outline's count removed fails the first test; the squares' count removed fails the third;
   both reverted. The reviewer's plate is now `lattice-4`, `-20`, `-40`, `-60` and `-150`
   in `slice/trials/nesting/measure_placement_check.py`.

   Measured Wed 12-02 between 19:36 and 19:38 PT, load 1 to 2, three runs each in its own
   process: `lattice-150` refused in 1.65 to 1.67 s, peak 153 MB (11,175 near pairs; the
   reviewer estimated minutes and over 10 GB); `lattice-60` 1.67 to 1.78 s, 145 MB (46.6 s
   and out of memory before); `lattice-40` 1.66 to 1.80 s, 145 MB (30.3 s, 2,070 MB
   before); `lattice-20` accepted, 1.27 to 1.44 s, 149 MB, placing 27,802,341 (6.9 s
   before); `lattice-4` accepted, 0.18 s. Placing used by every plate the script has
   (`/var/tmp/fb-slice-r3/count_placing.py`, Wed 12-02 19:34 PT): real parts at most 37,773
   (two Tops bricked; the others place none); 150 dense corners in each accepted form
   16,829,816; `dust-150-flat` 19,699,821 before the pairs' bound refuses it; the rings at
   most 10,488,818. Every other plate measured again with the same answers as before, and
   faster: 150 dense corners each laid by a rotation of its own now 5.48 to 5.62 s (6.2 to
   7.0 s in rounds 1 and 2), under the guide's 5.8 s. The guide and the details file now
   say the check's work is bounded by three figures and state the third with its figures;
   the false "whatever the parts" of the outline bound now reads "whatever the parts'
   triangles". Commits `34b8baa`, `2517ed5`, `bcdd6ec`.

### Minor findings

2. The equivalent mutant `uses == 2` to `uses >= 1`: agreed. `shadow.py`'s docstring now
   says that two triangles on opposite sides cover an edge whatever further triangles use
   it, so the condition is a safe choice, not one correctness needs. Decision 2 in the body
   of this record stands as written for what the code keeps; this note corrects its reading.
3. The 150 rotations over 5.8 s: no longer; 5.48 to 5.62 s (above).
4. "Closer than 5 mm" past a bound, false when the shadows keep the spacing: stays for the
   owner (below); now true of the third bound too.
5. The contract's "less than the figure", item 14 "to be built" and deciding by footprints
   past a bound: the integrator's, listed below.
6. No pictures: `slice/` has no screen.

### Decisions made in this round

- R7. **A third bound, counted in segments and anchors placed, not a clock**, like R2 and
  R5. 40,000,000 is about two seconds at the measured 40 ns a segment, 2.4 times the
  heaviest accepted made-up plate (16,829,816) and over 1,000 times the heaviest real one
  (37,773). Counting each outline at its whole size, not the part `shadow.near` keeps,
  because `near` looks at the whole outline each time.
- R8. **The cost was counted, not removed.** Placing each instance's outline once per check
  and keeping it would hold 150 outlines of up to 471,852 segments at once (about 70 million segments with their boxes, several gigabytes, in
  the worst case), which the outline bound's memory figure forbids; so each pair still
  places its partner's outline, and the count bounds how many times.
- R9. **Anchors are cut to one a square per instance before they are handed on.** The
  squares are one grid in plate coordinates, so cutting per instance and then per outer
  instance gives the same answers as cutting once: any two anchors in one square, of any
  instances, share their answer.
- R10. **Making `shadow.Triangles` for `holds` stays uncounted.** It is made once per part
  and turn asked about, at most 150 turns of 157,284 triangles, the same order as making the
  footprints of those turns, which every plate already pays; it grows with turns, not pairs.

### Suites run in this round

- Fast suite, `slice/tests`, 2 workers: random seeds 4242 and 31337, 2,094 passed each
  (13.0 s and 15.6 s, Wed 12-02 19:40 PT); under coverage, 2,094 passed, 100 % of lines and
  branches.
- By hand: two mutants (the outline's count, the squares' count), each failing one new
  test, then reverted.
- Real Orca under `real-orca.lock`: the whole of `tests_orca/`, which includes
  `test_nested_plates.py` and its real slices of the nested plates that just pass:
  128 passed in 210 s (Wed 12-02 19:41 to 19:45 PT).

### Targets missed in this round

- None.

### Needed from another lane

- **The contracts** (integrator): beside R2's and R5's notes, the contract could say that a
  check may also decide its near pairs by their footprints past a bound on the outlines it
  places for its pairs (R7).

### For the owner to look at

- A plate of many instances of a large part whose footprints all overlap while the parts
  themselves stay apart (made only to defeat the check) is refused as too close after
  under two seconds, without its shadows being measured. 20 such instances are accepted.
  No real plate comes within a factor of 1,000 of the bound.
