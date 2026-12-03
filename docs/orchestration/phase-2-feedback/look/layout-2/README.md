# Pictures of batch layout-2: parts nested by hand (feedback item 14)

Taken Wed 2026-12-02 in headless Chromium by `wizard/tests_browser/look_layout_nesting.py`, at
panel widths 320 px and 680 px, the view seen from above, on the contract's parts. The record is
[layout-2](../../records/layout-2.md).

| Picture | What it shows |
|---|---|
| [320-nested-row-pass.png](320-nested-row-pass.png), [680-nested-row-pass.png](680-nested-row-pass.png) | Four L-shaped corners (60 mm, arms 10 mm) nested in a row, each one's outer corner in the last one's hollow, 5.5 mm apart between what is printed though their convex outlines overlap: "✓ All 4 instances fit the plate." and Next on. Before this batch every one of them was red. |
| [320-nested-pair-too-close.png](320-nested-pair-too-close.png), [680-nested-pair-too-close.png](680-nested-pair-too-close.png) | The same row with the third corner moved 1.5 mm into the second's hollow: only that pair is red, and the message names it with the distance between what is printed, "Corner #2 and Corner #3 are 4 mm apart; instances need 5 mm between them with supports off." |
| [320-arranged-corners.png](320-arranged-corners.png), [680-arranged-corners.png](680-arranged-corners.png) | The four corners after Arrange (the message's Fix button): Arrange packs convex outlines, so it sets them side by side and does not nest them; the plate passes. |
| [320-ring-pass.png](320-ring-pass.png), [680-ring-pass.png](680-ring-pass.png) | A spacer (40 by 30 mm) standing in the middle of a ring's hole (60 by 50 mm), 10 mm clear all round: it passes. |

The Layout view's figures (`wizard/tests_browser/measure_layout.py`, four plates of 150
instances), one run of each kept here: `frame-rate-before.json`, the code of batch layout-1
(spacing between convex outlines), and `frame-rate-after.json`, this batch's. The record gives
all six runs.
