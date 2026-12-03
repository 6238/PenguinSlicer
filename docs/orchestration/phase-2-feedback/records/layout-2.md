# Batch layout-2: the wizard's placement check on true outlines (feedback item 14)

Built Wed 2026-12-02, finished by 16:30 PT, on branch `feedback/wizard-layout` (worktree
`fb-wizard-layout`), after batch [layout-1](layout-1.md); the integration branch
`feedback/phase-2-review` had not moved since, so nothing was merged. Item 14 of
[the owner's feedback](../../../phase-2-review-feedback.md#14-the-spacing-rule-should-follow-the-printed-shape-so-that-l-shaped-parts-nest),
the wizard's half, built to
[The spacing rule: shadows](../../../../contracts/plate-configuration.md#the-spacing-rule-shadows)
as the contract now stands. Pictures: [look/layout-2/](../look/layout-2/README.md).

## What was built

- **The spacing between shadows** (`wizard/src/geometry/shadow.js`, new; `placement.js`). The
  margin and the height keep the footprint; the spacing is measured between shadows, the union of
  each instance's triangles placed by the contract's transform and projected onto the plate. No
  union is built: the distance between two shadows that do not meet is the least distance between
  their outline edges (projected edges less those with triangles on both sides, less those whose
  other side the shadow covers all along, less duplicates seen from above), and shadows that meet
  without edges meeting are found by one mark per connected run of edges tested inside the other
  shadow's triangles. The reasoning is in the module's header and in
  [the details file](../../../../wizard/README-details.md#arrange-and-the-placement-check).
- **Work split by how often it is needed**: once per part (corners joined, edges with their
  triangles, closed or not), once per part and lie (cover triangles in a grid, outline edges,
  marks), once per part, lie and angle (edges turned in a grid of spacing-sized squares, the last
  16 angles kept). All in the worker, keyed by the part's triangles as read (a part forgotten takes
  its shadows with it). A pair is measured only when its convex footprints are within the spacing;
  then only edges near each other are compared.
- **The message** still names the pair and the distance, now between shadows.
- **A lay-down that still clears its neighbours' shadows stays** (`settleInstance` asks the
  placement check, on shadows); a spot it is moved to is found as Arrange finds one, on
  footprints.
- **Arrange is not changed.** It packs convex outlines; an arranged plate passes (a test: 12 L's
  and 3 real blocks arranged, supports off and on).
- **Tests** (`tests/geometry/shadow.test.js`, new, 9 tests; the shared plates and settle/arrange
  tests moved to the new `parts` form): the owner's row of nested L's passes at 5.01 mm, the pair
  at 4.99 mm is named with 4.99 mm; 12 mm with supports on; a part on another's middle (0, both
  orders); a part in a frame's hole and in its solid; an overhang; a part not closed with a fin
  seen edge on; an open box; and 150 seeded random pairs of closed and open parts, every lie
  (four orientations and a quaternion) and angle, whose named distance is within 1e-6 mm of the
  exact definition computed over every pair of projected triangles. All 21 shared plates pass
  (the 3 failing before, `nested-pass`, `nested-supports-pass`, `ring-pass`, now pass), and both
  plate counts read 21. Mutations checked by hand: the spacing taken between footprints again
  fails 8 tests (the 3 shared plates, 5 new ones); the marks' test left out fails 3 (part on a
  middle, frame's solid, the open box).
- **Browser tests** (`tests_browser/test_layout_step.py`, 2 new): three corners nested 5.5 mm
  apart pass with Next on, and at 4 mm the pair is the one message, with its distance; a spacer in
  a ring's hole passes 10 mm clear and is named at 4 mm.
- **The measure** (`tests_browser/measure_layout.py`): a fourth plate, 150 L's of 16 mm with 4 mm
  arms written by the script and nested by hand in rows of three, 5.5 mm apart (100 nested
  pairs); each placement check during a drag is timed from the question to the answer.
- **Pictures** at 320 and 680 px (`tests_browser/look_layout_nesting.py`, new).
- **The guide and the details file**: the placement rules, Arrange's cost (true outlines future
  work, linked to the plan, which already holds the item), the placement check's account and its
  cost, the performance tables.

## Figures before and after (`measure_layout.py`, Chromium, no graphics card)

