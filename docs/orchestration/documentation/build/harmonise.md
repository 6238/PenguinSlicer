# Harmonising the user documentation (Mon 2026-12-21, branch `feature/docs-site`)

One pass over the 26 pages and 18 help texts after the four writers' content-review fixes
merged, to make them agree with each other and with the product. Each disagreement was settled
from the code, not by majority. Under [the rulings](../reviews/content-review-rulings.md); the
writers' own records are [howto.md](howto.md), [ref-steps.md](ref-steps.md),
[ref-more.md](ref-more.md) and [help-texts.md](help-texts.md).

Every rendered output under `front/src/penguin_front/docs_pages/` and the help texts' module
`wizard/src/help/screen-help-texts.js` changed with its sources and is not listed again below.
No screen of the wizard changed, so no picture needs retaking.

## 1. Printer type

**The code.** A printer type is a model. The Settings step's field is "Printer type" with one row
per model (`wizard/src/sentences/settings-sentences.js:12`, `wizard/src/settings-choice.js:102-108`,
rows from `slicedModels`). Under For download in the Printer menu each row is a model, and "a
printer type for download is one entry for each model" (`settings-choice.js:110-117`). The task
Add a printer type for download asks for Model, Nozzle and Flow, but refuses a second entry of the
same model ("<model> is already under For download.", `wizard/src/sentences/config-sentences.js:67`)
and is full when every model is there ("For download already holds every printer type PenguinSlicer
offers.", line 59; `wizard/src/config/for-download.js:58-67`, `offeredModels` and `allAdded` count
models). The one on-screen form of the pair is `PRINTER_TYPE_AND_NOZZLE`, "Bambu Lab H2S, 0.6 mm
High Flow nozzle" (`config-sentences.js:70-72`), and the code names the pair "printer type and
nozzle" throughout (`plate-target.js`, `send-choice.js`, `opening.js`). The slice service's
catalog has 9 printer types and 57 printer types and nozzles. `wizard/src/plate-target.js`'s
`{printer, nozzle_flow}` is the catalog's row of a printer type and nozzle, not a printer type.

**Chosen.** The glossary's meaning stands: a Bambu Lab model as PenguinSlicer slices for it, 9 on
offer. No second word: the pair is "a printer type and nozzle", as the code and the glossary's
entry already say ("parts are sliced for a printer type and one of its nozzles"); a new term would
be a word the screens never show.

