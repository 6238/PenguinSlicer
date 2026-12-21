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
