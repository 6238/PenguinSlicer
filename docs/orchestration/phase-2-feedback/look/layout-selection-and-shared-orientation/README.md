# The Layout step's selection colour and the same face down for every instance of a part

Pictures of the whole panel at 320 px and 680 px wide, made by
`make -C wizard look-layout-selection` (`wizard/tests_browser/look_layout_selection.py` with this
folder as its argument) on Thu 2026-12-03 at 12:05 Pacific, after the review's fixes, in Chromium drawing in software, as on
a machine without a graphics card. They show feedback items 29 and 30 of
[the owner's feedback](../../../../phase-2-review-feedback.md); the record of the work is
[records/layout-selection-and-shared-orientation.md](../../records/layout-selection-and-shared-orientation.md).
The plate holds ten instances of four real parts from `contracts/examples/parts/real/`: three of
outer-clamp, three of inner-spacer, two of elevator-block-carriage and two of
clamp-plate-inner. The parts carry their files' names, as a part added from a file does.

| Pictures | What each shows |
|---|---|
| `320-one-selected.png`, `680-one-selected.png` | One instance selected among the ten: it alone is blue, lit and shaded, with its white face patches, its dashed outline and the rotation handle; the others keep their parts' sage, mauve, green and gold |
| `320-several-selected.png`, `680-several-selected.png` | One instance of each of the four parts selected: the four are the same blue, whatever their part; no patches, since more than one is selected |
| `320-selected-breaks-rule.png`, `680-selected-breaks-rule.png` | Two instances of one part 2 mm apart, both breaking the spacing rule: the unselected one is red; the selected one is a darker red, greyed by its white face patches, and carries the handle and the dashed outline; the status line and the red message name the problem |
| `320-lay-all-before.png`, `680-lay-all-before.png` | One of the two elevator-block-carriage instances selected, the pointer on the patch that stands it tallest; the pointer line says "Lay both on this face: 82.6 mm tall · Alt-click: only this one" |
| `320-lay-all-after.png`, `680-lay-all-after.png` | After the click: both carriages stand on that face. The one clicked no longer fitted where it stood and was moved to the nearest free spot, as a lay-down's rule says, with its green message; the other was stood up where it stood, keeping its own turn, and is now too close to an outer-clamp, so both are red with the usual message and Arrange. Nothing was moved or arranged by itself |

The view's frame rate and the hold at the start of a drag at 150 instances, measured with
`wizard/tests_browser/measure_layout.py` before and after the change, are in
`frame-rate-before.json` and `frame-rate-before-2.json` (the code of `main`) and
`frame-rate-after-1.json` and `frame-rate-after-2.json` (this change; the first run while the
shared machine was busy, its placement checks, which this change does not touch, half as fast
again); the record compares them.