**Changed:** `docs/user/pages/print-parts.md` (the definition "a model with a nozzle size and flow"
replaced; "For a printer type under For download, download is the only choice"),
`docs/user/pages/set-up-a-printer.md` (the same definition, now "with the nozzle to slice for"),
`docs/user/help/config-add-download.md` (definition as the glossary's, "listed with one of its
nozzles"), `docs/user/help/step-send.md` ("of another printer type" for "another model").

## 2. Reporting a problem

`when-something-goes-wrong.md#reporting-a-problem` exists. Every page that quotes "Tell
PenguinSlicer developers what you were doing when it happened." or sends the reader to report a
problem now links that anchor: `advanced-settings.md`, `configuration-area.md`, `errors.md`,
`preview-step.md`, `printer-connector.md`, `signing-in.md` (each linked the page's top or had the
anchor missing).

## 3. Message colours

**The code.** Every message (`message()` in `wizard/src/panel/telling.js:42-49`) is one shape on
every step: a white box (`background: var(--panel)`) with a 4 px coloured bar on its left
(`wizard/src/css/panel.css:223-227`); `.msg.info`, the informing kind, has the accent's blue bar.
The expired message is `info` on the Preview step (`panel/preview-step.js:227`) and on the Send step
(`panel/send-step.js:374`); a printer removed by another user on the Layout step is an `info` note
drawn as a message (`layout.js:435`, `panel/layout-step.js:185`). The grey lines that remain
(`send-choice.js:185`, the nozzle flow not reported; the Layout step's "Checking the layout…"; the
printer details' older ending) are hint lines in muted text, not messages.

**Chosen.** Blue informs, on every step. **Changed:** `when-something-goes-wrong.md` (Grey →
Blue, the box and bar described once for all steps, the Send-step paragraph removed),
`send-step.md` ("as on every step" for the claim that other steps use grey), `preview-step.md`
(the expired message is blue), `layout-step.md` (the removed-printer note is a blue message).
`errors.md` already said blue.

## 4. Stop following

**The code.** Against the current front server the printer details hold no Stop following:
`drawTail` hides it whenever the printers list is read (`wizard/src/panel/printer-icon.js:221-222`);
the print card offers it (`panel/print-card.js:192-196`) to anyone who sees the card once the
print has gone quiet (`printing.js:331`, `printing.js:394`). **Found:** `watch-a-print.md`,
`errors.md`, `printer-status.md` (which points to the print card) and `send-step.md` already agree.
Nothing changed.

## 5. The upload refusals on the Parts step

**The code.** An upload's refusal carries `UPLOAD_REMEDIES`' remedy (`slice/src/penguin_slice/
service.py:106-113`, set at line 387), each ending "add it again" (the too-large one "add the
pieces"); "send a new slice" and "slice again" are the remedies of a slice
(`slice/src/penguin_slice/errors.py:33`, 74-83). **Changed:** `parts-step.md` quotes the six upload
remedies as `errors.md` does (in code spans where the documentation check reads no sentence source
for them) and drops the explanation that the Parts step speaks of slicing.

## 6. The connection check's sentence for a refused access code

**The code.** `pair` asks for no access code; the access code is changed only on the printer's
screen in the configuration area, with **Change** beside **Access code**
(`wizard/src/sentences/printers-sentences.js:63-64`). The connector's sentence told the reader to
type it again when running `pair`.

**Fixed, test first.** `delivery/connector/tests/test_connector_connection_check.py`
(`test_the_login_failing_first`: the sentence names no `pair`, names the printer's touchscreen and
the printer's screen in the configuration area with Change; failed before the fix), then
`delivery/connector/penguin_delivery_connector/connection_check.py:261-265`:

> The printer refused the access code. Read the access code on the printer's touchscreen. Then, in
> PenguinSlicer, open the printer's screen in the configuration area, press Change beside Access
> code and type it there.

`check_user_words.py` prints ok; `make -C delivery test` 4071 passed. No contract example carries
the sentence (`contracts/examples/connector-relay/telemetry-connection-checked.json` holds only the
step and reason). `delivery/README-details.md` (the connection check's table) quotes the new
sentence. Left as they are: `delivery/tests/previous_connector/connection_check.py` (the connector
as released, a frozen copy) and the dated records under `docs/specs/` and `docs/orchestration/`.

**Pages:** `printer-connector.md` (the login row quotes it; the paragraph that apologised for the old
sentence, which also split the table in two, is gone), `run-the-printer-connector.md` and
`errors.md` quote it with only the H2S's menu and Save added.

Not changed, for the owner to weigh: the sentence for a login that failed otherwise still says
"Run `<pair>` again; if it goes on, turn the printer off and on." `errors.md` advises running the
check again there.

## 7. The pictures' manifest served at `/docs/assets`

**The code.** `docs._read` took its kinds from the wizard pages' `pages._KINDS`, `.json` among
them, so `manifest.json` answered at `/docs/assets/manifest.<hash>.json`.

**Fixed, test first.** `front/tests/test_docs.py`
(`test_only_the_stylesheet_and_the_pictures_are_assets`: the real manifest answers 404, and a
folder holding every other kind yields only the stylesheet and the picture; failed before), then
`front/src/penguin_front/docs.py` (`ASSET_KINDS = {".css", ".png"}`, line 56, used at line 121; the
module's docstring says so). The front server now holds 42 assets: the stylesheet and 41 pictures.
`front/README-details.md` (the per-process read: 42 assets; the hash rule: `docs.ASSET_KINDS`; the
manifest no asset) and `docs/plans/penguin-slicer-plan.md` (the backlog row "The pictures'
manifest served among the documentation's assets", now done, removed). The dated build records
that state 43 (`documents.md`, `serving.md`'s 40) are records of their day and stay.

## 8. Figures on more than one page

Checked against the code; the limits page's table is held to the code by the documentation check's
figures rule and was the cross-check.

| Figure | Where | Code | Result |
|---|---|---|---|
| 150 instances, 25 parts | limits, parts-step, step-parts | `MAX_INSTANCES`, `MAX_PARTS` | agree; step-parts said "150 copies", now instances (point 9) |
| 7.5 MB a part | limits, parts-step, errors | `MAX_PART_BYTES` | agree |
| 60 s an upload | parts-step | `UPLOAD_ATTEMPT_TIMEOUT_S` 60 | agree |
| Two hours a sliced file, whichever is later | limits, glossary, preview-step, send-step, step-preview, when-something-goes-wrong, errors | `SLICED_FILE_KEEP_S` 7200 | agree |
| 12 hours news of an ending | limits, glossary, printer-status, send-step, watch-a-print, print-parts | `NEWS_WINDOW_H` | agree |
| 12 hours work kept | limits, getting-started, signing-in, print-parts, when-something-goes-wrong, preview-step | `PLATE_UNUSED_H` | agree |
| 4 s, 20 s, 15 s, 5 minutes, 1 s to 1 minute (retrying) | when-something-goes-wrong, parts-step, errors, limits, preview-step | `ROW_SLOW_S`, `RETRY_QUIET_S`, `RETRY_LONG_WAIT_S`, `RETRY_TOTAL_S`, `RETRY_FIRST_WAIT_S`, `RETRY_MAX_WAIT_S` | agree |
| Two minutes until offline | limits, printer-status, printers-section, printer-connector, run-the-printer-connector, send-step, watch-a-print, when-something-goes-wrong, errors | the relay's offline rule | agree |
| 40 s until a print goes quiet; at most 40 s for an exact ending | send-step, watch-a-print, printer-status | `STALE_AFTER_SECONDS` 40, `EXACT_WITHIN_S` 40 | agree |
| About every ten seconds a report during a print | send-step, watch-a-print | `SYNC_PRINTING_SECONDS` 10.0 (`run_loop.py:87`) | watch-a-print said "every ten seconds", now "about" as send-step |
| 24 hours before a quiet print is given up | send-step, printer-status, errors | `FOLLOWED_FOR_S` | agree |
| Within a minute, thirty seconds (a stop) | send-step | `print_stop_lapse_s` 60 | agree |
| 1 minute / 2 minutes (what-to-do's last line) | when-something-goes-wrong, errors | `outage-model.js` | agree |
| 10 minutes (an access code handed over; an addition followed) | when-something-goes-wrong, printers-section, errors, limits | `CONNECTION_CHANGE_KEEP_S` 600, addition resent for 600 s | agree |
| 15 s, the three values | printers-section said "about 30 seconds" | `values_wait_s` 15.0 (`delivery/relay/penguin_delivery_relay/contract.py:189`, `printer-form.js:39`) | printers-section now 15 seconds |
| 15 s, an IP address answering at an addition | limits, printers-section, set-up-a-printer, errors | the addition's address check | agree |
| 6 s, the pairing code's offer | printers-section, set-up-a-printer said 6; printer-connector said "every few seconds" | an offer every six seconds (`__main__.py:556`) | printer-connector now 6 seconds |
| 15 minutes a pairing code | limits, glossary, printers-section, set-up-a-printer, printer-connector | the relay's code life | agree |
| 30 s, a printer notice | printer-status | `printer_notice_after_s` 30.0 | agree |
| Four slices and prints | limits, preview-step, errors | `MAX_STREAMS_PER_USER` 4 | agree |
| 240 s a slice | preview-step | `PLATE_SLICE_TIMEOUT_S` 240 | agree |
| 300 kB, Put back from a file | limits, configuration-area | `MAX_FILE_BYTES` 300 × 1024 | agree |
| 5 mm, 12 mm with supports | limits, layout-step, built-in-profiles, errors, when-something-goes-wrong | the placement rules | agree |
| 100 saves, 20 filaments, 20 profiles, 40 characters | limits, glossary, config-history, config-add-filament, config-add-profile | the limits' keys | agree |
| Two minutes idle before a reload | when-something-goes-wrong | `RELOAD_IDLE_S` 120 | agree |

## 9. Terms the glossary gives one meaning

- **The line under the step tabs**: "the panel line" (getting-started, when-something-goes-wrong,
  and its picture's description) and "the line under the tabs" (parts-step, settings-step) now say
  the glossary's term; getting-started links it at first use. The Layout step's status line is a
  different thing and keeps its name.
- **Panel**: Onshape's own is "Onshape's right panel" in prose (parts-step, send-step, signing-in);
  signing-in no longer calls Onshape's right panel "the panel". The headings "In Onshape's panel:
  Connect" and "In Onshape's panel" keep their published anchors.
- **Plate**: the quoted "change the plate and it starts again" (preview-step) and "You had sent your
  plate" (send-step) are each followed by a clause saying the parts are meant.
- **Qualified codes**: printer-connector's bare "the code" on pairing is "the pairing code".
- **Instance**: step-parts' "150 copies" is "150 instances".
- **Notification**: the glossary said it "appears over the panel"; the code puts it in the step's
  flow at the top and clears it when the step changes (`wizard/src/index.html:64`,
  `panel/panel.js:221`). The glossary now says so, as when-something-goes-wrong does.
- **The printer's touchscreen / the printer's screen in the configuration area**: printer-connector's
  quoted serial-number line is now followed by its clause. Every other bare "the printer's screen"
  is inside a quoted product message under a page's or a row's clause.
- The three cards, the summary and the Onshape sense of instance: no page used them another way.

## 10. Other contradictions found

- printer-connector's apology paragraph sat inside the connection check's table, so the last two
  rows rendered as text; the table is whole again (point 6).
- print-parts said "For a printer type, download is the only choice", true only of a printer type
  under For download (point 1).

## Suites

`check_docs.py` ok; `make -C docs/user test` 80 passed, `render-check` current;
`make -C front test` 5253 passed (and again after the last page change); `make -C delivery test`
4071 passed; `make -C wizard test` Node 2,356 and tools 472 passed; `make -C onshape test` 103
passed and the contracts' checks ok.
