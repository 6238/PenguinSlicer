# Batch layout-1: the Layout step's rotation handle, orientations after New plate, red while dragging

Built Wed 2026-12-02, 14:33 to 15:10 PT, on branch `feedback/wizard-layout` from
`feedback/phase-2-review`, items 11, 12 and 13 of
[the owner's feedback](../../../phase-2-review-feedback.md). Pictures:
[look/layout-1/](../look/layout-1/README.md).

## What was built

### Item 11: the rotation handle turns the part itself

Everything about the handle is now fixed to the selected instances (new module
`wizard/src/turning.js`, used by `wizard/src/panel/layout-view.js`):

- The pivot is a point of the part a turn does not move: one instance's footprint centre
  (`x`, `y`), which the contract turns the instance about, so a turn of one instance changes
  only its angle; for several, the middle of their centres, which a rigid turn about it
  keeps. Ten turns of 9° end exactly as one of 90°.
- The handle sits on a direction fixed to the selection (counted from the first selected
  instance's angle), 28 px outside the selection's own outline that way. The outline turns
  with the part, so the handle's distance from the pivot is the same at every angle and after
  a turn it is where the pointer left it.
- The turn is the angle the pointer sweeps round the pivot, followed through any number of
  whole turns, in whole degrees, so nothing changes at the release.
- The axis-aligned dashed box is gone; the selection is drawn as each instance's own outline,
  dashed, turned and moved with it. The worker's `check` answer now carries each instance's
  outline at angle 0 (`shapes`, the coarse outline of at most 32 corners that holds the
  footprint).
- Nothing moves by itself: the handle starts at the back of a new selection and, once the face
  patches of a single selected instance are in sight, takes once the first 45° step clear of
  them; never during a drag or under the pointer.
- Found while driving it in Chromium: a press on the view focused the canvas, and the focus
  scrolled the panel, so the plate (and the handle) slid from under the pointer at the press
  and the first movement of a turn jumped by tens of degrees. The view now focuses without
  scrolling. This may be part of what felt wrong to the owner.

### Item 12: orientations surviving New plate

Reproduced first (Node test): turn an instance and lay it on another face, New plate, add the
same file, open the Layout step: the turn and the lie came back. **Cause:** the Layout step
kept its instances in memory and matched them to the parts only when the Layout step was
shown. A part removed (or all parts by New plate) while the user was on the Parts step, then
added again with the same file (the same key, hash and units), found its old instances still
there; the stored plate's `instances` also kept them, so a page opened in between brought them
back too. **Fix:** `layout.js` listens to the Parts step on every step and forgets at once the
instances of a part no longer listed (lay, angle, place, selection, waiting mark, the part's
best way), writing the stored plate without them. Tests, each failing before the fix where it
should: New plate, a part removed and added again, the same with a page opened in between; and
passing both before and after, as the rule asks: a changed quantity and a different part added
keep the existing instances' lay, angle and place.

### Item 13: red while dragging

The view skipped every telling of the layout during a drag, so colours changed only at the
drop. It now repaints the colours (only the colours) at every telling during a drag, from the
same model that sets the status line: red the moment the message appears, back the moment the
rule holds. A browser test records, at every telling during a drag, the status line and both
instances' colours and requires them to agree, red and back within one held drag.

## Measurements (`measure_layout.py`, 150 instances, without a graphics card)

The machine was shared with about four other agents (load 5 to 6 of 8 processors), so runs of
the same code differ by a fifth. Two runs before the change and the run after the final code:

| Plate | Before (2 runs): drag fps, hold at the start | After: drag fps, hold | The guide's figures |
|---|---|---|---|
| Real parts' mix | 15.8 and 18.1 fps; 311 and 346 ms | 18.8 fps; 275 ms | 19 to 20 fps; 280 to 290 ms |
| 150 hubs of 150,000 triangles | 41.1 and 29.6 fps; 95 and 165 ms | 41.7 fps; 75 ms | 70 to 90 ms hold |
| 150 spacers | 42.2 and 47.6 fps; 237 and 282 ms | 41.7 fps; 228 ms | 210 to 230 ms hold |

Turning every instance by its handle: frame times the same or better (real mix median frame
67 ms before, 50 after; worst 83 to 117 both), but fewer frames counted (real mix 90 to 59,
hubs 90 to 10), because a turn now moves in whole degrees and the view draws only when
something changes: the hubs' measured path sweeps about ten degrees. The frames a second of a
turn are therefore no longer comparable; its frame times and hold are.

## Decisions made

1. The pivot of one instance is its footprint centre (`x`, `y`): the contract's own point of
   turning, a point of the part as it lies, so a turn never changes the stored place.
2. The pivot of several is the plain middle of their centres, not a centre of area: a rigid
   turn keeps it exactly, which is what "one steady centre" needs.
3. A turn moves in whole degrees during the drag, not only at the release, so that the outline
   and the handle never change at the release. Shift snaps to the nearest whole degree of a
   multiple of 45° when the instance lies at a fraction of a degree about the vertical.
4. The handle's distance is the selection's reach in the handle's direction plus 28 px, the
   reach measured on the coarse outline that holds the footprint, so the handle never sits over
   the part; the coarse outline is taken at angle 0 so it is the same at every angle.
5. The handle avoids face patches once per selection (or per lay-down), when the patches first
   show, only when no drag is going on and the pointer is not on it; it never hops afterwards,
   even if the view is turned so that it comes to cover a patch (it is drawn over them and
   takes the press).
6. The selection is drawn as each instance's outline (the same coarse outline), not a box.
7. The view focuses without scrolling at a press (see item 11 above).
8. Removing a part forgets its instances whatever step the user is on, and also forgets the
   part's best way, which is asked of the worker again when the part comes back (it gives the
   same answer; nothing the user did is kept).
9. The view's measuring script takes an optional output path so that a batch's figures do not
   overwrite the phase 2 record's `frame-rate.json`.
10. Colours during a drag ask each part's colour once per pass: asked once per instance (the
    Parts step's rows copied 150 times at every telling) it slowed the spacers' drag from 42 and
    48 frames a second to 33 to 39 in three runs.

## Suites run (Wed 2026-12-02, 15:07 PT)

- `make -C wizard test`: the page's tests 1,292 of 1,297 pass, the five failures being the
  shared plates of item 14 (below); the tools' tests, run apart since the page's failures stop
  `make`, 320 pass.
- The browser suite (`tests_browser`, the build of the final code): 307 pass.

## Targets missed

- The real parts' mix still holds the main thread about 0.28 s at the start of a drag, against
  the guide's 250 ms, as before this batch (the guide's open choice "The Layout step's hold at
  the start of a drag" is unchanged).

## Not done

Nothing of items 11, 12 and 13. The owner's own check of item 11 (turning real parts several
times in a row in Chrome and finding it feels right) is the owner's.

