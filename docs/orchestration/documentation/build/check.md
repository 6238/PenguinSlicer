# Build record: the unit `check`

A unit of [the documentation's build plan](../../../plans/2026-12-21-documentation-plan.md),
built Mon 2026-12-21 on the branch `build/doc-check`, from the integration branch with the
skeleton in it. The design is the details' "The documentation check" in
[the design's details](../../../specs/2026-12-21-documentation-design-details.md#the-documentation-check).

## What was built

- **`contracts/scripts/check_docs.py`**, standard library only, with the ten rules of the details
  (words, quotes, bold, links, coverage, figures, glossary, order, help, scene) and one more fault
  kind, `sources`, for a product file the check reads that is gone. It imports `CONTRACTION_RE`,
  `RETIRED_PHRASES_RE` (made from `RETIRED_PHRASES`), `NOT_THE_CONNECTORS_WORDS_RE`, `GROUP_RE`,
  `NAME_RE`, `CODE_RE`, `kinds`, `section`, `_kind` and the JavaScript and Python literal readers
  (`_literals`) from `check_user_words.py`. It copies nothing.
- **`--only <id> …`**, which reads the whole tree and keeps the faults of the named sources. The
  ids are page ids, help ids and `scene`.
- **`--self-test`** over **`contracts/scripts/fixtures/docs/`**: a small tree in the repository's
  shape. It holds 9 page sources with their hand-written rendered pages, 2 help texts with their
  module, and one tiny file for each product file the check reads. The tree must pass clean. Then
  88 plantings are laid over it in memory, one at a time, and each must be found under its rule
  and in its file, or (for the cases that must pass) not refused. Three `--only` cases follow.
  Nothing is written to disk.
- **`front/tests/test_docs_check.py`**: runs the self-test and prints its time through
  `capsys.disabled()`, one line in the quiet run. `join` adds the full run.

## How a writing unit runs the check on its own pages

From its own worktree, after rendering (the check reads anchors and links from the rendered
pages, so render first):

```
make -C ROOT/docs/user render
python3 ROOT/contracts/scripts/check_docs.py --only <page id> <page id> <help id> …
```

For example, `python3 ROOT/contracts/scripts/check_docs.py --only print-parts errors step-send`.

- A clean run prints `ok` and exits 0. Otherwise it prints one line for each fault, then exits 1:
  `<file>:<line>: <rule>: <what to do>`.
- `<file>` is the source to fix: `docs/user/pages/<page>.md` or `docs/user/help/<id>.md`. A fault
  found in a rendered page is reported at the line of its page source.
- An id that is neither a page nor a help text stops the run with a message and exit 1.
- **Coverage faults that belong to no single page** are reported at the help text that names
  the screen. One example is a screen no reference page marks. To see them, include those help
  ids in `--only`, or run the check whole.
- **The errors page's missing names** come as one fault for each kind, listing every name still
  to cover. On the stubs that is 146 codes, 10 cases and 6 standings.
- **A quote that matches nothing** gets the nearest sentence the product shows, with its file and
  line, when one is close.
- The `sources` faults (a product file the check reads is gone) are kept whatever `--only`
  names.

## Choices settled that the spec left open

1. **Where the product's text is read (rules 2 and 3), by the orchestrator's two rulings.** Quotes
   and bold names read the same places:
   - the wizard's `**/*-sentences.js`, `sentences.js` and `service-words.js`;
   - `geometry/errors.js`, `preview/preview-errors.js` and `panel/steps.js`, whose step names
     appear nowhere else;
   - `wizard/src/index.html`'s visible text and its `title`, `aria-label`, `placeholder`,
     `value` and `alt`. Next, Back, Profile, Infill, Walls, Supports and Brim appear only
     there;
   - every `.js` under `onshape/src`;
   - `front/src/penguin_front/plain_pages.py` and `errors.py`, and the slice service's and the
     relay's `errors.py`;
   - the printer connector's `telling.py`, `connection_check.py`, `__main__.py`, `run_loop.py`
     and `delivery/connector/connector.py`;
   - the `message`, `remedy` and `hint` of `contracts/examples/**/*.json`;
   - the quoted sentences of `contracts/error-report.md` and `contracts/wizard-front-server.md`.

   By a third ruling, the places are found by rule wherever a rule exists, so a new file needs no
   new entry. Every `*-sentences.js`, `errors.js` and `*-errors.js` anywhere under `wizard/src`
   is read, and every `.js` under `onshape/src` at any depth (`open/open-sentences.js`, with
   **Connect** and **Sign in with Onshape**, among them). Only files without a naming rule are
   listed one by one: `sentences.js`, `service-words.js`, `panel/steps.js`, `index.html`, the
   Python modules and the two contracts. The list is `SENTENCE_FILES` and `SENTENCE_GLOBS` in
   the script. A listed file that is gone
   is a `sources` fault. Every literal of these files is read, but docstrings and comments are
   not. The first argument of a `log.write` is an event name of fewer than three words, so it
   never makes a pattern. Scanning all of `wizard/src` (1.5 MB) was measured as too slow for the
   time target.
2. **A quote may be one sentence, or a run of consecutive sentences, of a sentence the product
   shows**, as well as the whole of it. Writers quote "Cannot reach the printer." from a message
   of two sentences. Each piece is a sentence the product truly shows, so this cannot pass a
   false quote. The three-word minimum holds for each piece.
3. **The relay's optional parts** (`'…offline[ for {minutes} minutes| for a while].'`) are read as
   alternatives, so either form matches. A `[…]` without `|` or `{` is read as itself.
4. **Placeholders** `${…}`, `{…}` and `<…>` match 1 to 60 characters with no sentence end. A dot
   inside "bracket.stl", "0.6 mm" or "7.6 MB" is not a sentence end. A stop followed by a space
   or the end of the quote is. Held by the plantings "a file name filled in a sentence" and "a
   sentence of a new errors file of the wizard", and tried on the real "Orca has nothing thinner
   for a 0.6 mm nozzle."
5. **Text is normalised on both sides:** spaces made single, the no-break space as a space, curly
   apostrophes as straight ones, and `**` and Markdown escapes removed from a quote. A typographic
   double quotation mark in a source is a `words` fault, since a curly quote would escape the
   quote rule.
6. **Bold names** match any text of the same places with at least one literal word, without the
   three-word minimum.
7. **The codes a user can act on (rule 5)** are of two sources:
   - every code named under "Every code and its kind", in its tables and in its prose (the
     connection check's six codes, for example);
   - every key of the relay's `CODES`, since the contract says every `delivery.*` code is one
     the user can act on, but `delivery.request_too_large`.

   Codes are left out when their table Note begins "Never shown" or "Nothing:". That makes 146
   codes. A mark may also name a code outside that set (one of the service's kind, or a code
   never shown) without a fault: only a name that is no code at all is refused. Rows under "To be
   built" are not read.
8. **The other coverage sets:**
   - cases are `CASES` with `NEEDS_RESTART`;
   - states are `PRINTER_STATES` without the keys of `OF_BEFORE`, and naming `heating` or
     `failed` is a fault that says why;
   - standings are `STANDINGS`.

   A `screens` mark on a page outside the reference pages is a fault.
9. **Figures:** `FIGURES` maps each of the skeleton's 14 keys to a file, a regular expression
   (`_constant(NAME)`, which reads `7_200`, `50 * 1024 * 1024` and the chained `A = B = 20`), a
   divisor and a unit. The figure written is the last number in its table cell before the mark.
   Every row is read on every run, so a rename is noticed. Every key must be on the limits page.
   The constants used:

   | Key | Constant |
   |---|---|
   | `max_instances`, `max_parts`, `part_bytes` (÷ 1,048,576) | `MAX_INSTANCES`, `MAX_PARTS` and `MAX_PART_BYTES` in `wizard/src/geometry/constants.js` |
   | `sliced_file_bytes` | `MAX_SLICED_FILE_BYTES` in `front/…/sliced.py` |
   | `sliced_file_kept_h` (÷ 3,600) | `SLICED_FILE_KEEP_S` in `wizard/src/page-constants.js` |
   | `filaments_max` | `FILAMENTS_MAX` |
   | `profiles_max`, `name_chars` | `MAX_PROFILES` and `MAX_NAME_CHARS` in `front/…/configuration_formats.py` |
   | `nozzles_max` | `NOZZLES_MAX` |
   | `printers_per_connector`, `connectors_max` | `MAX_PRINTERS` and `MAX_CONNECTORS` in the relay's `printer_records.py` |
   | `history_kept` | `KEPT_ENTRIES` |
   | `news_window_h` | `NEWS_WINDOW_H` |
   | `part_wait_h` | `PLATE_UNUSED_H` |
10. **The glossary's first use:**
    - Terms are matched in any case, with plurals.
    - Headings, code, quotes, bold names and pictures are not read.
    - A term inside the label of a link to another page is not counted, since the label names
      that page.
    - The anchor wanted is the glossary page's rendered `h2` id for that term.
    - The contents, the missing-page page and the glossary itself are not held to the rule.
11. **IP addresses:** every IPv4 address in a page source or help text, code spans included, must
    be in a documentation range (a `words` fault), as in the scene. That is the design's
    security rule. Loopback is not excepted in the scene, as the spec says.
12. **The words rule skips the words quoted after "Orca Slicer:" or "The printer says:"** up to
    the end of that sentence, so Orca's contractions pass. Code spans, code blocks and link
    targets are not read by any rule. A quote inside a code span or a code block is no quote: the
    how-to writer's ruling, held by two plantings.
13. **Help texts:** the budget is read from the committed module, counting words as the renderer
    does. The last line is checked in the source.

## Figures measured

On the agent container (aarch64 Linux), Mon 2026-12-21, on the integration branch's stubs:

- The full run took 0.24 s wall time, process start included. It printed 40 faults: 23 coverage,
  14 figures and 3 quotes.
- `--self-test` took 0.31 s from the shell, and 0.40 s inside the front suite.
- `make -C front test`: 5,021 passed in 70.6 s (64.7 s on an earlier run). The passing run printed 78 lines.

## Tests added

- 88 plantings of the self-test, each named in `PLANTINGS`, and 3 `--only` cases. Among them,
  each fault the rulings asked for:
  - a bold name in none of the places, and a bold step name in none of them;
  - a quote inside a code span and inside a code block, which must pass;
  - lines of `__main__.py`, `run_loop.py` and `connector.py`, which must pass;
  - a name of `index.html`'s labels, of `panel/steps.js` and of `onshape/src`, which must
    pass.
- A hand mutation dropped `rule_figures` and `rule_scene`, and the self-test then failed on
  exactly their 9 plantings.
- `front/tests/test_docs_check.py`.

## Found wrong in the spec or the plan

- **The spec's sentence sources were too narrow** for rules 2 and 3: the step names, many control
  names, the geometry's and the preview's sentences, the Onshape panel's sentences and the
  connector's printed lines live outside them. Widened by the orchestrator's rulings (choice 1).
- **The contract lists only 39 of the relay's 76 `delivery.*` codes.** The rest are listed only in
  the relay's `CODES`, so rule 5 as written ("every code under 'Every code and its kind'") would
  have left the Send step's codes unchecked. The check reads the relay's table as well
  (choice 7). A relay code that is truly never shown needs a "Never shown" row in the contract
  (owned by `documents`). Otherwise `ref-more` must describe it.
- **`printer-models` holds three quoted labels** from the old guide ("Printed on", "Not yet
  printed on", "Slicing and download only"). These are names the page defines, not sentences the
  product shows, and the check refuses them. `ref-more` drops the quotation marks.
- The plan gives the time target as about two seconds. The run takes a tenth of that.

## Not finished

Nothing of the unit's list. The full run in `front/tests/test_docs_check.py` is `join`'s.
