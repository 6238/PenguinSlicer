# Build record: the unit `pictures`

A parallel unit of [the documentation's build plan](../../../plans/2026-12-21-documentation-plan.md),
built Mon 2026-12-21 on the branch `build/doc-pictures`.

## What was built

- **`wizard/tests_browser/docs_scene.py`**, the scene: a made-up world put in front of the fake
  front server by `attach(server, scene)`, which swaps the fake's request handler for a subclass
  (the fake itself is untouched). Every request under `/api/` is answered by the scene alone; one
  it does not answer is recorded in `scene.unanswered`, answered `404`, and refuses the picture.
  The page's own files are still served by the fake. The scene holds the user Sam Rivera, the
  other user Alex Chen, the Onshape group Quillmont Makers (and Fernwick Print Lab for the menu of a
  user in two), the printer connector Shop with Shop H2S and Lab P1S, addresses `192.0.2.41` and
  `192.0.2.57`, serial numbers and access codes of letters only, the parts bracket and pulley, the
  History's four entries, and states a reach turns on: a print going on, another user printing, a
  last ending, a printer that cannot be connected to, a slice running or failing with a gap,
  another user's save first, no printers, one-off answers.
- **`wizard/tests_browser/docs_pictures.py`**, the command: each picture of
  `docs/user/pictures.json` taken at its width, twice the density, on the clock fixed at
  Tue 2026-12-15 10:30 America/Los_Angeles; the check of each picture's text; the size budget;
  writing only changed files with `manifest.json`; `CHECK=1` into a scratch folder; `ONLY=`; one
  reach function per picture in `REACHES`.
- **The target `docs-pictures`** in `wizard/Makefile` (`build`, then the command, with `CHECK` and
  `ONLY` passed).
- **The `reach` column** of `docs/user/pictures.json`: each picture's key in `REACHES`.
- **All 39 real pictures** in `front/src/penguin_front/docs_pages/assets/pictures/`, replacing the
  stubs, and `manifest.json` beside them. Taken before the help icon exists.

## Choices settled that the spec left open

1. **The scene answers from the slice service's own catalog code**, loaded from `slice/src/`
   (`penguin_slice.catalog`, standard library only): the table of settings in format 2, the
   catalog's entries and the offered list. The browser suite's fakes hold one printer type and
   three filaments, under which Lab P1S read "PenguinSlicer cannot slice for a Bambu Lab P1S." and
   Add a filament showed one PLA, both untrue of the product. One catalog filament's values come
   from `contracts/examples/slice-http/filament-values.json`, since the code that works them out
   needs numpy. Error sentences are read from `front/src/penguin_front/errors.py` (by path) and
   from the slice service's `slicer.py` and `errors.py` (by `ast`), never written in the scene.
2. **The configuration** is the built-in default (`configuration-default-2.json`) kept by the
   browser suite's `KeptConfiguration` under Quillmont Makers, so a save, a conflict and another
   user's save behave as the front server's do.
3. **A plate starts on Lab P1S**, the first printer by name; every step reach chooses Shop H2S on
   the Settings step's Printer menu, as a user does.
4. **parts-refused** shows the page's own refusal of a file over 7.5 MB ("pulley-assembly.stl is
   7.6 MB. PenguinSlicer takes parts up to 7.5 MB, so it was not added."), read as "refused for its
   size".
5. **send-nozzle-held** chooses the Bambu Lab A1 kept for download: in the real catalog only the A1
   types have no High Flow nozzle, so neither scene printer can show that screen.
6. **The layer preview draws `wizard/tests/sliced/spacer-1.gcode.3mf`** (a hex spacer, 13 layers);
   the summary and the print say 13 layers to match. A sliced file of bracket and pulley needs the
   real Orca, which this build may not run.
7. **The text check.** It reads `innerText` of the body and every `title`, `data-tip` (the panel
   turns each `title` into its own tooltip's `data-tip`, `panel/tooltips.js`), `aria-label`,
   `placeholder` and field value. Rule 1 is `check_user_words.py`'s `CONTRACTION_RE`,
   `RETIRED_PHRASES_RE`, `NOT_THE_CONNECTORS_WORDS_RE` and `GROUP_RE`, plus "student", "mentor",
   "team", "FRC" and 6238. A name the scene does not hold is any name of a person, Onshape group,
   printer or printer connector in `contracts/examples/` and `wizard/tests/fakes/`, plus
   "6238 (Popcorn Penguins)", "Popcorn Penguins" and "FRC 1678", less the scene's own names. A
   serial number is a 12- to 16-character run of capitals and figures holding both (a release
   version excepted), or an example's serial.
8. **Orca's explanations are set aside.** Each setting's `explanation` from the table of settings,
   a tooltip in advanced settings, is taken out of a text before the check. Orca's words hold
   contractions, and the documentation check leaves Orca's words unread after "Orca Slicer:".
   Without this, three pictures were refused for "can't", "Don't" and "it's".
9. **The budget** is 300,000 bytes a picture and 8,000,000 in all, decimal.
10. **Window and crop:** 640 CSS pixels tall (pictures 960 by 1280 pixels, 640 by 1280 at 320),
    cropped to the panel, or to `#wiz-header` for `header`.
11. **The manifest** gives each PNG of the folder `bytes`, `pixels`, `sha256` and `wizard_src`
    (the hash of `wizard/src` it was taken from; `null` for a file the command never took).
12. **Settings for writing a reach:** `DOCS_PICTURES_HANG_GUARD_S` shortens the 60 s hang guard,
    and `DOCS_PICTURES_FAILED=<folder>` saves a screenshot where a reach stopped.
13. **The lost setting** of profile-lost-setting is `filament_ramming_parameters`, an Orca setting
    the real table does not hold (`pressure_advance`, the look target's choice, is in the table).

## What `join` and the orchestrator must know

- **Render at once after merging** (the plan's order): every page that shows a picture is stale,
  since each picture changed its bytes and height (960 by 600 stubs, now 960 by 1280).
  `make -C docs/user render-check` lists 14 pages here; this unit renders none.
- **Retake after `help` merges:** the header has no help icon yet, and add-printer-task still shows
  the old links to `/guides/`.
- **`manifest.json` sits among the pictures.** `serving`'s test that every picture used exists and
  every one is used must read `*.png` only. Its budget figures must equal choice 9.
- **`check`'s rule 10** reads every string of `docs_scene.py`. Two of them are the JSON keys
  `"group"` and `"groups"`, which `GROUP_RE` matches. The rule should skip name-like literals, as
  `check_user_words.py`'s `NAME_RE` does; otherwise the scene must spell those keys another way.
- **Two definitions of rule 1** exist until `check` merges: this command's (choice 7) and
  `check_docs.py`'s. `join` can make the command import `check_docs.py`'s.
- **The pictures are deterministic on this machine:** a full `CHECK=1` right after writing named no
  differing picture, twice.

## Figures measured

On the agent container (aarch64 Linux), Mon 2026-12-21:
- A full run of the 39 pictures: 25.1 s.
- All 39 pictures together: 4,237,538 bytes. The largest is history-file-question.png at
  171,775 bytes.
- `make -C wizard test`: Node 2,320 passed (about 7.9 s); tools 472 passed in 18.3 s (413 before
  this unit).

## Tests added

`wizard/tests/python/test_docs_pictures.py`, 59 tests:
- the scene's answer to each of 24 routes from its own data, its streams and its sliced file, a
  one-off answer, and five other requests refused and recorded;
- the scene attached to a real fake front server, refusing a route over loopback;
- the text check refusing each of 15 planted texts (each word kind, two private addresses, three
  foreign names, two foreign serials) and a forbidden label, and passing every name, address and
  serial of the scene;
- the foreign names drawn from the examples and never the scene's;
- Orca's explanation set aside, and a contraction beside it still refused;
- the attributes the page texts read;
- the budget refusing one picture over 300,000 bytes and all over 8,000,000;
- only changed files written, with the manifest; `CHECK` writing nothing in the checkout and naming
  the files that differ; the source hash;
- the make target; every picture's reach in `REACHES` and every reach used; no import of the four
  look targets recorded as broken.

**The end-to-end proof** is a one-off run (not committed) of the command's `take` over a reach that
planted a person's name of the examples, "FRC" in a title, "Ask an administrator" in an
`aria-label`, `192.168.1.41` in a field and a request the scene does not answer. The picture was
refused, naming all five. The first such run showed that tooltips were not read (choice 7).

## Found wrong in the spec or the plan

- The spec's scene cannot show send-nozzle-held: Shop H2S and Lab P1S both have High Flow nozzles in
  the real catalog (choice 5).
- "A part refused for its size" is ambiguous (choice 4).
- The preview of bracket and pulley needs the real Orca (choice 6).
- Rule 1 for pictures needs Orca's words set aside, as rule 2 already does for pages (choice 8).
- The spec's scene relies on the fakes' sample catalog. The pictures need the slice service's
  catalog (choice 1).

## Not finished

Nothing of the unit's list. The scratch folders of the runs are removed; no process of the unit is
running.