## Needed from another lane

- The fast suite has five failures that are not this batch's: the shared placement plates
  `nested-pass.json`, `nested-supports-pass.json` and `ring-pass.json` and the two counts of
  thirteen shared plates, left by batch contracts for the lane building item 14 (the spacing
  rule on shadows) in `wizard/src/geometry/placement.js`.
- The `check` answer gained `shapes`, computed with `turnedFootprint` from
  `wizard/src/geometry/placement.js`. The item 14 lane, changing that file, keeps
  `turnedFootprint(...).coarse` (an outline holding the footprint) or tells this lane what
  replaces it.

## For the owner to look at

- Item 11 in Chrome: one part and several, small turns and large, and whether the dashed line
  along the outline reads well as the selection (under a tall part much of it is hidden, and
  under a flat part seen from above it almost lies on the part's edge, as in
  `look/layout-1/680-turn-group-during.png`).
- The pictures in [look/layout-1/](../look/layout-1/README.md).

## Review round 1

Wed 2026-12-02, 15:10 to 15:29 PT. Each finding verified before any change.

### The blocking finding

- **No test of the outline's quarter-turn correction (item 11): real, fixed in the tests.**
  New Node test "the selection's outline lies on the footprint for an instance laid on any
  face, at any turn": `elevator-block-carriage.stl` laid on each of the six axis normals, then
  turned 0, 37 and 90 degrees; the box of `placedShape` must hold the instance's `bounds` and
  reach past them by under 1 mm on every side. With `recheck()`'s `turnedOutline` replaced by
  the unturned shape it fails at once (laid on +x, turned 0: 12.7 mm off); with the code as
  built it passes. The code needed no change.

