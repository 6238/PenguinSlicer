# Build record: the unit `join`

The unit after the eight parallel units of
[the documentation's build plan](../../../plans/2026-12-21-documentation-plan.md), built Mon
2026-12-21 directly on the integration branch `feature/docs-site`, from `9baa25e9` (every parallel
unit merged).

## What was done

1. **The documentation check passes whole** (`python3 contracts/scripts/check_docs.py` prints
   `ok`; it printed 15 faults on the merged branch). Each fault fixed at its cause:
   - **The words rule and "beside it".** `check_user_words.py`'s placing words hold a bare
     "beside it", right for an error report's one sentence, but a page says "the round handle
     beside it" or "a click beside it" of a screen's parts: 11 of the 15 faults. In
     `check_docs.py` a bare "beside it" is now a fault only in a sentence that names a computer
     or the printer connector (`BESIDE_IT_RE`, `ABOUT_THE_COMPUTER_RE`, `_sentence_at`, with
     sentence breaks at a stop, colon or semicolon, a blank line or a list item's start). Every
     other placing word ("computer beside", "near the printer", …) is a fault wherever it stands,
     as before. `check_user_words.py` is unchanged.
   - **"Onshape" at a line's end.** `GROUP_RE`'s look-behind takes one space after "Onshape"; a
     wrapped list item put "Onshape" at a line's end and "  group" on the next
     (`settings-step.md`). The words rule now lets "group" pass when "Onshape" and only spaces
     come before it (`ONSHAPE_BEFORE_RE`).
   - **The crash on a firmware version** (`ValueError` from `ipaddress` on `01.08.03.00`): a
     dotted number with a group that has a leading zero is no address, and is skipped.
   - **Rule 10 and the scene's JSON keys**: already skipped by `NAME_RE` as `check` built it; the
     merged scene printed no fault. A self-test case now holds it.
   - **Real faults in pages**, fixed in the page:
     - `index.md`: the contents page linked the glossary 8 times (seven term links in its opening
       paragraph). The terms are now defined in plain words there, and the glossary is linked once,
       from the list, as the order rule asks.
     - `send-step.md`: "filament sources" came before the glossary link; the sentence now says
       "where it can feed filament from", so the first use is the link.
     - `settings-step.md`: "2 settings changed from Structural" is built by
       `CHANGES_BOX_TITLE` from a count, a plural and a name, so it is no sentence the check can
       match; the page now says what the heading holds and gives the example without quotation
       marks.
     - `run-the-printer-connector.md`: "the `printer-connector` folder beside it", in a sentence
       that names the new computer, became "its `printer-connector` folder". The only
       remaining "beside it" in a sentence naming a computer.
   - Self-test cases added, each seen failing with the rule reverted by hand: the printer
     connector placed beside it (fault); the computer placed beside it in a list item (fault); a
     screen's part beside it, twice (none); "beside it" with the computer named in the sentence
     before (none); a firmware version with leading zeros (none); "Onshape group" across a
     wrapped list item (none); a JSON key `group` in the scene (none).
   - `NEVER_USED_RE` is now one constant of `check_docs.py`, used by rules 1 and 10 and imported
     by the pictures command (`docs_pictures.py`), whose own copy matched 6238 inside a longer
     number and not "FRCs". The pictures unit's record offered this.
2. **The full check in the front suite**: `front/tests/test_docs_check.py` gains
   `test_the_whole_documentation_passes_the_check`, which runs `check()` over the checkout and
   prints its time.
3. **Every picture taken again** with the help icon in the header
   (`make -C wizard docs-pictures`: 41 taken, 41 written, 0 refused, 64.9 s with the build), and
   **two pictures added**, both cheap with the scene as it is:
   - `help-overlay`, the help overlay open over the Parts step, on `getting-started` under
     "Getting help" (reach `help_overlay`: the help icon pressed, the dialog open with its title);
   - `send-plate-clear`, the plate-clear line above Send, on `print-parts` after the paragraph
     about that line (reach `send_plate_clear`: the Send step, cropped to the line and the
     button).

   Both are rows of `docs/user/pictures.json`. `CHECK=1` afterwards: 41 taken, none differing.
   The 41 pictures are 4,454,206 bytes together; the largest is `history-file-question.png` at
   172,465 bytes (budgets 300,000 and 8,000,000).
4. **Every page rendered again** (`make -C docs/user render`), and `render-check` is current.
   `published.json`, `order.json` and `redirects.json` are unchanged.
5. **The joined test** `together/tests/test_browser_docs.py`, on the shared servers. Its sentence:
   only a real browser and the real front server together show the policy at work. The built
   wizard's help link (from the Parts step's help text, `/docs/parts-step?from=help`) opens a new
   tab; the page's answer carries the page policy; the browser fetches the stylesheet and both
   pictures under their hashed names, applies the stylesheet (rules read, the column's
   `max-width` set) and draws every picture (each `complete` with a natural width), with no
   console error; and the front server writes `docs_page` with `page` `parts-step` and `from`
   `help`. Shown failing by hand: with `img-src 'none'` in the policy, it fails on the missing
   picture fetch. The link's `target` and `rel` are left to the wizard's browser test, which
   holds them.
6. **Two defects of the merged whole, not of any one unit, fixed:**
   - `docs/user/tests/test_export.py` failed two tests: the export copied the pictures command's
     `manifest.json` among the assets (it merged after `serving`). `export.py` now copies `*.css`
     and `*.png` only, as the front server reads them.
   - `wizard/tests/python/test_docs_pictures.py`'s test of `CHECK` left a
     `docs-pictures-check-*` folder in the system's temporary folder on every run of the
     wizard's suite; it now removes it.

## Decisions

- **The "beside it" rule keys on the sentence, not on the paragraph.** A paragraph about the
  printer connector may also say "the caret beside it"; a sentence that names a computer or the
  printer connector and holds a bare "beside it" is refused, which may refuse an innocent one
  (it did once, in `run-the-printer-connector.md`, reworded rather than narrowed further). The
  rule errs towards refusing.
- **A leading-zero group is ignored, not reported:** it is a version, never an address Python
  reads, and the brief allowed either.
- **The joined test reads the printed `docs_page` line**, not the log folder's file, which the
  spec names. The printed line is the same `Log.write` line; the shared front server writes its
  log folder only at its flush interval or its stop, and a test on the shared servers stops
  neither. Reading the folder would need servers of its own for one line.
- **The help overlay's picture uses the empty Parts step**, the first screen a reader meets; at
  480 px the sheet covers the right of the panel, which shows how it sits.
- The pictures command's `CHECK=1` keeps its scratch folder, as built (the command prints where);
  only the test's copy is removed.

## Figures, on the merged branch

On the agent container (aarch64 Linux, 8 CPUs by its cgroup's quota, 12 GiB), Mon 2026-12-21
between 12:30 and 13:30 Pacific, other sessions of other projects running (load about 2.5):

| Suite | Result | Time |
|---|---|---|
| `make -C front test` | 5,252 passed (84 lines printed) | 58.4 s |
| `make -C wizard test` | Node 2,356 passed (7.6 s); tools 472 passed (18.4 s) | 26.0 s wall |
| `make -C onshape test` | 103 passed, the five contract scripts ok | 1.8 s |
| `make -C delivery test` | 4,071 passed, 160 deselected, 3,757 subtests | 43.6 s |
| `make -C slice test` | 2,950 passed, 29 subtests | 38.9 s |
| `make -C deploy test` | 483 passed | 1.9 s |
| `make -C docs/user test` | 80 passed | 0.6 s |
| contract scripts | `check_user_words.py`, `check_to_be_built.py`, `check_no_old_name.py` and each `--self-test`, `make_nesting_plates.py --check`, `make_settings_bounds.py --check`: all ok | under 1 s each |
| `check_docs.py` | `ok`; `--self-test` `ok` | 0.36 s; 0.40 s |
| `make -C wizard test-browser` | 528 passed | 284.1 s |
| `make -C together test` | 18 tests: three whole runs, two of them with 2 failures in `test_browser_printer.py` (below) | 131.8 s (2 failed), 85.6 s (all passed, the first run's seed 1766327727 again), 201.3 s (2 failed, seed 2114624807) |

Inside the front suite the full check takes 0.6 s and the self-test 0.7 s. The new joined test
takes about 0.3 s of call (1.2 s of setup when it starts the shared servers and Chromium).

**The browser suite's time.** 284.1 s for 528 tests, against about 230 s recorded before this
feature: a finding to state, but not one this feature's code explains. Its three new browser
tests (`test_screen_help.py`) take about 1.7 s run alone (the `help` unit's record). To compare on
the same machine at the same hour, `main` (`a1a9d199`, copied out with `git archive` into a
scratch folder and run with this worktree's wizard environment, then removed) ran the same suite
right after: 525 passed in 402.4 s, at a load of about 4.9 from other sessions, where the
feature's run had about 2.5. The machine's load moves the figure by minutes; this feature adds
its few seconds. Neither run reproduces 230 s; confirming the figure needs a quiet machine.

**The joined suite's failures: not caused by this feature, the code the same on `main`.** In two
of three whole runs, `test_a_user_pairs_slices_sends_and_follows_the_print_to_the_last_print_note`
and `test_a_second_printer_added_from_the_page_takes_a_send_while_the_first_prints` failed the same
way: the plate was sliced for a 0.2 mm standard nozzle while the simulated printer reports its
0.6 mm High Flow nozzle, so Send stayed off with "Shop H2S has a 0.6 mm High Flow nozzle. Fit the
0.2 mm standard nozzle." Run alone, and in the first run's order again, they pass. The cause, read
in the code: the page takes the plate's target and nozzle the moment the printer first appears in
the printers list (`plate-target.js`, `settleTarget` and `createPlateTarget`); when the printer's
first report, which names its nozzle, has not reached the relay yet, `defaultNozzle`
(`printer-choice.js`) falls back to the printer type's first nozzle, 0.2 mm standard, and
`settleTarget` then keeps that stored nozzle for good, since the type offers it. On a busy machine
the report comes after the listing. A wait in the test for the reported nozzle was tried
(`bda3ba2e`) and did not cure it, because the nozzle is chosen before the wait; it was reverted
(`f490ca66`). Every file involved (`wizard/src/printer-choice.js`, `plate-target.js`,
`settings-choice.js`, `printer.js`, `together/joined/`, `together/tests/test_browser_printer.py`,
`delivery/`) is identical on `main`, and `CLAUDE.md` records the second printer's test failing once
there with its cause not found. It is a fault of the page a real user can meet (a printer added and
a plate started before its first report: the plate is sliced for the smallest nozzle), so the fix
is the wizard's, a nozzle chosen by default while the printer's was unknown following the printer's
report once known, and it is left to the owner's decision, not made here. The joined suite was not
run on `main` itself: that needs a second checkout with its own environments, and this unit works
in one worktree.

## For the content reviews and the review of the whole

- **The export:** `make -C <root>/docs/user export OUT=<empty folder>`, a folder outside the
  checkout. It writes the 26 pages, `assets/` (the stylesheet and 41 pictures), `READING-ORDER.txt`
  and `help-texts.txt`. For the cold reader, remove `help-texts.txt` from the copy. Tried here
  into a scratch folder, then removed.
- Pages changed by `join` (the voice review reads them as they are now): `index`,
  `getting-started` (a picture), `print-parts` (a picture), `send-step`, `settings-step`,
  `run-the-printer-connector`.
- The riskiest checks changed by `join`, for the review of the whole to mutate: the "beside it"
  sentence rule (`_sentence_at`, `ABOUT_THE_COMPUTER_RE`), the "Onshape" line-break pass
  (`ONSHAPE_BEFORE_RE`) and the leading-zero skip in `_addresses`.
- `make -C wizard docs-pictures CHECK=1` ran clean here (41 taken, none differing).
- Untracked `slice/tools` in the worktree is the link to the main checkout's Orca, made before
  this unit, never committed.

## For `documents`

- The joined suite now holds eighteen tests (`CLAUDE.md`'s `together/` row says seventeen;
  `together/Makefile`'s comment says fifteen).
- `CLAUDE.md` and the front server's details: the front suite now runs the full documentation
  check (`test_docs_check.py`), not only its self-test.
- The pictures are 41, with `help-overlay` and `send-plate-clear`.

## Found wrong in the spec or the plan

- **Rule 1 as the details give it** ("the connector's placing words", imported) was too broad for
  pages: the error report's list holds a bare "beside it". Narrowed in the check (above).
- **Merge order** missed one pair: `pictures` merged its `manifest.json` after `serving`'s export
  and its test, and neither unit's suite ran with the other's files, so the export's tests broke
  only on the merged branch.
- **The joined test's "log folder"** (details, Tests table) is the printed line on the shared
  servers (Decisions).
- **The browser suite's "about 230 s"** could not be reproduced on this machine today, by `main`
  either (402 s under load); the plan's measure of this feature's cost needs a quiet machine.

## Not finished

- **The joined suite does not pass whole every time:** the two printer walks fail on a busy
  machine for the page's nozzle choice above, a fault outside this feature and the same on
  `main`. Its fix is a change of the wizard's behaviour for the owner to decide; until then the
  merge's "every suite passes" holds only on a run where the printer's first report comes first.
- Left in the system's temporary folder: six `docs-pictures-check-*` folders made before this
  unit, by earlier runs of the wizard's suite (the leak fixed above) and of `CHECK=1`; not this
  unit's, so not removed. This unit's own three were removed.