Before: the code of layout-1 (`54179bb`'s `wizard/src`); after: this batch. Wed 2026-12-02, the
last run ending by 16:25 PT, the machine shared with other builders (load average 2.3 to 5.3). The main
thread's hold is at the press that starts the drag; checks are the median and worst from the
question to the answer during the drag (not recorded in the first before run).

| Plate | Before (3 runs): drag fps; hold ms; checks median, worst ms | After (3 runs) | The guide's figures |
|---|---|---|---|
| Real parts' mix | 17.4, 18.6, 18.0; 457, 270, 297; 42 and 42, worst 89 and 100 | 20.3, 21.3, 20.6; 275, 356, 285; 42 and 42, worst 132 and 125 | 16 to 19 fps; hold 0.28 to 0.29 s (target 0.25, missed before this batch) |
| 150 of `hub-150k.stl` | 39.1, 41.1, 40.9; 96, 97, 95; 8 and 9, worst 26 and 32 | 40.7, 41.4, 40.5; 94, 90, 87; 9 and 9, worst 131 and 243 | 14 to 42 fps; under 0.1 s |
| 150 hex spacers | 50.6, 42.0, 42.6; 221, 237, 250; 16 and 16, worst 30 and 24 | 44.0, 43.2, 49.5; 240, 243, 270; 16 and 17, worst 22 and 30 | 34 to 47 fps; 0.21 to 0.23 s |
| 150 L's nested by hand | 53.6, 53.0, 52.4; 229, 238, 257; 6.7 and 6.9, worst 10; status red, all 150 marked | 53.7, 53.1, 53.6; 215, 221, 222; 6.6 and 6.5, worst 10 and 12; status "✓ All 150 instances fit the plate." | new |

On Node (the check alone, after shadows are made): each check of 150 instances 0.1 to 2 ms on the
arranged plates, about 1 ms on the nested L's. Shadows worked out once per part and lie: 194 ms
for `hub-150k.stl`, 43 to 131 ms for the larger real parts, under 15 ms for the smaller. The
worst checks after (131 and 243 ms on the hubs) are the first check that needed the hub's
shadow, in the worker; the page is not held by it.

## Decisions made

1. **No union polygon.** The distance is the least distance between outline edges, with a test of
   one mark per run for a shadow wholly inside another. Exact up to rounding and the side offset
   below, without writing a polygon union in plain JavaScript; the random test checks it against
   the definition over every pair of projected triangles.
2. **Interior edges are dropped by an exact coverage test with a 1e-5 mm side offset**
   (`SIDE_MM`): a gap in a shadow narrower than 1e-5 mm along an edge is not seen, which moves no
   distance by more than that, far inside the contract's 0.005 mm. Without it the real parts kept
   up to 20,442 edges and a nested hub pair took about 100 ms a check; with it 447 to 2,861 and 600.
3. **A closed part wound one way is covered by its upward-facing triangles alone**; any other
   part by every triangle not seen edge on. Halves the coverage grid on real parts.
4. **Shadows are worked out lazily**, when a pair's footprints first come within the spacing,
   not for every part on entering the step: most plates never need them, and the cost lands in
   the worker once per part and lie (up to about 0.25 s for the largest part allowed).
5. **The turned edges are kept for the last 16 angles** of each part and lie: a turn by the handle
   meets a new angle at each degree.
6. **`checkPlate` takes `parts` (`{points, positions}` for each part key)**; `pointsOf(parts)` gives
   the corners that Arrange and the footprint functions keep taking. `settleInstance` takes `parts`
   too, so a lay-down that leaves a part nested by hand does not move it.
7. **The selection's outline and the rotation handle keep the coarse footprint** (`shapes` in the
   `check` answer), as layout-1 asked: unchanged.
8. **The measure's nested plate is generated** (an L of 16 mm, arms 4 mm, in rows of three, 5.5 mm
   apart), since no part of the repository nests 150 times on the plate; rows of interlocked pairs
   were tried first and dropped, their footprints staying 7.8 mm apart, so they never reached the
   shadows.
9. **The guide's figure for the placement check** is now stated in Chromium from the question to
   the answer (it was a Node figure, 4.1 ms), since that is what the user waits for; the details
   file keeps both.
10. **The browser suite and the measure need `PLAYWRIGHT_BROWSERS_PATH=$HOME/.cache/ms-playwright`
    in this container**: the environment points at `/opt/ms-playwright`, whose Chromium (1232) is
    older than the one the wizard's Playwright asks for (1255).

## Suites run

- `make -C wizard test` (Wed 2026-12-02, before 16:25 PT, on the code as committed): the page's
  tests 1,308 of 1,308 pass (seed 3554646782); the tools' tests 320 pass (seed 4139099094).
- `make -C wizard test-browser` (the same afternoon, after it): 311 pass.
- `measure_layout.py`: three runs before, three after (above).

## Targets missed

- The main thread's hold at the start of a drag on the real parts' mix stays over the guide's
  250 ms (0.27 to 0.46 s before and after; the guide's open choice "The Layout step's hold at the
  start of a drag"), and on the spacers one run before (250 ms) and one after (270 ms) reached or
  passed it on the shared machine. This batch changed nothing on the main thread; the figures
  before and after overlap.

## Not done

Nothing of item 14's wizard half. Arrange packing true outlines is future work by the owner's
decision, already in the plan.

## Needed from another lane

- **The slice service** builds the same rule; until it does, a nested plate the wizard passes is
  refused by the slice service (`slice.placement_too_close`).
- **The contracts**: once both checks are built, remove the *to be built* mark of
  [The spacing rule: shadows](../../../../contracts/plate-configuration.md#the-spacing-rule-shadows),
  the "(as built, between their footprints)" in the Limits row of `SPACING_MM`, and the words "wait
  for the spacing rule on shadows in both components" in "The files". Not changed here: this batch
  may change `wizard/` only.

## For the owner to look at

- The pictures in [look/layout-2/](../look/layout-2/README.md): nested corners passing, a pair
  named with its distance, Arrange not nesting them, a spacer in a ring's hole.
- In Chrome, nesting real parts by hand (two Elevator Block Tops as bricks, as
  [the measurement](measure-nesting.md) did): Orca warns "too close to others" on such plates
  though it slices them.
