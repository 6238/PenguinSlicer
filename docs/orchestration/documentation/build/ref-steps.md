# Build record: the unit `ref-steps`

A writing unit of [the documentation's build plan](../../../plans/2026-12-21-documentation-plan.md),
built Mon 2026-12-21 on the branch `build/doc-ref-steps`. It wrote eight reference pages, rendered
them, and kept every anchor of their stubs.

## What was built

Each page is `docs/user/pages/<page>.md`, rendered to
`front/src/penguin_front/docs_pages/<page>.html`. Word counts are of the source, without its
comments (the generated table of advanced settings is not counted).

| Page | Words | What it covers | Coverage mark |
|---|---|---|---|
| `signing-in` | about 2,130 | Signing in in a tab, the failed-trip page and its four user sentences, Connect in Onshape's panel (blocked window, a failed window, a sign-in run out), a different person at the same computer, browsers and the Safari page, Sign out and the signed-out page, what the browser keeps and its consequences, the Onshape group menu in a tab, the Onshape group in the panel following the document, the configuration read again | none (no help text covers it) |
| `parts-step` | about 2,330 | The upload area and binary STL, the units switch and wrong units, clicks in Onshape (repeat clicks, a panel without a document), a part's row and its amber lines, what the layout remembers, a part still arriving (slow server, Onshape's three tries), Remove all parts and its question, the three limits with their sentences, the refusals table | `screens step:parts` |
| `settings-step` | about 2,000 | Filament, Printer (For download, Printer type with no printer), Nozzle, Profile with its two grey lines, the quick changes with their values, the warning that a change of filament or profile clears changes, the summary's three lines and the change details, the check of a profile, the Advanced settings button and the changes box, the H2S's 0.8 mm nozzle, the step's notifications | `screens step:settings` |
| `advanced-settings` | about 2,100 | The header and two tabs, the Filament tab's reading and its own-value choices, sections and the narrow and wide layouts, each control's kind, a changed setting, Reset and Reset all, refusals of typed values and the temperature note, settings kept per flow, settings not offered, Save as profile with every line and both conflicts, a profile holding a setting PenguinSlicer no longer has, and the columns of the generated table; the generated part stays under "Every setting you can change" | `screens advanced` |
| `layout-step` | about 3,150 | The view's controls as a table, the three view buttons, the pointer line, the view tips quoted whole, selection and its colours, laying on a face (Alt, patches, moves), parts arriving their best way, Auto-orient in its three cases, Arrange and its partial messages, the status line, the figures line, the lines under the view, every placement rule with its message and button, print the rest later | `screens step:layout` |
| `preview-step` | about 2,870 | The slicing card, no cancel, a slice that goes on without its page, what counts as a change, waiting states as a table, no room to wait, the result and the layer preview (controls, colours, the view tips), the two hours and the expired message, Slice again, the configuration changed, every kind of slice failure with its buttons, Turn on Supports and slice again, Details, coming back | `screens step:preview` |
| `send-step` | about 3,800 | The step's order, the printer choice and its outcomes, busy and free lines, models believed, no printer to send to, the nozzle's three lines, Print from and preselection, the plate-clear line, Send and Download, when Send is not offered (six states), the print card's track and stages, Cancel sending and Stop print, a print gone quiet, Stop following, the card of the last print, the three time forms, coming back during a print | `screens step:send` |
| `printer-status` | about 2,570 | Every state word with its state (the eleven of `PRINTER_STATES` but `OF_BEFORE`), Not connected and its link to the errors page, the badge and news, the printer details' opening and rows by state, the lines under any state, no printer, the last print's ending by case, the printer notice, the time forms, several printers | `states no_printer not_heard_from offline unreachable sending starting preparing printing waiting_for_person not_understood free` |

Pictures used, all from `pictures.json`, each kept on the page the stub gave it: `group-details`,
`parts-rows`, `parts-refused`, `settings-step`, `change-details`, `advanced-settings-tabs`,
`save-as-profile`, `layout-step`, `layout-problem`, `slicing-card`, `preview-result`,
`preview-failure`, `send-printer-choice`, `send-nozzle-held`, `print-card-printing`,
`last-ending-note`, `printer-details-printing`, `printer-details-several`. Their alt texts were
rewritten to describe the screen and to hold no enforced term, so an alt text never comes before a
term's first, linked use.

## Choices settled

1. **Bold only for a name that is a string literal of a sentence source.** Rule 3 of the check reads
   every `**…**`, so no bold is used for emphasis or for a list's lead-in. A control whose words live
   only in markup (`index.html`: Next, Back, the step tabs' names, Profile; `settings.js`: Infill,
   Walls, Supports, Brim) is written plain. A control whose words are built by a function
   (Send to Shop H2S, Go back to …, Slice for …, Lay out for …, Lay them the best way: …) is described,
   not bolded.
