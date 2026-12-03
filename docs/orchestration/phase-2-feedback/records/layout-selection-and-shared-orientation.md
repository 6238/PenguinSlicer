# Items 29 and 30: one selection colour, and the same face down for every instance of a part

Built Thu 2026-12-03, 10:13 to 12:05 PT, on branch
`feedback/layout-selection-and-shared-orientation` from `main` (after pull request #86), items 29
and 30 of [the owner's feedback](../../../phase-2-review-feedback.md), with the owner's four
answers given before the build. The owner was away; the small rulings left open are numbered
below. Pictures: [look/layout-selection-and-shared-orientation/](../look/layout-selection-and-shared-orientation/README.md).
The guide's sections: [Moving, turning and looking](../../../../wizard/README.md#moving-turning-and-looking),
[Laying an instance on a face](../../../../wizard/README.md#laying-an-instance-on-a-face) and
[Parts arrive lying their best way](../../../../wizard/README.md#parts-arrive-lying-their-best-way);
the details: [The selection's colour](../../../../wizard/README-details.md#the-selections-colour).

## What was built

### Item 29: one selection colour

- Every selected instance's body is the accent blue `#2f81f7` of the rotation handle, whatever
  its part, through a new module, `wizard/src/panel/layout-colours.js`, that the view's `paint`
  uses at every telling, during a drag too, on whole and coarse geometry alike. The faint
  emissive glow is gone; the material is still lit and flat-shaded, so the shape reads.
- An instance that breaks a rule is red `#d1242f`; one that breaks a rule while selected is a
  darker red `#7a0f1a`. The dashed outline and the handle stay.
- The face patches, which lie on the one selected instance and so over the blue, are white at
  0.3 opacity (0.75 under the pointer) instead of the mockup's blue.
- The parts' palette: the mockup's slate blue `#9fb4c8`, lavender `#b7a6d6` and sky blue
  `#8fc3d6` were 19, 26 and 23 (CIEDE2000) from the selection blue; they became sage `#b4bf96`,
  mauve `#d6a6c8` and peach `#e0b090`. Every part colour is now at least 30 from the blue and
  from the selected red, 25 from the red, and more than 10 from every other part colour. The
  palette also colours the Parts step's pictures, which change with it.

### Item 30: the same face down for every instance of a part

- `layout.js`: `layOnNormal(id, normal, {only})`, the selection link's `run({only})` and
  `autoOrient(ids, {only})` carry to every other instance of the parts concerned unless `only`
  (Alt held). Each carried instance is laid by `layOnFace`, the rule the instance clicked
  follows, about its own centre and keeping its turn; it is not settled or arranged. The check
  runs once after the whole change and the instances are stored once.
- Carried instances waiting beside the plate are laid the new way, turned to fit when now too
  long for the plate, and moved right until wholly beside it again, by a question to the worker
  apart from the placement check (`besideStill`), so that no telling sees them across the edge
  for a moment; Arrange's message keeps counting them.
- Auto-orient arranges again, as before, only when every instance it laid was asked for; when it
  carried to other instances, nothing is arranged.
- The view: Alt at the `pointerup` of a patch and at a `dblclick`; the pointer line "Lay all 3
  on this face: … · Alt-click: only this one" ("Lay both" for two). The step: Alt-click on
  Auto-orient, on the link and on a message's button; Alt with Enter or Space on the toolbar's
  Auto-orient and on a message's buttons, taken from the key itself, since in Chromium the
  click that Alt+Enter on a message's button made did not carry Alt (its test failed until the
  key was taken). The Auto-orient tooltip, the link's tooltip and a sixth line in the list of
  gestures say what Alt does.
- `BESIDE_GAP_MM` moved from `geometry/arrange.js` to `geometry/constants.js`, shared by both.
- `wizard/Makefile`: `NODE_TEST_FLAGS`, passed to Node's test runner, so the fast suite can run
  with `--test-concurrency=2` on a shared machine.

## Decisions

1. **Selected and breaking a rule: a darker red, `#7a0f1a`**, not the selection blue and not the
   plain red, so the body still says "breaks a rule" and differs from the unselected red; the
   outline and handle say "selected" as well. Under the white face patches it reads as a greyer,
   darker red (the browser test reads its red channel 52 lower than the plain red's).
2. **The patches are white** (0.3 at rest, 0.75 under the pointer): blue patches cannot show on a
   blue body. The guide's "translucent blue rounded patches" now says white.
3. **Three part colours replaced** (slate blue, lavender, sky blue) by the rule "at least 30
   CIEDE2000 from the selection blue", a figure chosen here: the lavender at 26 is purple to the
   eye but turns bluish in shadow. The first part of every plate is now sage, not slate blue.
4. **"Alt" on every system.** The wizard names no key differently on a Mac ("Ctrl+A",
   "Ctrl+1"), so the sentences say "Alt"; the guide says Option on a Mac keyboard does the same.
5. **The pointer line's words:** "Lay all 3 on this face: 0.250 in tall · Alt-click: only this
   one", "Lay both" for two, and the old "Lay it on this face: …" for a part with one instance.
   At 320 px the line wraps to two lines over the view, which its style already allowed.
6. **The selection line's link carries too** ("Put back as modelled", "Lay it the best way"),
   Alt for the selected only, with a tooltip saying so: it changes which face is down, as a
   patch does. Its label keeps the mockup's "it".
7. **A double-click on a flat face carries**, as a patch click does; Alt-double-click lays one.
8. **The too-tall message's Auto-orient carries** to every instance of the part; Alt for the one
   named.
9. **The instance clicked follows today's rule of a lay-down** (moved to the nearest free spot,
   or beside the plate, with its green or amber message); only the carried instances stay put.
10. **Auto-orient arranges only with nothing selected or with Alt held** (after the review of
    pull request #87). With a selection and no Alt it arranges nothing, whether or not other
    instances of the selected parts changed, by the owner's fourth answer; the first version of
    this branch still arranged the whole plate, other parts' instances included, when the other
    instances of the selected part already lay their best way. Before this branch Auto-orient of
    a selection arranged again when crowded.
11. **Carried instances waiting beside the plate stay beside it**, laid the new way, turned to fit
    when need be and kept wholly to its right, so that the next Arrange places them that way. A
    single lay-down on a waiting instance settles it, which may bring it onto the plate; a carried
    one is not the user's to move, and the fourth answer says nothing moves by itself.
12. **New instances from a raised quantity arrive with the face down that the part's instances
    all share** — the orchestrator's ruling after the review of pull request #87, from the
    owner's reason ("you'll want all instances printed with same layer lines"), for the owner to
    overrule. When the part's instances lie on different faces (one laid alone with Alt), or the
    part has none, they lie the part's best way as before; their turn and place follow the rule of
    every arriving instance; a part removed and added again arrives fresh (item 12). The first
    version of this branch left them lying the best way, which the reviewer saw: two outer
    clamps laid on one face, the quantity raised to 4, the two new ones on another face.
13. **Without a pointer** the choice is Auto-orient's: Enter or Space lays every instance of the
    part, Alt with Enter or Space only the selected or the named one. Ctrl+A then Auto-orient
    lays everything, as before.
14. **Existing tests of a single lay** among several instances of a part now pass `{only: true}`:
    they test the lay-down's own rules, which are the Alt path's.
15. **Alt is read when the mouse button is let go** (at `pointerup`): letting go of Alt before the
    button changes every instance. Stated in the guide and the details, and tested both ways.
16. **One colour function:** the view paints every body from `bodyColours`, the function the Node
    tests check (it uses `bodyColour` for each instance), so no test checks code the page does not
    run.
17. **`make -C wizard look-layout-selection`** makes the pictures into this record's folder; listed
    in CLAUDE.md's table.

## The reviewer's reload: an existing fault, on main as here

The reviewer saw the 3D view "never finish drawing" after a reload on the Layout step. Found on
Thu 2026-12-03 with a browser test (`test_the_view_draws_after_a_reload_that_follows_a_carried_lay`),
run on this branch and on the source of `origin/main`: after a reload that lands on the Layout
step, with three spacers stored (laid alone, carried, or not laid at all, alike), the stored lays
are taken up but **the view draws the plate with no instance on it** (0 coloured pixels in its
picture) and **the placement check is not run on the plate**: the instances have no footprint
boxes, so no outline, no handle and no messages, while the status line says every instance fits.
The parts' meshes have arrived in the page by then; the view was simply not told again after
they came, and the layout holds a placement check's answer with no footprints that it takes as
done, so nothing asks again (which moment of the opening leaves that answer was not pinned
down). A call to the view's `sync` draws every instance at once (633 coloured pixels on
this branch, 1,287 on main), and a forced check (a settings change) gives every footprint. The
next change of the layout (a click, a drag, a step left and entered again) does both. It is not a
fault of this branch and is not fixed here; it should be its own fix with a test that reloads on
the Layout step and waits for the instances to be drawn and checked. The browser test here
checks what this branch adds: the lays are kept, and the view draws them once told.

Fixed since, on its own branch: [layout-step-after-reload](layout-step-after-reload.md). The
browser test above now waits for every instance to be checked and drawn without telling the view.

## Targets missed

- None of the measured figures moved. The hold at the start of a drag on the real parts' plate
  stays above its quarter of a second, as before this change (below).
- Not measured: whether a person finds the selected-and-red instance easy to tell from the plain
  red ones; the pictures show it, and the owner decides.

## Measurements

`wizard/tests_browser/measure_layout.py`, 150 instances, Chromium in software, on a machine
shared with other builders (the files beside the pictures):

| Plate | Before (main): drag fps, hold at the start | After: drag fps, hold at the start |
|---|---|---|
| Real parts' mix | 18.6 and 19.1 fps; 262 and 277 ms | 19.7 fps; 281 ms (a first run, 9.8 fps and 662 ms, came while the machine was busy: its placement checks, untouched by this change, took a median 72 ms against 45) |
| 150 hubs of 150,000 triangles | 40.6 and 41.7 fps; 93 and 90 ms | 42.0 fps; 86 ms |
| 150 hex spacers | 44.4 and 51.6 fps; 223 and 131 ms | 45.8 fps; 217 ms |
| 150 L's nested by hand | 53.6 and 54.1 fps; 209 and 205 ms | 54.3 fps; 204 ms |

## For the owner to look at

- The selected-and-breaking-a-rule look ([pictures](../look/layout-selection-and-shared-orientation/README.md),
  "selected-breaks-rule"): the reviewer found it dull or pinkish under the white face patches,
  the selection shown mostly by the handle and the outline. Another choice would be the plain
  red body with the selection shown by outline and handle only.
- The three changed part colours: the mockup's slate blue, lavender and sky blue became sage,
  mauve and peach, so the first part of a plate is sage, the second mauve, the sixth peach, on
  the Parts step's pictures too.
- Alt-click was tried only in Chromium on Linux, never on a Mac or on Windows, where the system
  may take Option+Space, Alt+Space or Alt-drag for itself before the page sees it.
- Decision 10, Auto-orient of a selection never arranging.
- Decision 11, carried instances waiting beside the plate staying there.
- Decision 12, the orchestrator's ruling on arriving instances.
- The reload fault above, which wants its own fix.

## Suites

After the review's fixes (Thu 2026-12-03, about 12:20 PT): `make -C wizard test` twice, 1,415 Node
tests and 320 pytest, all passing each time; `make -C wizard test-browser` once under the lock,
362 passed. The new Node tests (arriving instances sharing the face; Auto-orient of a selection
arranging nothing) were seen failing before the code.

Before the review:

- `make -C wizard test NODE_TEST_FLAGS=--test-concurrency=2`, twice on the final code: 1,412 tests
  on Node and 320 in pytest, all passing, each time.
- `make -C wizard test-browser`, once on the final code under the browser lock: 358 passed, 9 of
  them new (`tests_browser/test_layout_selection.py`). An earlier run had one failure, the help's
  count of gestures, which now has six lines; it was corrected.
- The new tests seen to fail before the code: the item 30 tests in `tests/layout.test.js` (all but
  the Alt one, which describes the old behaviour) and `tests/layout-colours.test.js`; mutations
  by hand of `keepWaiting`, `besideStill` and the no-arrange rule each made a test fail.
