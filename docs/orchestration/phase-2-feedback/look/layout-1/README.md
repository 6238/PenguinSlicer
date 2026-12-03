# Batch layout-1: the Layout step's rotation handle and its live red

Pictures of the whole panel at 320 px and 680 px wide, seen from above, made by
`wizard/tests_browser/look_layout_turning.py` (run with this folder as its argument after
`make -C wizard build`), taken again Thu 2026-12-03 at about 01:20 Pacific, after the final
review's rounds 1 and 2 for the wizard, so they show the screens as now built: the status line
above the view and the red messages under it ([wizard-r1](../wizard-r1/README.md)). The two
pictures of the group's turn at 680 px came out the same as before and were not changed. They
show feedback items 11 and 13 of [the owner's feedback](../../../../phase-2-review-feedback.md);
the record of the batch is [records/layout-1.md](../../records/layout-1.md). The parts carry
their files' names ("inner-spacer"), as a part added from a file does.

| Pictures | What each shows |
|---|---|
| `320-turn-one-before.png`, `680-turn-one-before.png` | One instance of the real part Elevator Block Carriage selected, the pointer on the handle. The dashed line follows the part's own outline; the handle sits just outside it, joined by a stem |
| `320-turn-one-during.png`, `680-turn-one-during.png` | The same, held half way through a turn of 60°: the part, its outline and the handle have turned together about the part's own centre; the readout says the orientation |
| `320-turn-one-after.png`, `680-turn-one-after.png` | Let go at 60°: the handle is where the pointer left it and the outline has the same shape as during the turn; the part has not moved from its place |
| `320-turn-group-before.png`, `680-turn-group-before.png` | Three instances of the real part Outer Clamp selected together, with one handle outside their outlines |
| `320-turn-group-during.png`, `680-turn-group-during.png` | Half way through a turn of 45°: the three turn about the middle of their centres like one rigid piece |
| `320-turn-group-after.png`, `680-turn-group-after.png` | Let go at 45° |
| `320-drag-red-during.png`, `680-drag-red-during.png` | An instance of the real part Inner Spacer held mid-drag over the other: both are red while the status line above the view, red in its own place, names them, before any drop; the red message under the view says the same (at 680 px it is below the fold) |
| `320-drag-red-back.png`, `680-drag-red-back.png` | Still held, dragged back to where it was: the colours and the green status line above the view are back at once |

The frame rate and the hold at the start of a drag at 150 instances, measured with
`wizard/tests_browser/measure_layout.py` before and after the change, are in
`frame-rate-before.json` and `frame-rate-before-2.json` (two runs before) and
`frame-rate-after-4.json` (after); the record compares them.