### The minor findings

1. Circular centre in the Node group test: real. The test now works out the middle of the
   instances' centres itself; `pivotOf` mutated to return the first instance's centre now fails
   it.
2. The handle's move away from the patches could happen after a release when the patches
   arrived late: real. A press on the handle now marks it placed for good
   (`grip.settled = true` in the press, `wizard/src/panel/layout-view.js`). New browser test
   `test_a_turn_begun_before_the_patches_arrive_fixes_the_handle_where_it_is` holds the patches
   back, presses the handle, and checks the handle is placed, then lets the patches through and
   checks the handle stays where it was let go; it failed before the fix (the view's new test
   hook `handleSettled()` was false after the press).
3. The Shift test's weak check: real. It now asserts the orientation snaps to the multiple of
   45 nearest the orientation at the press plus the swept angle, within half a degree (the
   whole-degree rounding of decision 3), not merely near some multiple.
4. No test of red during a turn by the handle (item 13): real. New browser test
   `test_instances_turn_red_during_a_turn_by_the_handle_with_the_message_and_back_at_once`: a
   40 by 30 mm spacer 7 mm from another, turned a quarter turn by the handle, is red with the
   other and the message while held, and back as it is turned back, still held; every telling
   agrees. With the repaint skipped during a turn it fails.
5. The dashed outline barely visible under flat parts from above: a matter of look, left for
   the owner (above).
6. The guide's "the middle of its footprint" for the pivot: real. It now says "the centre of
   the smallest box that holds it as it lies", which is what the details file and the code say.
7. The guide's "turned at 17 to 20" frames a second: real. The guide and the details file now
   say that a turn draws a frame only at each whole degree, so frames a second do not measure a
   turn, and give the drag's figures only.
8. After `forgetRemoved`, one telling with `checked.bounds`, `heights` and `shapes` indexed
   against the shortened list: real but not changed (decision 11).

### Decisions

11. The one telling after a removal with the old check's figures is left as it is: it happens
    on the Parts step, where no view reads them, and the next check, already asked, replaces
    them before the Layout step can show. Clearing them there would add a second telling for
    no one.
12. The outline test allows the outline to reach up to 1 mm past the footprint's box: the
    outline is the check's coarse one, 32 sides drawn round the hull, which on this part
    reaches up to 0.5 mm past it at a slant (0.48 mm laid on -y at 37 degrees). A quarter turn
    off is 5 to 13 mm.
13. No new pictures: nothing in this round changes what a screen shows; the handle's change
    shows only in the rare case of patches arriving after a press.

### Suites run (Wed 2026-12-02, 15:20 to 15:28 PT)

- `make -C wizard test-page` (random order, seed 3717376164): 1,298 tests, 1,293 pass, the
  same 5 shared-plate tests fail as before (item 14's lane, above).
- `make -C wizard test-tools`: 320 pass.
- `make -C wizard test-browser`: 309 pass.

Commits: `c4f76e1` (the tests of the outline and the group's centre), `5b8663a` (the handle
placed for good on a press, and the browser tests), `d876571` (the guides).
