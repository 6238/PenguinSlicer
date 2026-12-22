# The user documentation: the review of the whole build

The one review before integration of `feature/docs-site` at 03c3a6f6, with `origin/main`
(abd2bb4d) merged in, made Mon 2026-12-21 from 14:06 to 14:50 PT by the container's clock, by an
agent that wrote none of it. It covers the documentation site, the help icon and the help overlay,
the pictures, the documentation check, the deploy check's step and the fix of a plate's nozzle
chosen before the printer reports. Prose style and exposition are the cold reader's and are not
judged here. Nothing in the product was changed: every mutation was put back, and the tracked tree
is as it was (`slice/tools`, untracked, was there at the start and is left).

## Verdict

Ship after the must-fixes. Every suite passes in random order, the documentation site refused
every hostile request tried, nothing real is in a page or a picture, and 22 of 26 mutations were
caught. Two things published would be untrue on the day they ship: three pages and one help text
describe the nozzle rule of before the nozzle fix (M1), and one picture shows a help text the
product no longer has (M2). Both are changes to documentation sources and one retaken picture.

## Findings

| Id | Severity | What is wrong | Evidence | The smallest correct fix |
|---|---|---|---|---|
| M1 | Must-fix before ship | The pages describe the nozzle rule of before the nozzle fix, and no page states the new one. `docs/user/pages/print-parts.md:178-179` ("If the printer reports a nozzle other than the one you sliced for, **Send** stays off and the step says which nozzle to fit"), `docs/user/pages/printer-models.md:213-214` ("If it reports another one, the Send step holds the send and says which nozzle to fit") and `docs/user/pages/send-step.md:106-113` say so without a condition, and `docs/user/help/step-send.md:12` says Send stays off while the printer "reports a different nozzle from the one the parts were sliced for". As built, a nozzle PenguinSlicer chose (a preselected nozzle, the case of every plate whose user never opened the Nozzle menu, the how-to's own walk included) follows the printer's report: the nozzle chosen becomes the reported one, the parts sliced for the earlier nozzle no longer stand and are sliced again, and "Fit the … nozzle" is never shown. That line shows only for a nozzle the user picked, a nozzle kept across a change of printer on the Send step, and a plate stored before the fix. The nearest any page comes is `settings-step.md:65`, "sets the nozzle to that printer's usual one" | `wizard/src/plate-target.js:100-103` (`settleTarget`: a preselected nozzle is `defaultNozzle` at every settle); `wizard/tests/plate-target.test.js:84` (the row "a nozzle swapped": stored 0.6 mm High Flow preselected, the printer now reports 0.4 mm standard, the nozzle chosen becomes 0.4 mm standard); `wizard/src/send-choice.js:173-184` (`nozzleLineOf` compares the printer's nozzle with the nozzle chosen, which now equals it); `docs/orchestration/documentation/build/fix-nozzle.md`, "Parts already sliced". What the Send step draws after such a move was read from the code and its fast tests, not driven in Chromium | In `send-step.md` "The nozzle" and `settings-step.md` "Nozzle", say the rule once: a nozzle PenguinSlicer chose follows what the printer reports, and the parts are sliced again for it; a nozzle picked on the **Nozzle** menu stays, and then Send stays off with "Fit the … nozzle". Make `print-parts.md:178-179`, `printer-models.md:213-214` and `help/step-send.md:12` conditional on a picked nozzle or point to that section. Render, and run the documentation check |
| M2 | Must-fix before ship | The picture `help-overlay.png`, shown on "Getting started", holds the Parts step's help text of before the content reviews' fixes: "This step holds the list of parts to print, each with its quantity.", "In Onshape's panel, click a part…", "**Remove all parts** empties the list." The help text the product ships reads "Here you list the parts to print and how many of each you want.", "In Onshape's right panel…" and has no line on Remove all parts. `harmonise.md` says "No screen of the wizard changed, so no picture needs retaking"; the help overlay is a screen, and its text changed | `DISPLAY=:99 make -C wizard docs-pictures CHECK=1`, run twice: `help-overlay.png` differed both times (161,483 bytes committed, 156,257 retaken); both pictures read side by side. The committed one: `front/src/penguin_front/docs_pages/assets/pictures/help-overlay.png`; the source: `docs/user/help/step-parts.md` | `DISPLAY=:99 make -C wizard docs-pictures ONLY=help-overlay`, then `make -C docs/user render`, and commit the picture with the page it changes |
| S1 | Should-fix | No suite holds a rendered page's body, or the help texts' module's text, to what its sources render. The tests compare only the recorded hash of the inputs. A rendered page edited by hand (or taken from one side of a merge) passes every suite and would be published; so does a help text edited in the module. The design's Verification row "Each rendered page and the help texts' module equal their sources and inputs" is therefore not what the tests show | Mutation 17: "Fit the 0.6 mm … Send is off" changed to "Fit the 0.8 mm … Send is on" in `front/src/penguin_front/docs_pages/send-step.html`: `front/tests/test_docs.py` and `test_docs_check.py` 213 passed, `make -C docs/user test` 80 passed; only `make -C docs/user render-check`, which no suite runs, said "send-step.html differs from its sources". Mutation 18: a help text's sentence replaced in `wizard/src/help/screen-help-texts.js`: the help tests and `check_docs.py` passed. `front/tests/test_docs.py:416-424`, `wizard/tests/screen-help-texts.test.js:20-25` | Run the render check on the real tree in `make -C docs/user test` (one test that calls `render.main(["--check"])`; it took well under a second here), and have the front server's suite run it as it runs the documentation check |
| S2 | Should-fix | Which help text belongs to which screen is pinned for 4 of the 18 help ids (`step-parts`, `advanced-settings`, `config-pair`, `config-filament`); the browser test pins two. With the `screens` lines of `docs/user/help/step-layout.md` and `step-preview.md` swapped and rendered, the Layout step would show the Preview step's help text, and the documentation check and the whole Node suite pass. As built all 18 are right (printed from the module and walked in Chromium, below) | Mutation 2: `check_docs.py` ok, Node `pass 2361`. `wizard/tests/screen-help-choice.test.js:83-96` | One table in `screen-help-choice.test.js`: each of the 18 screen keys to its help id |
| S3 | Should-fix | `docs/user/pages/errors.md:358` says the ending of the last print is one "which the printer details keep for 12 hours". Past the 12 hours the printer details still show it, as one grey line, with no end; the page's own example "Last print failed Sat 3:12 pm (Alex Chen)." is that grey line. `docs/user/pages/limits.md:72-75` says it correctly, so the two pages disagree | `wizard/src/last-ending.js:160-167` (in the window the sentence in ink; past it `LAST_PRINT_ENDED` as a note) | "which is news for 12 hours; after that the printer details show it in a grey line" |
| S4 | Should-fix | Four pictures do not show what their descriptions say. `preview-failure`: the description names "Details" (`preview-step.md:187`, `errors.md:146`, `pictures.json:18`); the picture has **Turn on Supports and slice again** and **Back to Layout** only. `send-printer-choice`: "Print from" (`send-step.md:31`, `pictures.json:20`); the picture has no Print from row. `profile-advanced`: "a value per flow" (`pictures.json:40`); the picture shows the Filament tab with one field a setting and most of them empty. `preview-result` (and `configuration-changed`): the header reads "2 parts · 3 instances" and the line under the figures "3 instances", and the layer preview draws one ring | Each picture read; the descriptions in `docs/user/pictures.json` and the pages | Correct each description to what is shown, or change the scene so the picture shows it (a sliced file of the scene's three instances; a profile with a nozzle temperature for each flow) and retake |
| S5 | Should-fix | The pictures' text check is weaker than the design says. The design: the command refuses "a name or serial number not in the scene". As built it refuses a name only when a contract example or a fake holds it, so a name typed into the scene that is in no fake passes; it also passes an email address, a host name, a path, an IPv6 address, "popcornpenguins.com", "popcorn penguins" in lower case, and a serial number of figures only or in lower case. And no test holds the call: with the check taken out of `take()`, every fast test passes | The planted texts through `docs_pictures.text_faults` (table below). Mutation 21: `wizard/tests_browser/docs_pictures.py:358` replaced by `faults += []`: `tests/python/test_docs_pictures.py` 59 passed. `docs_pictures.py:100-109`, `142-184` | Refuse what the scene does not hold: every capitalised name pair and every word of a name field not among `scene.names()`; add an email, a host name and a path pattern; compare names without case. One fast test of `take()`'s check with a fake page that returns a planted text |
| S6 | Should-fix | `make -C wizard docs-pictures CHECK=1` names different pictures from run to run on one machine with the pinned Chromium: the first run named `help-overlay`, `panel-line-retrying`, `parts-empty`, `printer-not-connected`, `send-nozzle-held`; the second `advanced-settings-tabs`, `change-details`, `help-overlay`, `panel-line-retrying`. Only `help-overlay` is stale (M2); the others look the same and differ by 2 to 200 bytes. A reader of its list cannot tell a stale picture from noise, which is how M2 could pass | The two runs' last lines; `send-nozzle-held` and `panel-line-retrying` read side by side with the committed ones | Compare decoded pixels with a small tolerance in place of bytes, and name only pictures past it |
| S7 | Should-fix | `docs/user/help/config-printer.md:13`: "The Nozzle menu of the Settings step offers only the nozzles listed here". The menu also offers the fitted nozzle when it is not listed, and every nozzle of the printer type when none is listed | `wizard/src/settings-choice.js:159-161` | "offers the nozzles listed here and the one fitted now" |
| N1 | Note | The whole of the tests took about 1,490 s here on a machine shared with other work (load 4.4 to 8 on 8 CPUs), 901 s of it the wizard's browser suite and 213 s the front server's. The owner's standard is the whole in a few minutes; the suites were past it before this feature. What the feature adds is small: three browser tests each under 3.1 s (none among the 40 slowest), one joined test of 1.3 s on the shared servers, and 213 front tests in 6.6 s, the documentation check (0.8 s) and its self-test (1.4 s) among them | The table of suites below | None for this feature. The browser suite's 15 minutes is the defect to take up next: no second tier, shared page loads |
| N2 | Note | `wizard/tests_browser/test_printer_icon.py::test_the_badge_goes_once_seen` failed once in 17 runs here, and passed in the whole suite's run. It reads the fake front server's recorded reports right after the badge hides, before the page's `last_ending_seen` request has arrived. The test is main's, unchanged by this feature | The failing run: `['last_ending_badge_shown'] == ['last_ending_badge_shown', 'last_ending_seen']` at `test_printer_icon.py:232`; then 15 passes of 15 | Wait on the recorded request (an event), then compare |
| N3 | Note | A missing page is bounded in the log (`docs_not_found`, at most 64 characters, 600 lines an hour with `docs_page`). An address under `/docs/assets/` or `/guides/` that is not offered is not: each writes an `error` line with the whole path twice, 10 kB for a path of 5,000 characters, with no limit. This is how every not-offered address is logged on main, `/guides/<name>` included; nothing reaches Sentry (a request with no sign-in is counted, not sent) | The development front server's printed lines under the hostile requests; `front/src/penguin_front/sentry.py:380-381` | Cut the path in the `error` line of `front.no_such_request` to a fixed length; its own change |
| N4 | Note | `docs_page` and `docs_not_found` share one limit, so 600 requests for missing pages in an hour silence `docs_page` for the rest of it. `docs_page` with `from` `help` is the evidence awaited for the first use inside Onshape | 700 missing pages, then `GET /docs/glossary?from=help`: 600 lines in all, none for the page; `docs_lines_dropped` `count` 130 at the stop | A limit of its own for `docs_page`, or leave it and know it |
| N5 | Note | The help overlay marks a help line as sent before it is sent. A line over the page's four a minute, or one lost, is never sent again in that page load. Walking all 18 help texts in one minute of the page's clock sent four `screen_help_opened` lines; the `screen_help_link_followed` of the last was dropped | The walk in Chromium below; `wizard/src/help/screen-help-overlay.js:96-98`, `115-117` | Add the help id to the sent set only when `screenHelpLine` resolves true |
| N6 | Note | The deploy check's step `docs` reads the contents page and its stylesheet. A front server whose image lacked the pictures would start (the start needs only the contents page and the missing-page page) and pass the step. The Dockerfile copies `front/src` whole, pictures included, so this is not the case today | `front/src/penguin_front/deploy_check.py:209-238`, `docs.py:113-117`; `front/Dockerfile:34`; `.dockerignore` and `.railwayignore` leave out no folder of `front/src` (the pattern `docs/` matches no folder there: the pages are in `docs_pages/`) | Have the step also read one page's first picture |
| N7 | Note | The nozzle fix makes a preselected nozzle follow every change of what `defaultNozzle` gives, not only a first report. A printer object whose `nozzle` is null while its printer connector is connected (the relay writes the reading's nozzle over the record's, `delivery/relay/penguin_delivery_relay/service.py:1998`) moves a preselected nozzle to the first nozzle listed for the printer, and the parts already sliced no longer stand; before the fix a null could not move it. Whether a real printer ever sends a whole report without its nozzle is not known. A plate stored before the fix keeps the nozzle it has, the wrong 0.2 mm standard included, until its user picks one | `wizard/src/printer-choice.js:114-119`; the row "still nothing reported" of `plate-target.test.js:85` | None now; if the log shows it, keep a preselected nozzle while the printer reports none |
| N8 | Note | Coverage of codes is by the page's own `covers:` marks: the check holds that every code a user can see is named in a mark, not that the text under the mark says anything of it. Sampled: of the relay's 73 marked codes, the 55 whose message is one plain sentence are all quoted on the page | `contracts/scripts/check_docs.py:889-959`; a script over `delivery/relay/penguin_delivery_relay/errors.py` and `errors.md` | None needed |
| N9 | Note | During a deploy's overlap a new page's `/docs` link answered by a front server of before gets `404` `front.no_such_request` as JSON in the new tab. It ends with the overlap and was not tried here | Main's `app.py` has no `/docs` route | None |
| N10 | Note | There are 41 pictures, with the stylesheet 42 assets; `manifest.json` beside them is the 42nd file and is not served. `CLAUDE.md:268` names `docs/guides/how-to-pair-a-printer.md` as a code span, not a link | `ls`, `test_only_the_stylesheet_and_the_pictures_are_assets` | Make it a link |

## The suites

Each once, one at a time, in random order, `DISPLAY=:99` (Xvfb was running),
`PLAYWRIGHT_BROWSERS_PATH=~/.cache/ms-playwright`. The environments were made new in the review
worktree (`make -C front install`, `make -C wizard sync`, `make -C delivery install`,
`make -C slice sync`, `make -C deploy install`, `make -C docs/user install`, `uv sync` for the
joined suite, its connector wheels copied from the main checkout). The real Orca was never run. The
container has 8 CPUs and 12 GB; the load is `uptime`'s one-minute figure beside each run.

| Suite | Last line | Time | Load |
|---|---|---|---|
| `make -C front test` | seed 1621445237, `5254 passed in 212.60s (0:03:32)`; a second run, seed 2855651925, `5254 passed in 193.25s (0:03:13)` | 212.6 s, 193.3 s | 4.4 to 5.7, then 6 to 7 |
| `make -C wizard test` | Node: seed 960367503, `tests 2361, … pass 2361, fail 0`, 24.6 s; tools: seed 2920154200, `472 passed in 35.21s` | about 62 s | 4.4 |
| `make -C onshape test` | seed 3905562135, `tests 103, … pass 103, fail 0`, then the five scripts, `ok` four times and `…in step with the table of settings` | about 2 s | 4.4 |
| `make -C delivery test` | seed 3580496502, `4071 passed, 160 deselected, 3755 subtests passed in 132.32s` | 132.3 s | about 5 |
| `make -C slice test` | seed 2157081215, `2950 passed, 29 subtests passed in 84.84s` | 84.8 s | about 5 |
| `make -C deploy test` | seed 2081201520, `483 passed in 4.31s` | 4.3 s | about 5 |
| `make -C docs/user test` | seed 2680413065, `80 passed in 2.59s` | 2.6 s | about 5 |
| `check_user_words.py`, `check_to_be_built.py`, `check_no_old_name.py`, `check_docs.py`, each with `--self-test` | `ok` each | under 2 s each | about 5 |
| `python3 contracts/scripts/check_docs.py` | `ok` | under 1 s | about 5 |
| `make -C docs/user render-check` | `render-check: every output is current` | under 1 s | about 5 |
| `DISPLAY=:99 make -C wizard test-browser` | `528 passed in 901.42s (0:15:01)` | 901.4 s | 5.3 to 8.0 (this review's own mutation runs beside it) |
| `DISPLAY=:99 make -C together test`, first | seed 2290892753, `18 passed in 88.10s`; four tests named over the 10 s target (10.2 to 11.3 s) | 88.1 s | 7.3 |
| `DISPLAY=:99 make -C together test`, second | seed 1992672309, `18 passed in 93.37s`; three tests named over the target (10.3 to 10.5 s) | 93.4 s | about 6.5 |
| `DISPLAY=:99 make -C wizard docs-pictures CHECK=1`, twice | 41 taken each time; 5 and then 4 named as differing (M2, S6) | about a minute each | about 6 |

No passing run printed a hundred lines (the front server's 82, the browser suite's 64 before the
durations this review asked for). The joined suite did not fail in either run: the two printer
walks that failed before the nozzle fix passed both times, each a little over its target on this
loaded machine. The whole is about 1,490 s, far past a few minutes, and was before this feature
(N1). Every suite ran two to four times slower here than in the records of quieter hours (the
front server's 193 to 213 s against 52 to 79 s in `serving.md`, printer delivery's 132 s and the
slice service's 85 s against about 40 s each in the stage 3 review), so the slowness is the
machine's, not this feature's: the documentation's own front tests are 6.6 s.

What the feature adds to the two slow suites: to the browser suite, `test_screen_help.py`'s three
tests, one page load each, none among the 40 slowest (the 40th took 3.06 s); to the joined suite,
`test_browser_docs.py`, 1.26 s for its call on the shared servers (4.6 s run alone, servers
included).

## Mutations

Each made by hand in the review worktree, the named tests run, and put back with
`git checkout -- <file>`.

| # | Mutation | Caught by |
|---|---|---|
| 1 | The help texts' module: the screens of `step-parts` and `step-layout` swapped | Caught: `screen-help-choice.test.js`, "the help text chosen for a state…" |
| 2 | The sources: the `screens` of `help/step-layout.md` and `step-preview.md` swapped, rendered | **Not caught** (S2): `check_docs.py` ok, Node 2361 passed |
| 3 | `screen-help-overlay.js`: `rel="noopener"` dropped | Caught: `screen-help-overlay.test.js`, "the link…" |
| 4 | `reports.js`: the help lines put in the printer lines' family | Caught: three tests of `reports.test.js` ("a help line refused by a front server of before them ends only the help lines…", "a help line lost…", "a refused printer line does not end the help lines") |
| 5 | `screen-help-overlay.js`: text set with `innerHTML` | Caught: "opening fills the dialog with the help text…, drawn as text" |
| 6 | `screen-help-overlay.js`: `docsHrefOf` passing any address through | Caught: "docsHrefOf…" and "a help text whose link is not a relative /docs/ address is drawn with no link" |
| 7 | `reports.js`: the help lines' budget raised a hundredfold | Caught: "a help line over its budget is dropped…" |
| 8 | `plate-target.js`: a preselected nozzle does not follow (the rule of before the fix) | Caught: four tests of `plate-target.test.js`, the test-first one among them |
| 9 | `plate-target.js`: a picked nozzle follows too | Caught: five tests of `plate-target.test.js` ("the user's pick", "a nozzle the user picked before the printer reports one is kept…") |
| 10 | `storage.js`: a plate stored before the fix read as preselected | Caught: `storage-printers.test.js`, `stage-boundary-3.test.js` |
| 11 | `sending.js`: a change of printer on the Send step leaves the nozzle following | Caught: `sending-several.test.js` |
| 12 | `reloading.js`: the reload no longer waits for the help overlay | Caught: two tests of `reloading-config.test.js` |
| 13 | `screen-help-overlay.js`: `screen_help_link_followed` sent at every press | Caught: "each help line once per help id per page load" |
| 14 | `docs.py`: an asset served under any hash of its name | Caught: `test_an_asset_under_any_other_hash_or_name_is_not_offered` (two cases) |
| 15 | `docs.py`: `Referrer-Policy` dropped from every answer | Caught: the page, asset and redirect tests of `test_docs.py` |
| 16 | `reports.py`: the help lines counted on the reports' limits | Caught: three tests of `test_reports.py` |
| 17 | A rendered page's sentence changed by hand, its recorded inputs left | **Not caught** by any suite (S1); only `render-check` |
| 18 | A help text's sentence changed by hand in the module | **Not caught** (S1) |
| 19 | `screen-help.css`: the icon's block margins made positive (a taller line) | Caught: `test_screen_help.py` at 320, 480 and 640 px, "the line's height changed with the icon" (22 to 28 px) |
| 20 | `screen-help-overlay.js`: Tab no longer wrapped | Caught: `test_screen_help.py` at each width, "Tab left the dialog" |
| 21 | `docs_pictures.py`: the text check not called while a picture is taken | **Not caught** (S5): the pictures' 59 fast tests passed |
| 22 | A page's source: a quoted sentence misquoted ("Mount the 0.6 mm…") | Caught: `check_docs.py`, `quotes`, naming the nearest sentence |
| 23 | A page's source: a bold name that is no control ("**Alter settings**") | Caught: `check_docs.py`, `bold` |
| 24 | A page's source: "team" | Caught: `check_docs.py`, `words` |
| 25 | `errors.md`: `delivery.nozzle_mismatch` taken out of its coverage mark | Caught: `check_docs.py`, `coverage`, naming the code |
| 26 | A picture's bytes replaced by another's, and a page's source changed without rendering | Caught: `test_each_page_is_made_from_its_sources_as_they_stand` for each page touched, and `test_every_asset_a_page_names_is_served` |

22 of 26 caught.

## Hostile inputs

The front server of the review worktree, started as its README says, on loopback: in the
development form (port 18613) and in the reduced hosted form (`PENGUIN_BASE_URL` an `https`
address, a made-up cookie key, port 18614). No Sentry address was in its environment. Both were
stopped at the end.

| Tried | Result |
|---|---|
| Path traversal under `/docs/`, `/docs/assets/` and `/guides/`: `..`, `%2e%2e`, `..%2f`, doubly encoded, backslashes, an overlong UTF-8 dot, a NUL, `//`, into `/api/me`, `docs.py`, `/etc/passwd` | `404` each: the missing-page page for one segment under `/docs/`, `front.no_such_request` for the rest. No file outside the documentation folder was served: the pages and assets are answered from two dictionaries filled once at start, and no request reaches the file system |
| `/docs/index`, `/docs/index.html`, `/docs/not-found`, `/docs/glossary.html`, `/docs/GLOSSARY`, `/docs/glossary/`, `/docs/glossary%20`, `/docs/glossary;x=1` | `404` each. `/docs/%67lossary` is `/docs/glossary` and answers `200` |
| An asset: its bare name, its folder's path (`/docs/assets/pictures/header.png`), another hash, a short hash, upper case, another kind, `manifest.json` | `404` `front.no_such_request` with `no-store` each. Under its hash: `200`, `public, max-age=31536000, immutable`, its kind, `nosniff`. A query added to a right address changes nothing |
| Header injection in the path (`%0d%0a…`) on `/docs/` and `/guides/` | `404`; no header added |
| `POST`, `PUT`, `DELETE`, `PATCH`, `OPTIONS`, `TRACE`, `PROPFIND` on `/docs`, a page and a redirect | `404` `front.no_such_request` each. `HEAD` answers as `GET` |
| Paths of 5,000 and 70,000 characters | `404`; the `docs_not_found` line keeps 64 characters. Under `/docs/assets/` and `/guides/` the `error` line keeps the whole path (N3) |
| `If-None-Match` of nonsense, of the page's tag and of another; `Range`; a nonsense cookie; another `Origin`; another `Host` | `200` each, `304` with no body for the page's own tag; no `Set-Cookie` on any answer |
| Every page answer's headers, in both forms | `Content-Type: text/html; charset=utf-8`, the page policy (`default-src 'none'; style-src 'self'; img-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'`), `nosniff`, `Referrer-Policy: no-referrer`, `Cache-Control: no-cache`, an `ETag`, the version; no cookie; the missing-page page the same without the `ETag`. No page holds a script, a form, a style attribute or a link that opens a tab |
| Each of the four `/guides/` rows of `docs/user/redirects.json` | `301` to its row's address (`/docs/run-the-printer-connector`, `/docs/printer-models`, `/docs/printer-models#first-prints-on-a-new-model`, `/docs/built-in-profiles`), `public, max-age=86400`, and the address answers `200`. A query on the old address is not carried. An unknown guide, and the project's own guides' names, `404` |
| No sign-in | Every page, asset and redirect answered with none, hosted form included, where `/api/me` answers `401` and `/` goes to `/signin` |
| 700 missing pages, then a real page | 600 lines in the hour; the count of the rest written once at the stop (N4). No rate limit refuses a request under `/docs`; the answers come from memory |
| The deploy check against the hosted-form server | `ok    docs: GET /docs answered 200 under the page policy; GET /docs/assets/docs.134812539f4d.css answered 200 with a year's cache` (its `file` and `joints` steps failed for this trial's own settings: no slice service, a made-up address) |

Every address of main's page and of the contract was checked against the new pages: the six
anchors of `/guides/printer-connector` and the eight of `/guides/bambu-lab-printer-ready` that
main's wizard links exist on their new pages (the suite's `test_every_old_address_lands_on_its_section`
holds the same list), and `docs/guides/how-to-pair-a-printer.md` keeps its heading "Bringing the
printer connector up to date" for the link main's page makes to GitHub. No printer connector, of
main or of the release before, prints a `/guides/` address.

## The help icon and the help overlay in Chromium

The page's build against the fake front server, at 320, 480 and 640 px, by this review's own
script; no problem was written to the console.

- **The icon.** 20 px wide, 8 px left of the printer-status icon and 8 px right of "PenguinSlicer",
  on the header, in advanced settings and in the configuration area, at each width. Each line's
  height is the same with the icon and without it (22 px the header's line, 40 px the other two).
  Its tooltip is "Help" and its name "Help: <the screen>".
- **All 18 help texts**, each opened through the real overlay with the store on its screen: the
  right title for each, the dialog as wide as the panel at 320 px and 420 px at the right edge at
  480 and 640 px, full height, no sideways scroll, the focus on ×, and inside the dialog no element
  but text, the button and the link.
- **The link** of each: `/docs/<page>?from=help` with its anchor after the query, `target="_blank"`,
  `rel="noopener"`. Pressed, it opened a new tab whose `window.opener` is null and whose referrer
  is empty.
- **Closing**: Escape, ×, and from 480 px a click on the dimmed panel; a click inside the sheet
  keeps it open. The focus went back to the icon that opened it each time. Tab and Shift+Tab
  moved between × and the link and never left the dialog.
- **The help lines**: `screen_help_opened` with `help`, `in_onshape` and the reports' head, once per
  help id however often its help text was opened; `screen_help_link_followed` once for two presses.
  Four a minute are sent and the rest dropped (N5).
- **The changeover**: held by the Node tests the mutations above broke (a help line refused by a
  front server of before silences only the help lines; a failure report is still taken after the
  help lines). A page of main sends no help line.

## Privacy of what is published

All 41 pictures were read, and the 26 rendered pages and 18 help texts searched for addresses,
names, hosts, paths, serial numbers and the words never used. Nothing real was found. Every name,
serial number, access code and address in a picture is the scene's (Sam Rivera, Alex Chen,
Quillmont Makers, Fernwick Print Lab, Shop, Shop H2S, Lab P1S, 192.0.2.41 and 192.0.2.57). Every
IPv4 address in a page is in 192.0.2.0/24. The only host of the project's is
`penguinslicer.popcornpenguins.com`, the product's own address. No "FRC", "team", "student",
"mentor" or "6238" is in any page, help text or picture.

What the pictures' text check does with each kind, planted through its own function:

| Planted | Verdict |
|---|---|
| "mentor", "student", "team", "FRC", "6238", "FRC 1678" | Refused: a word never used |
| "Popcorn Penguins", "Jo Park" (a name the fakes hold) | Refused: a name the scene does not hold |
| 8.8.8.8, 172.16.4.2, 192.168.1.41 | Refused: an address outside the documentation ranges |
| A serial number of capitals and figures (01P00A00004F2A9) | Refused |
| An email address; a host name; a path of a home folder; an IPv6 address; a token | Passed (S5) |
| "Maria Lopez", "Riverside Robotics Club" (names in no fake); a document's name | Passed (S5) |
| "popcornpenguins.com", "popcorn penguins"; a serial number of figures only, or in lower case; an access code | Passed (S5) |

## Truth to the product

37 claims were sampled against the code across the how-to pages and the reference pages: limits
and figures (12), what a control does (8), what happens on an error (8), pairing and the printer
connector (6), models and built-in profiles (2), the nozzle rule (1). 34 are true. Two are wrong
(M1, on three pages and one help text; S3) and one is imprecise (S7).

True, by the code read: 150 instances, 25 parts and 7.5 MB (`wizard/src/geometry/constants.js`);
a sliced file kept two hours from the slice's end or its last print's end
(`front/src/penguin_front/sliced.py`); 10 printers a printer connector and 20 printer connectors
(`printer_records.py`); news of an ending and unused work 12 hours; a profile's purpose of 1 to 120
characters; 5 mm apart and 12 mm with supports; four slices and prints followed at once
(`streams.py`); 15 s at an IP address and an addition followed 10 minutes; a file of 300 kB; a
pairing code good for 15 minutes; a printer connector offline after two minutes; 1 to 8 nozzles a
printer; the quick-change values; the Nozzle menu's marks; the printer a plate starts on; Shift
turning in 45° steps; Put back on every save but the newest; the downloaded file's name; a sign-in
of 30 days; a slice sent again for five minutes while the slicer restarts; `slice.busy` not sent
again by itself; a start not shown within 60 s; a stop not passed on within a minute; following
given up after 24 hours; a new access code tried for 10 minutes; a pairing code of eight letters
and figures in any case; uv 0.8.14 or later; the line "paired with PenguinSlicer as Shop"; each
status line of the printer connector's screen and its remedy; `pair` and `run` refusing a second
copy; the printer connector's folder and log; the P1 and A1 needing a storage card, the two-nozzle
models, the P2S sliced for only, nine printer types; the four PETG profiles' Layers and changes.

The documentation check, tried: a misquoted sentence, a bold name that does not exist, a forbidden
word, a code taken out of its mark, a page not rendered again and a replaced picture each failed
the check or the front server's suite (mutations 22 to 26). A rendered page changed by hand did
not (S1).

## The nozzle fix

`wizard/src/plate-target.js` and its tests were read, and the rule mutated both ways (mutations 8
and 9), with the stored plate's reading and the Send step's change of printer (10 and 11): all
caught. The cases asked for are held by tests: a plate stored before the fix keeps its nozzle
(`plate-target.test.js:87` and the reloaded plate's test), a reload with the mark takes the nozzle
reported since, another printer's report moves nothing (`:88`), and a fitted nozzle the printer
type lacks falls to the first the catalog holds (`:91`). The relay keeps a printer's last reported
nozzle in its record while the printer connector is offline (`service.py:1951`), so a printer
going offline does not move a plate's nozzle. What is left open is N7. The joined suite's two
printer walks passed in both runs.

## Deploy and changeover

- **The image.** `front/Dockerfile:34` copies `front/src` whole, so `docs_pages/` with its
  stylesheet and pictures is in the image; the project is installed in place, so the folder is read
  from there. Neither ignore file leaves a folder of it out.
- **The deploy check's step** passed against its stand-in in the front server's suite and against a
  real hosted-form process here. It reads no picture (N6).
- **A page of main against the new front server**: its links to `/guides/…` are redirected to the
  sections they named, its link to GitHub lands on the pointer document, and it sends no help
  line.
- **A new page against a front server of main**: a help line is refused and only the help lines
  stop (mutation 4's tests). A `/docs` link would get a `404` for the overlap (N9), not tried.

## The project's rules

- No test of the feature sleeps or waits on a production timer; the lines' limit and the reload's
  hold run on fake clocks. No fixed port: the fake and joined servers take the system's.
- Each behaviour at its lowest level: the joined test shows only the browser holding a real page
  to the real policy and the `docs_page` line; the browser test only places, focus, Tab and the
  dialog. Nothing found that a faster test could replace.
- A passing run under a hundred lines: held (the table above).
- Nothing identifying in the new documents, records, scene or fixtures (searched for the owner's
  account, home folders, mail addresses and private addresses; the only hits are the planted
  faults of tests).

## What a user sees

A question mark in a circle beside the printer-status icon on every screen. Pressed, a sheet with
"Help", the screen's name, about one screenful of text and "Read more: <the page's title>", which
opens the documentation page in a new tab. The pages are light, like the panel, with pictures of
the wizard holding made-up names. A user who follows "3. Print parts from Onshape" on a printer
whose nozzle was swapped since the slice will read that Send stays off and names the nozzle to
fit, and will instead see the parts sliced again for the nozzle now fitted (M1). On "Getting
started" the picture of the help overlay shows an older wording than the overlay itself (M2).

## What could not be proven here

- The help overlay and its new tab inside real Onshape's right panel: no agent reaches real
  Onshape. The log will show it, unless that hour's lines were spent (N4, N5).
- What the Send step draws at the moment a preselected nozzle follows a swap after a slice: read
  from the code and the fast tests, not driven.
- Whether a real printer ever reports without its nozzle while connected (N7).
- The image itself: docker cannot run here; the copy lines and the ignore files were read.
- Cloudflare's caching of the assets, and Firefox.
- The suites' times on a quiet machine: every figure here is from a machine shared with other work.
