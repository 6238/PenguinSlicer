# Phase 2 walked as a user by a script, with the real Orca

One walk as a user, on Sat 2026-11-28 at 08:53 to 08:54 Pacific, at two panel widths, 320 px
and 680 px, from adding parts to downloading the sliced file. The three components were
started as [Running phase 2 on one machine](../../../../../front/README-details.md#running-phase-2-on-one-machine)
says: the slice service with the pinned Orca 2.4.2 on its default address
(under the shared real-Orca lock), `make -C wizard build`, then the front server with the
development identity on its default address, and Chromium (Playwright's, headless) opening
`http://127.0.0.1:8600/`. The walk was driven by a script so that both widths take the same
path; every picture is the whole panel as the user sees it at that moment. The record of the
batch that made it is [closing-leftovers.md](../../records/closing-leftovers.md).

The path, the same at both widths:

1. The Parts step, empty.
2. Two real parts of the Popcorn Penguins' robot added from their STL files (Elevator Block
   Bottom Inner and Pulley v3), the block's quantity raised to 4, so that the slice lasts long
   enough (about 5.5 s) to refresh the page in its middle.
3. The Settings step, unchanged.
4. The Layout step, the five instances placed by the page.
5. The Preview step: the slicing card while the real Orca slices.
6. The page refreshed in the middle of the slice: it comes back on the Preview step, says the
   plate was still slicing when it left, and follows the slice again.
7. The result, with the layer preview drawn on the real sliced file (344 layers).
8. The Send step with its one button.
9. Download pressed: the browser saves the file, 4,231,873 bytes, and the notification reads
   "Downloaded the sliced file of 5 instances (4.2 MB)."
10. Back on the Parts step, the pulley's quantity raised to 2.
11. The Send step's circle pressed: the page stays on Parts and says "Preview first: the plate
    is not sliced yet." The old file is not offered.
12. The Preview step's circle pressed: the new pulley is placed and the six instances are
    sliced again.
13. The Send step for the new slice.
14. Download pressed again: 4,324,472 bytes at 320 px and 4,324,122 at 680 px (the second
    pulley sits in a slightly different place), "Downloaded the sliced file of 6 instances
    (4.3 MB)."

The page wrote no error of its own at either width. The walk found one defect, which is fixed
in the same pull request: on its first try, step 12 placed the second pulley over the middle
of a block, the page's placement check passed it, and the slice service refused the plate as
"elevator-block-bottom-inner #1 and pulley-v3 #2 are closer than 5 mm." (decision 4 of
[the record](../../records/closing-leftovers.md#decisions-made)). The pictures here are of the
walk after the fix.

Each picture is beside the mockup's picture of the same step where the mockup has one; those
are the pictures the wizard's builders took of
[the mockup](../../../../mockups/print-wizard/index.html) for their own comparisons, kept in
the folders beside this one. The mockup's parts are its own made-up ones, so the plates
differ; the layout, elements, wording and colours are what to compare. The mockup has no
picture of a refreshed page, of a Send step held back, or of a plate sliced again; those rows
show the walk alone.

## 320 px

| Step | The walk | The mockup |
|---|---|---|
| 1. Parts, empty | ![](320-01-parts-empty.png) | ![](../wizard-4/320-empty-mockup.png) |
| 2. Parts, two parts listed | ![](320-02-parts-listed.png) | ![](../wizard-4/320-listed-mockup.png) |
| 3. Settings | ![](320-03-settings.png) | ![](../wizard-5a/320-step-mockup.png) |
| 4. Layout | ![](320-04-layout.png) | ![](../wizard-5b/320-fit-mockup.png) |
| 5. Slicing | ![](320-05-slicing.png) | ![](../wizard-6/320-slicing-mockup.png) |
| 6. Refreshed mid-slice | ![](320-06-refreshed-mid-slice.png) | none |
| 7. The result | ![](320-07-result.png) | ![](../wizard-8/320-result-mockup.png) |
| 8. Send | ![](320-08-send.png) | ![](../wizard-8/320-send-unpaired-mockup.png) |
| 9. Downloaded | ![](320-09-downloaded.png) | ![](../wizard-8/320-download-mockup.png) |
| 10. Quantity raised | ![](320-10-parts-quantity-changed.png) | ![](../wizard-4/320-listed-mockup.png) |
| 11. Send held back | ![](320-11-send-held.png) | none |
| 12. Sliced again | ![](320-12-result-again.png) | ![](../wizard-8/320-result-mockup.png) |
| 13. Send, new slice | ![](320-13-send-again.png) | ![](../wizard-8/320-send-unpaired-mockup.png) |
| 14. Downloaded again | ![](320-14-downloaded-again.png) | ![](../wizard-8/320-download-mockup.png) |

## 680 px

| Step | The walk | The mockup |
|---|---|---|
| 1. Parts, empty | ![](680-01-parts-empty.png) | ![](../wizard-4/680-empty-mockup.png) |
| 2. Parts, two parts listed | ![](680-02-parts-listed.png) | ![](../wizard-4/680-listed-mockup.png) |
| 3. Settings | ![](680-03-settings.png) | ![](../wizard-5a/680-step-mockup.png) |
| 4. Layout | ![](680-04-layout.png) | ![](../wizard-5b/680-fit-mockup.png) |
| 5. Slicing | ![](680-05-slicing.png) | ![](../wizard-6/680-slicing-mockup.png) |
| 6. Refreshed mid-slice | ![](680-06-refreshed-mid-slice.png) | none |
| 7. The result | ![](680-07-result.png) | ![](../wizard-8/680-result-mockup.png) |
| 8. Send | ![](680-08-send.png) | ![](../wizard-8/680-send-unpaired-mockup.png) |
| 9. Downloaded | ![](680-09-downloaded.png) | ![](../wizard-8/680-download-mockup.png) |
| 10. Quantity raised | ![](680-10-parts-quantity-changed.png) | ![](../wizard-4/680-listed-mockup.png) |
| 11. Send held back | ![](680-11-send-held.png) | none |
| 12. Sliced again | ![](680-12-result-again.png) | ![](../wizard-8/680-result-mockup.png) |
| 13. Send, new slice | ![](680-13-send-again.png) | ![](../wizard-8/680-send-unpaired-mockup.png) |
| 14. Downloaded again | ![](680-14-downloaded-again.png) | ![](../wizard-8/680-download-mockup.png) |

What the script saw at each width, step by step, with the files' names and sizes, is in
[walk-320.json](walk-320.json) and [walk-680.json](walk-680.json) (their times are in UTC).
The script itself is [walk.py](walk.py); its opening comment says how to run it again.
