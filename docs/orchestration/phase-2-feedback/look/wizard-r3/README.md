# The final review, round 3: the wizard's changed screens

Made by `make -C wizard look-wizard-r3` on Thu 2026-12-03 02:03 PT, the built page served by the
fake front server, at panel widths 320 and 680 px. [index.html](index.html) shows each state at
both widths. Record: [wizard-r3](../../records/wizard-r3.md).

| Picture | What it shows |
|---|---|
| `320-layout-held-before.png`, `680-layout-held-before.png` | The Layout step with the Spacer and the Bracket too close: the status line red, both instances red, no panel line |
| `320-layout-held-line.png`, `680-layout-held-line.png` | The same after a click on the Preview tab: the panel line, "Layout first: …", drawn over the top of the step on the panel's white with a hairline under it. The header, the status line and the view are where they were in the picture before (the plate summary is under the line) |
| `320-layout-held-long.png`, `680-layout-held-long.png` | The same line with its reason doubled, to show a line of several rows: it still hangs over the step, and nothing under it moved |

The line goes at the user's next press or key, or after 8 seconds; a press on what it covers
reaches what is under it, so a press on the view at once takes the instance or the rotation
handle under the pointer.
