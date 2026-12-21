# Build record: the unit `ref-more`

The writing unit of [the documentation's build plan](../../../plans/2026-12-21-documentation-plan.md)
that owns nine reference pages, built Mon 2026-12-21 on `build/doc-ref-more`, with
`feature/docs-site` merged in once (as the coordinator allowed) to run the documentation check.

## What was built

Every page whole, every stub anchor kept, rendered with `make -C docs/user render`; the render
check is current and `python3 contracts/scripts/check_docs.py --only <page>` prints `ok` for each.

| Page | Words | What it covers |
|---|---|---|
| `configuration-area` | 2,316 | The gear and who may open it, the band and the sections at each width, the six rules of moving between screens, leaving with changes, saving and its retry, the three conflict messages, a configuration that cannot be used, the History (entries, Download, Put back, Put back from a file with its questions and refusals), Download and Put back from a file believed in Onshape's panel. Mark: `screens config:history/entries`. |
| `printers-section` | 3,962 | The rows and every status line and amber line, a printer's screen (name, the three values asked of the printer connector and why, changing the access code or IP address with every result line, the nozzles and the fitted-nozzle lines), a printer connector's screen, Add a printer connector, Add a printer with every result, For download and its task, removal questions, the model lines, limits. Mark: six `config:printers/*` screens. |
| `filaments-section` | 2,503 | A filament's section and its catalog lines, Add a filament, a profile's screen, a setting PenguinSlicer no longer has with Drop this setting and the refusal at Preview, Add a profile, Remove this profile, a profile's advanced settings (values shown, per-flow fields, what cannot change, ceilings, temperature note). Mark: five filament screens. |
| `printer-connector` | 3,233 | What it is and why (access code kept off the server), what it needs, its file and code fetched at each start, the three commands, every screen line, the connection check's six steps with their sentences, `status` output and what each `PenguinSlicer:` line means, the settings folder and why it holds access codes, limits, its log. |
| `printer-models` | 2,881 | The two modes and what they change, per-family steps (anchors of the redirect kept), if a print does not start, the models list (unchanged lines), model reading and fault codes without descriptions on X1, P1, A1, two-nozzle printers, nozzle sizes and flows, the H2S's 0.8 mm nozzle, first prints on a new model. |
| `built-in-profiles` | 7,356 | The PETG guide rewritten as reference (written by a sub-agent from the old guide and checked against `configuration-default-2.json`; reviewed and corrected here): the profiles and Layers, the other built-in filaments, what they share, the flow limit, each profile's settings and reasons, costs, what is left out (the 0.8 mm nozzle among it), the tests that would settle open points. |
| `errors` | 7,959 | Every message by where it appears: adding parts (files, server checks, clicks in Onshape), the Layout step, a slice that fails, the Send step and a print (refused at once, while sending, cancel/stop, how a print ended), Not connected (every case), the configuration area, signing in, the printer connector's screen, warnings in amber with every standing, the service's words. Marks: `codes` (all 146 the check requires), `cases`, `standings`, `service-codes`. |
| `limits` | 1,345 | The table of the 14 figure keys with reasons, what each means in practice, other figures (spacing 5/12 mm, four streams, 15 s and 10 min of an addition, 300 kB, 15 min pairing code, 2 min offline, the retry waits). |
| `glossary` | 1,403 | The 27 terms, each defined standing alone, forward references linked. |

Removed: `docs/guides/bambu-lab-printer-ready.md`, `first-prints-on-a-new-model.md`,
`petg-profiles.md`.

## Choices settled

- **Every `delivery.*` code the relay can send is on the errors page**, not only the table rows of
  the contract, since the check reads the relay's `CODES` too. The six connection-check codes are
  on the page under the printer connector's screen.
- **Bold is only for a wizard string literal**, never a run-in heading: run-in labels became `###`
  headings or plain text (rule 3 refuses anything else).
- **The printer connector's own screen lines are written in code spans**, not quoted: they live in
  `run_loop.py`, `print_sighting.py`, `telemetry.py`, `__main__.py`, `looking.py` and
  `connector.py`, outside the check's sentence sources.
- **Sentences built from nested templates are paraphrased**, not quoted (the History's Put back
  question, the filament removal question, Add a filament's count line).
- **Each page opens with a short list defining every enforced term it uses**, so the glossary rule's
  first-use links come before any picture, bold name or quote that holds the term.
- The three model labels on `printer-models` are in italics, not quotes.

## Facts not confirmed in the code, and how they are worded

- The reasons in the limits table are not stated in the code; they are written as plain
  consequences (what the figure bounds), not as design intent.
- When `DOES_NOT_SLICE_FOR` shows rather than `CANNOT_SLICE_FOR` (a catalog model on a printer whose
  nozzles the catalog lacks, read from `printers-model.js`) is worded as such, not confirmed by test.
- "Shop did not answer." after about 30 seconds: the wizard's guide says 30 s, the relay waits 15 s;
  the page says "about 30 seconds".
- The temperature-note example figures (270, 230 to 260 °C for Generic PETG) and the setting-limit
  example (300 on an A1) are illustrative values in real sentence forms.
- `built-in-profiles`: that none of the four PETG profiles has been printed is stated as of when the
  settings were chosen; the part-cooling fan claims beyond G-Flex's override were not checked.

## Found wrong elsewhere

- **`check_docs.py` crashes** (`ValueError`, not a fault line) on any dotted quad with a leading
  zero, such as a firmware version `01.08.03.00`: `_addresses` calls `ipaddress.ip_address` without
  catching it. Worked round on `printer-models` by ending each sentence on the version; the check
  unit should catch the error or skip leading-zero groups.
- `built-in-profiles` cites three Chief Delphi addresses holding the word "team" in their paths; the
  check does not read link targets, so they pass.

## Pictures wished for

None beyond `pictures.json`. A picture of the printer connector's window (terminal) would help
`printer-connector`, but it is not a screen of the wizard, so the pictures command cannot take it.

## Tests and suites

No tests added (a writing unit). `make -C docs/user test`: 61 passed. `render-check`: current.
`check_docs.py --only` on each of the nine pages: `ok`.

## The content reviews applied (Mon 2026-12-21, on `build/doc-fix-ref-more`)

Under [the rulings](../reviews/content-review-rulings.md), every blocking, must-fix and should-fix
finding of [the cold reader's review](../reviews/cold-reader-review.md) and
[the voice and audience review](../reviews/voice-and-audience-review.md) that falls on the nine
pages. built-in-profiles and errors were each rewritten by a sub-agent with the rulings and that
page's findings, and reviewed here.

### Blocking and must-fix findings

| Finding | What was done |
|---|---|
| B1 "Tell PenguinSlicer developers" with no way to do it | Every page of this unit that quotes the service's words, or said "whoever looks after PenguinSlicer", links the how-to page "When something goes wrong". Its section `#reporting-a-problem` does not exist yet on this branch (the renderer refuses an anchor the target lacks), so the links go to the page's top; once the how-to writer's section merges, point them at `when-something-goes-wrong.md#reporting-a-problem`. |
| B2 "Loses nothing" without its condition | limits now states both conditions from the code: work no open tab has used for 12 hours is removed (`PLATE_UNUSED_H`), and a different person signing in clears it (`storage.js`). |
| B3 "The printer's screen" in two senses | Glossary entry "printer's touchscreen"; every page of this unit says the printer's touchscreen for the device and "the printer's screen in the configuration area" for PenguinSlicer's page; quoted product messages that say "the printer's screen" are followed by a clause naming the touchscreen. |
| B4 "Printer type" two meanings, no how-to route | Glossary entry rewritten from the code (below); printer-models gives the P2S owner the four steps of Add a printer type for download. The how-to pages (other writers) must conform. |
| B5 The login line of the connection check | Read from the code: `pair` asks nothing (`cmd_pair` has no prompt); the access code is changed only in PenguinSlicer, on the printer's screen in the configuration area with Change. printer-connector and errors quote the line and then say so. The connection check runs in `status` only; the glossary and printer-connector no longer say `pair` runs it. The product's own sentence (`connection_check.py`, the login step) still tells the reader to type the code when running `pair`: a product fault, reported to the orchestrator. |
| M1 Robots | built-in-profiles: every robotics word, part name and forum citation removed; parts named by shape. |
| M2 Definition blocks | Removed from limits, configuration-area, printers-section, filaments-section, printer-connector, printer-models and errors; each term's first use links the glossary; the glossary entries were made to stand alone. |
| M3 Project dialect for "not tried" | "believed", "standing", "span", "bound", "simulated printer" gone from the nine pages; each caveat kept in plain words ("Nobody has tried this yet"). |
| M4 Sentences with several subordinate ideas | The cited sentences of printers-section, filaments-section, configuration-area and printer-connector rewritten. |

The should-fix findings on these pages (S1 length of built-in-profiles, S2 "When it worked", S3 "stands" and noun-of forms, S4 passives, S5 builders' words: wizard, deploy, token, tab's memory, pixel widths, S6 the six rules as a design list, S7 unmarked labels, S8 Layers, S10 errors' paraphrased rows and empty cells, S12 code, S13 the printer connector's screen, S22/S23 the glossary, S25/S26/S29 errors) and the plain minor ones were applied.

Figures: built-in-profiles 7,356 words before, 5,094 after; errors 7,959 before, about 12,950
after. errors grew because every row now quotes the whole message and remedy, and every error,
refusal and warning quoted on another page is on it. The slice service's own sentences and the
upload remedies are outside the check's sentence sources, so errors shows them exactly in code
spans; adding `slice/src/penguin_slice/*.py` to the check's `SENTENCE_FILES` would let them be
quoted. parts-step still quotes "send a new slice" where the server's upload remedies say "add it
again" (`service.UPLOAD_REMEDIES`).

### Declined

- **N2, renaming the headings "The rows" and "Removing" of printers-section, and the run-the-printer-connector headings:** those headings' anchors are the agreed ones a help text or a published address may use, and a rename needs a redirect row in `redirects.json`, which no writing unit may edit. Kept; the text under them now says what they hold.
- **N4, "classroom":** kept, since Onshape's own accounts are companies and classrooms and the reader sees that word in Onshape.

### The glossary's final wording, which the other writers conform to

- **printer type:** "A printer type is a Bambu Lab printer model as PenguinSlicer slices for it, such as the Bambu Lab X1 Carbon: its build volume and the Orca Slicer profiles for its nozzles. PenguinSlicer offers 9. Every printer you add is of one printer type, and parts are sliced for a printer type and one of its nozzles. Under For download you can list a printer type with no printer behind it, to slice for a printer PenguinSlicer does not send to." (From the code: `PRINTER_TYPE_AND_NOZZLE`, "every printer type PenguinSlicer offers" counting one per model, the summary's "Bambu Lab H2S · …" for a printer type, and the catalog's 9 printer types.)
- **printer's touchscreen:** the screen on the printer itself; never "the printer's screen" alone. PenguinSlicer's page is "the printer's screen in the configuration area", then "its screen in PenguinSlicer".
- **panel:** PenguinSlicer itself, the column with the steps and the header, the same in Onshape's right panel and in a Chrome tab; Onshape's own is always "Onshape's right panel".
- **plate:** the printer's build plate only; some product messages say plate for the parts printed together, and the pages say "the parts".
- **The cards:** slicing card (Preview step, a slice running), print card (Send step, a print going, seen by everyone in the Onshape group), last-print card (Send step, how your last print ended).
- **Codes:** always qualified: access code, pairing code, error code; the printer connector's program is "its code" only as "code id".
- **instance:** a copy of a part PenguinSlicer places; an Onshape assembly's instance is "an instance in an Onshape assembly".
- **line under the step tabs:** the one line below the step tabs, for why a step will not let you on and for the retry message; the three lines from Settings on are **the summary**.
- **Message colours:** the code draws informing messages in blue (`.msg.info`, the panel's accent),
  not grey; errors says blue, and the how-to page "When something goes wrong" must agree.
- New entries: badge, connection check, error code, For download, last-print card, line under the step tabs, Not connected, notification, pairing code, panel, plate, print card, printer's touchscreen, Put back, slicer, slicing card, summary.
