# The final review, round 1: the wizard's changed screens

The built page at panel widths of 320 px and 680 px, whole panel, made by
`make -C wizard look-wizard-r1` on the fake front server. [index.html](index.html) shows each
state at both widths. Record: [final-review](../../records/final-review.md), section "Round 1,
wizard", and [wizard-r1](../../records/wizard-r1.md).

| Pictures | What they show |
|---|---|
| `320-layout-held.png`, `680-layout-held.png` | The Layout step while a drag is still held: Spacer #2 pressed and moved onto Spacer #1. The status line above the view is red in the red message's style (red left edge, pale red ground, bold red words) and names the problem at once; the view is where it was before the press. At 320 px the red message under the view is already written (at 680 px it is below the fold). |
| `320-layout-problem.png`, `680-layout-problem.png` | The same after the release: nothing above the view changed, so the view and the handle are where the pointer left them. |
| `320-layout-messages.png`, `680-layout-messages.png` | A click on the red status line brings the messages under the view into sight: "Fix this before Next:" and the red message with its Arrange button. |
| `320-layout-fixed.png`, `680-layout-fixed.png` | Arrange pressed: the status line green, the same height, and "Arranged 3 instances." under the view (below the fold at 680 px). |
| `320-layout-not-sliced.png`, `680-layout-not-sliced.png` | Back on the Layout step from the Preview step on a plate the check holds (here the line is set directly, since the race a quick tab click wins cannot be staged on demand): the red message and, under it, "Not sliced: the layout needs a change first." |
| `320-parts-scrolled.png`, `680-parts-scrolled.png` | The Parts step with eight parts, the list scrolled to its end and the last quantity raised to 150: the red message "157 instances are too many to print together." stays in sight, pinned at the top of the panel's body over the list. |