2. **Quotes only where the pattern has three literal words or more.** Short words of the product
   (Free, Sending, Not for PETG, +2 changes, Expand all, empty, Printer's value, Uploading…) are written
   plain, never in quotes. A sentence the code builds from several literals is quoted by piece
   (the view tips' first two sentences are two quotes, as the code holds them as two literals joined by
   `+`), or described.
3. **"group" alone never appears**, so the Orca word for the lists inside a section is written "smaller
   titled lists" and the Onshape group menu keeps its full name; the generated table's headings are the
   renderer's.
4. **The pages link the matching `errors` section** (at its stub anchor) and do not repeat the errors
   page's per-code lists: they quote the commonest messages and the remedies, and link for the rest.
5. **The printer details are described as built against a front server of stage 2** (a printers list):
   no pairing form, no Unpair, no access-code fields in the details; How to pair a printer opens Add a
   printer connector. The single-printer pairing form exists only against a front server of before and
   is left out, since no reader meets it now.
6. **The `How to update it` link** is described as opening
   `run-the-printer-connector#bringing-the-printer-connector-up-to-date`, the address the spec gives
   `docs-links.js`; in the code as built on this branch it still opens GitHub, until `help` lands.
7. **Instance in Onshape's sense** was reworded on `parts-step` ("a click on any placed copy of a part")
   so that "instance" keeps PenguinSlicer's meaning only.

## Facts not confirmed in the code, and how they are worded

- **Sentences of other components built outside the error modules** (the slice service's part
  refusals and slice failures, whose messages are written in `plate.py`, `mesh.py`, `slicer.py` and
  others; printer delivery's sentences, held as tuples in `errors.py`): not quoted. The pages quote the
  remedies held in `slice/src/penguin_slice/errors.py` `CODES` and describe the messages.
- **The slicer's time to check a layout after a refresh**: the wizard's guide gives up to about 0.7 s on
  one machine; the page says "usually well under a second".
- **The relay's stage words under the print card's track**: described ("the stage in more detail"), not
  quoted.
- **The printer's sentence for a fault and PenguinSlicer's note**: described, not quoted, since the
  guide's examples are not the relay's wording.
- **Whether a send through the printer connector of stage 2 has reached the H2S**: the writers' brief
  says none had at the time of writing and to check the log; no agent of this unit reads the log. The
  pages describe sending as designed and claim nothing seen.
- **The X1, P1 and A1 families, the P2S, two-nozzle printers, the 0.8 mm nozzle, a profile an Onshape
  group made, an AMS beyond its first slot, a stop while preparing or waiting, a print that fails by
  itself, the cases of Not connected and the forms of an ending**: each said plainly as unproven where
  the reader meets it (settings-step, advanced-settings, preview-step, send-step, printer-status).

## What the check unit must know

- **Sentence sources the details' rule 2 does not list, but these pages quote:**
  `wizard/src/geometry/errors.js` ("PenguinSlicer could not read this part's shape and did not add it."
  and its remedy) and `onshape/src/open/open-sentences.js`, re-exported by
  `onshape/src/onshape-sentences.js` ("Click a part in Onshape.", "PenguinSlicer was opened without a
  document.", "Your browser blocked the sign-in window.", "PenguinSlicer did not answer." and their
  remedies, "Onshape did not answer about the part you clicked, so it was not added."). Both are
  sentences a user reads; rule 2 needs them, or these quotes fail.
- **Bold names that are not in the wizard's sentence sources:** **Connect** (`open-sentences.js`) and
  **Sign in with Onshape** (`open-sentences.js` and `plain_pages.py`), on `signing-in`. Rule 3 reads only
  the wizard's sentence sources.
- **Placeholders that hold a decimal or a file name** ("0.6 mm High Flow", "bracket.stl", "9.1 MB",
  "352.7 mm (13.885 in)", "192.0.2.40"): rule 2 says a placeholder matches a run "with no sentence end".
  These quotes pass only if a sentence end means a full stop followed by a space or the end, not any
  full stop.
- **`CONFLICT_*` and `ADVANCED_FLOW_ONLY`** are ternaries of two template literals; each literal is
  quoted as its own sentence.

## Pictures wished for

None beyond the list. A picture of the Connect page in Onshape's panel would help `signing-in`, and one
of the view tips' box open would help `layout-step`; neither is needed.

## Tests and runs

No tests are added by a writing unit. Runs: `make -C docs/user render` (26 pages, no faults),
`make -C docs/user render-check` ("every output is current"), `make -C docs/user test` (61 passed).
`published.json`, `order.json` and `redirects.json` are unchanged. `contracts/scripts/check_docs.py` is
not on this branch yet, so the documentation check was not run; a scratch audit of the quotes, bold
names, words and enforced terms' first uses was run instead and removed.

## Found wrong in the spec or the plan

- The details' rule 2 leaves out the two sentence sources named above.
- The details' description of `printer-status` lists "Not connected" as one state; the code has two
  states behind it (`offline`, `unreachable`), and the coverage mark names both.

## Not finished

Nothing of the unit's list.
