# The user documentation: the fix pass after the two final reviews

Mon 2026-12-21, from about 14:50 to 16:15 PT by the container's clock, on `feature/docs-site`, by
one agent alone on the branch. It fixes [the review of the whole build](../reviews/whole-build-review.md)
and [the second cold read](../reviews/cold-reader-review-2.md), under
[the rulings on the content reviews](../reviews/content-review-rulings.md). Each finding was read
against the code before anything changed; every rendered output changed with its sources and is not
listed again. Nothing was pushed or merged; the real Orca, Onshape, Railway, Cloudflare and Sentry
were never reached.

## The review of the whole build

| Id | What was done |
|---|---|
| M1 | Fixed. The rule as built (`wizard/src/plate-target.js`, `settleTarget`; `printer-choice.js`, `defaultNozzle`; [fix-nozzle.md](fix-nozzle.md)) is stated once, under "Nozzle" on [the Settings step's page](../../../user/pages/settings-step.md#nozzle): a nozzle PenguinSlicer chose follows the printer's report (the first listed nozzle, or the printer type's first, until the report; the reported one after; a swap followed), parts sliced for the earlier nozzle are sliced again (from the Send step by going back to the Preview step, `slicing.js` `plateChanged`), a nozzle the user picked stays until another printer is chosen, and a nozzle kept by a change of printer on the Send step stays likewise. `send-step.md` "The nozzle" says when "Fit the … nozzle" shows and links there; `print-parts.md`, `printer-models.md` and the help text `step-send` say it briefly. The printer "sets the nozzle to that printer's usual one" line points to the section. |
| M2 | Fixed. `help-overlay.png` retaken (`make -C wizard docs-pictures ONLY=help-overlay`) and Getting started rendered. |
| S1 | Fixed, mutation 17 and 18 now caught. `front/tests/test_docs_check.py` runs `docs/user/render.py --check` with `docs/user/.venv/bin/python` beside the documentation check, in the front server's suite; the front server's own environment lacks the pinned Markdown library, so it runs in `docs/user`'s. A missing `docs/user/.venv` fails the test naming `make -C docs/user install`. Both mutations were made by hand and failed the test, naming the file. It does not run in the wizard's suite: a help text edited by hand in the module is caught by the front server's. |
| S2 | Fixed, mutation 2 now caught. `wizard/tests/screen-help-choice.test.js`, "each of the eighteen screens shows its own help text": one table of a state for each screen and the help id it shows. Swapping `step:layout` and `step:preview` in the module failed it. |
| S3 | Fixed. `errors.md`: "For 12 hours it is news, with a badge on the icon; after that the printer details still show it, in a grey line." (`last-ending.js:160-167`). |
| S4 | Fixed for three pictures by their descriptions (`pictures.json` and each page's text): `preview-failure` names **Back to Layout**, not Details; `send-printer-choice` its nozzle lines and the plate-clear line, not Print from; `profile-advanced` the Filament tab. `last-ending-note` (the cold read's M8) is described as the printer details with the ending on Shop H2S's row: opening the details marks the ending seen, so no badge can show. Declined for `preview-result` and `configuration-changed`: a sliced file of the scene's three instances needs the real Orca, which this pass may not run; [the backlog entry](../../../plans/penguin-slicer-plan.md#the-layer-preview-picture-of-three-instances). |
| S5 | Fixed in part, mutation 21 now caught. `text_faults` also refuses a name in any case ("popcorn penguins"), a serial number in lower case or of figures only, an email address, a host name but `penguinslicer.popcornpenguins.com`, a home folder's path and an IPv6 address (ten planted texts added to the parametrised test). A fast test runs `take()` itself with its browser, page, server and panel stood in for and a page that shows "Paired by Jo Park": replacing the check's call by `faults += []` failed it. Declined: refusing every capitalised word pair or name-field word the scene does not hold. The panel shows many capitalised pairs of its own (Bambu Lab, Print settings, Shop H2S), so the rule would refuse honest pictures; the scene is the only source of a picture's data (an unanswered request refuses the picture), so a foreign name could come only from the scene file, which a review reads. Four full `CHECK=1` runs refused nothing after the change. |
| S6 | Fixed at the cause found, mutation 4 now caught. Four full runs on a quiet machine and at loads up to 5.8 named nothing; one at a load of 14 named `change-details.png`: 1,830 pixels of the change details' blurred shadow (`box-shadow: 0 6px 18px`) one level apart (`f5f7f9` against `f6f8fa`), Chromium's raster differing from take to take, which is the review's 2 to 200 bytes; the last run named `parts-empty.png` for one anti-aliased corner pixel 12 levels apart. A picture now differs only when its size differs or more than `PIXELS_PAST_TOLERANCE`, 16, pixels have a channel more than `PIXEL_TOLERANCE`, 8, apart (`same_picture`, the PNG decoded with the standard library, only when the bytes differ); the stale `help-overlay.png` of the review moves far more and is still named, and one figure of text is about 300 pixels. The same loaded run refused `preview-result` and `configuration-changed` because `at_rest` counted 1,200 steps while the worker reads on the machine's time: now bounded by `HANG_GUARD_S` of that time. And `Panel` jumps the clock only once no fetch of the opening is on its way (the cause of item 5 below). |
| S7 | Fixed. `config-printer`: "offers the nozzles listed here and the one fitted now" (`settings-choice.js:159-161`). |
| N1 | Recorded in [the suites' backlog entry](../../../plans/penguin-slicer-plan.md#the-suites-past-a-few-minutes) with this pass's figures. |
| N2 | Fixed at its cause: item 5 below. |
| N3, N4, N9 | Left, as the review advises (no fix proposed for this feature, or its own change). |
| N5 | Left: the review's note, not a must; the help lines' loss is bounded and the log shows it. |
| N6 | Left: the image copies `front/src` whole; adding a picture to the deploy check is its own change. |
| N7 | Left, as the review advises: nothing known says a real printer reports without its nozzle. |
| N8 | None needed. |
| N10 | Fixed: `CLAUDE.md` links [how-to-pair-a-printer.md](../../../guides/how-to-pair-a-printer.md). |

## The mutations the review did not catch

| # | Mutation | Now caught by |
|---|---|---|
| 2 | The `screens` of two help texts swapped | `wizard/tests/screen-help-choice.test.js`, the table of eighteen screens (fast, the wizard's Node suite) |
| 17 | A rendered page's sentence changed by hand | `front/tests/test_docs_check.py`, the render check (fast, the front server's suite) |
| 18 | A help text's sentence changed in the module by hand | the same test |
| 21 | The pictures' text check not called in `take()` | `wizard/tests/python/test_docs_pictures.py`, `test_taking_a_picture_checks_every_text_its_page_shows` (fast, the wizard's tools suite) |

Each was made by hand and put back with `git checkout --`.

## The second cold read

| Id | What was done |
|---|---|
| B1 | Fixed. Against a front server that lists printers (every one since stage 2 shipped), the printer details draw no field (`outage-model.js`, `listed`) and every step that asks for a new access code or IP address names the printer's screen in the configuration area (`outage-sentences.js`, `LISTED_PLACES`), whatever the number of printers. `errors.md` "Not connected" says so in one paragraph, its rows quote the first sentences with the names the page puts in ("Shop H2S rejected the access code.") and give the Change, type, Save steps, and the "With several printers" paragraph is gone. Every other page already agreed. |
| S1 | Fixed. Getting started: the icon is there once whoever runs PenguinSlicer's app in Onshape has made it available to the account or its company or classroom (from [the panel's setup guide](../../../guides/onshape-panel-setup.md), its extension and subscription); the reader cannot add it, asks whoever gave access, and uses the Chrome tab meanwhile. The app's setup is not documented. |
| S2 | Fixed. The front server answers `/connector.py` as an attachment named `connector.py` (`connector_files.py:159`). Windows: `Invoke-WebRequest -Uri … -OutFile connector.py` in PowerShell, in the folder; the browser's download said as the Downloads folder, to be moved and, if named `connector (1).py`, renamed. |
| S3, S4 | Fixed: one remedy, the true one. Orca refuses the built-in profiles on the H2S's 0.8 mm nozzle for their supports, and "the same Orca print settings slice with supports off" (`slice/README-details.md`, the finding of Thu 2026-12-17). Every page and the help text `step-settings` say: set the **Supports** menu on the Settings step to Off; the Settings step's section says it is enough and that parts needing supports go to another nozzle. |
| S5 | Fixed. `watch-a-print.md`: **Printing** with no percentage while the printer connector starts the print, the icon having no word for starting (`printer-status.md`'s Starting row). |
| S6 | Fixed from `run_loop.py` and `__main__.py`: a running connector shows a new pairing code by itself after a refused or removed pairing, so look at its window first; after "did not recognise", stop it with Ctrl-C, run `pair`, then start it. The table of commands gains its third column (the cold read's M10). |
| S7 | Fixed. Structural already holds Wall loops 6 and Sparse infill density 40%; the example sets Wall loops to 8 and Sparse infill density to 60%, by Orca's names, in the Strength section's Walls and Infill lists (`slice/src/penguin_slice/settings/table.json`), and says there is no search box. |
| S8 | Fixed from `panel/panel.js` `notify`: a notification is a message at the top of the step, in the same colours, and a red one does not hold you. `when-something-goes-wrong.md`, the glossary, `errors.md`'s opening and "Adding parts", and `parts-step.md`'s caption and row say so. |
| S9 | Fixed. `errors.md` agrees with `layout-step.md`: laying lays every instance of the part, moves no other part's instance, and an instance of it that no longer fits moves to the nearest free spot with a green message. |
| S10 | Fixed on both sides. `errors.md`'s two rows say **Back to Settings** (`slicing.js`, `wizard.plate_not_ready`). Reading the table showed three codes of the same rows, `slice.bad_filament_overrides`, `slice.unknown_filament` and `slice.setting_past_printer_limit`, falling to Slice again and Back to Layout, which cannot fix them: they now offer Back to Settings (test first in `wizard/tests/slicing.test.js`; `contracts/error-report.md` and `wizard/README-details.md` follow). |
| S11 | Fixed by saying what the section holds: its opening lists where each place's amber messages are, and names its own two printer warnings, the notification and the model table. |
| S12 | Fixed. A section "The line under the step tabs" with its three kinds of message, in the contents list. |
| S13 | Fixed. The glossary's word is window: `errors.md` "The printer connector's window" and `printer-connector.md` "Its window" (neither anchor was published), with no correcting first sentence. |
| S14 | Fixed. `pair` runs no check (`__main__.py`: only `status` calls `_connection_check`); `errors.md` names `status`. |
| S15 | Fixed. The limits page gains the upload's 60 s, a slice's 240 s, one slice running and four waiting (deploy sets neither, so the code's defaults hold), the 24 hours a quiet print is followed (`deliveries.OUTCOME_UNKNOWN_AFTER_SECONDS`) and the 30-day sign-in (`cookie.COOKIE_LIFETIME_S`), each held to its constant by a new figure key of `check_docs.py` (`upload_s`, `slice_s`, `slices_running`, `slices_waiting`, `quiet_print_h`, `sign_in_days`; its fixture gains the four constants' files and rows). "Profiles of one filament: 20" is now on `filaments-section.md`, where reading the code found the page does not stop a 21st: its save fails as "Something went wrong inside PenguinSlicer." ([backlog](../../../plans/penguin-slicer-plan.md#a-filaments-21st-profile)). |
| S16 | Fixed. The line is muted (`send-step.js`, `configChangedLine`): out of "Warnings in amber", into "Waiting and expired slices" as a grey line; `preview-step.md` says grey. |
| S17 | Fixed from `printer-choice.js`, `targetFor`: the Settings step's "Printer" states the order, "alphabetical order of name"; the notification links it; print-parts links it. |
| S18 | Fixed. The help text `step-send` names the print card, **Cancel sending**, **Stop print** and the last-print card. |
| S19 | Declined: the rulings keep the order of the how-to pages ("What not to change"). |
| S20 | Fixed: notification (parts-step), print card and last-print card (send-step, errors), slicing card (preview-step), summary (layout-step, advanced-settings) and catalog (settings-step, layout-step) link the glossary at first use. |
| M1, M2 | Fixed: "three lines under the step tabs"; "open PenguinSlicer in two places", the panel linked and described as the narrow column. Declined: the two signing-in headings "In Onshape's panel", whose anchors are published. |
| M3 | Fixed: the terminal window named where the window is first mentioned. |
| M4 | Fixed: the caveat comes before the steps. |
| M5 | Fixed on all three pages: "PenguinSlicer's developers have no record of a test print with …". |
| M6 | Fixed: "when none matches, Send waits for you to choose." |
| M7 | Fixed: the Preview step's page linked for the colours. |
| M8 | Fixed: the last-print note named; the picture's description (S4). |
| M9 | Fixed: the catalog is PenguinSlicer's everywhere. |
| M10 | Fixed (S6). |
| M11 to M14 | Declined: each repeat sits on a page a reader may open alone; the rulings keep every caveat, and the sections of `run-the-printer-connector.md` keep their published anchors. |
| M15 | Fixed: each filament's own section said before it opens. |
| M16 | Fixed: "belongs to no part's row or control". |
| M17 | Declined: the heading's anchor is linked from other pages; the section is about the printer connector's checks, as its opening says. |
| M18 | Fixed: a screen reader hears the sentence; the icon has no tooltip. |
| M19 | Fixed in part: the yellow box explained where advanced settings opens. Left: the heading "A value the printer cannot take" and the tables' key. |
| M20 | Fixed in part: the four keys named. Left: the opening's sentence and the last two paragraphs under "Print the rest later". |
| M21 | Left: not read against the code in this pass. |
| M22 | Left open: whether the configuration area shows the line under the step tabs after 5 minutes of a save unanswered was not driven (the area covers the header that holds that line); the page's sentence stands until someone drives it. Also left: the area's top bar and the Config line names. |
| M23 | Fixed in part: the contents group "The five steps" (`order.json`, which only the export reads). Left: the four kinds of details, each clear where it stands. |
| M24 | Fixed: `step-settings` (remedy), `step-layout` ("follows"), `config-profile-advanced` ("on the Settings step"), `config-printer` (the three values named). |

## Item 4: the connection check's other login sentence

Test first: `test_the_login_timing_out_is_the_logins_failure_with_its_reason` now asks for no
`pair` and for `` `./connector.py status` `` and failed; then
`delivery/connector/penguin_delivery_connector/connection_check.py` says "The printer did not
complete the login (…). Run `<status>` again; if it goes on, turn the printer off and on.",
since `status` runs the check again and `pair` asks nothing. `check_user_words.py` ok;
`delivery/README-details.md`, `printer-connector.md` and `errors.md` quote it. The frozen
`delivery/tests/previous_connector/` and the dated records are left as they are.

## Item 5: `test_the_badge_goes_once_seen`

Reproduced under a load of 10 (1 run in 10) and shown with the page's own lines: the browser
suite's `Wizard` paused the page's fake clock ten minutes on as soon as the page had opened, while
the `last_ending_badge_shown` report (sent when the icon first drew the badge) was still on its
way. The jump fired its 15 s attempt limit (`api.js`), the page took the report as not taken and,
as `reports.js` must ("a report is sent once … either ends the lines for this page load"), set
`endingLinesRefused`; `last_ending_seen` was then never sent. The same jump left `open_with`'s
printer status unread in another loaded run. Second, smaller: the page sends `last_ending_seen`
after the redraw that hides the badge (`seen-endings.js`, `acted`, the line waiting on the reports'
limit first), so reading `bodies` at once raced it.

Fixed: `Wizard` (and the pictures' `Panel`) stop the clock where it is
(`stop_clock_where_it_is`, a second ahead), wait for no fetch on its way (`FETCHES_IN_FLIGHT`, a
counter round `window.fetch` put in before the page loads), then jump. The badge test draws the
ending at the page's next ask after the opening and waits for `last_ending_seen` with
`FakeFrontServer.until_body`. 30 runs of 30 passed at a load of 14 to 16, where the old code failed
every few runs. A first try passed the page's time in milliseconds where Playwright for Python takes
seconds and failed every run; caught by the same loop before it was committed.

## The suites

One at a time after the fixes, random order, `DISPLAY=:99`,
`PLAYWRIGHT_BROWSERS_PATH=~/.cache/ms-playwright`; `uptime`'s one-minute load beside each, on a
container of 8 CPUs and 12 GB shared with other work. Times are Pacific, Mon 2026-12-21.

| Suite | Result | Time | Load |
|---|---|---|---|
| `python3 contracts/scripts/check_docs.py` | `ok` | under 1 s | 5.3 (15:53) |
| `make -C docs/user render-check` | `render-check: every output is current` | under 1 s | 5.3 |
| `make -C docs/user test` | 80 passed | 0.7 s | 5.3 |
| `check_user_words.py`, `check_to_be_built.py`, `check_no_old_name.py`, `check_docs.py`, each `--self-test`; `make_nesting_plates.py --check`, `make_settings_bounds.py --check` | `ok` each, in step | 1.5 s, 0.1 s, 0.0 s, 0.4 s | 4.5 (15:53) |
| `make -C front test` | seed 896114468, 5,255 passed (render check 0.61 s, self-test 0.41 s, check 0.35 s) | 60.0 s | 4.5 |
| `make -C wizard test` | Node seed 3945936126, 2,366 passed, 8.2 s; tools 483 passed, 18.3 s | about 27 s | 1.9 (15:55) |
| `make -C onshape test` | seed 4178109493, 103 passed; the five scripts `ok` | about 2 s | 3.0 |
| `make -C delivery test` | 4,071 passed, 160 deselected, 3,755 subtests | 41.6 s | 3.0 |
| `make -C deploy test` | 483 passed | 1.8 s | 2.8 (15:56) |
| `test_printer_icon.py` and `test_screen_help.py` in Chromium | 56 passed | 14.9 s | 2.6 (15:56) |
| `make -C wizard test-browser` | 528 passed, 55 lines printed | 248.0 s | 2.5 (15:56) to 2.4 (16:00) |
| `make -C together test` | 18 passed; none over the 10 s target, the slowest 4.5 s | 37.2 s | 1.5 (16:01) |
| `make -C wizard docs-pictures CHECK=1`, first | 41 taken; named `parts-empty.png`: one pixel of the drop area's dashed corner 12 levels apart, so `PIXELS_PAST_TOLERANCE` (16) was added | about 30 s | 0.8 (16:04) |
| `make -C wizard docs-pictures CHECK=1`, twice after | 41 taken each; none named | about 27 s each | 0.7, 2.6 (16:05, 16:06) |
| `make -C wizard test` tools, after that change | 483 passed | 18.9 s | under 3 |

Together, the suites run here (all but the slice service's, which this pass did not change or
run) took about 420 s at loads of 1.5 to 5, against the review's 1,490 s at loads of 4.4 to 8; the
browser suite's 248 s against its 901 s shows again how much the machine's load moves the figure.

Earlier the same evening, as load for the pictures' investigation (so not timing figures): the
front server's suite 5,255 passed in 87.5 s and printer delivery's 4,071 in 60.6 s, each at a load
near 6 beside a `CHECK=1` run. No passing run printed a hundred lines.

## Left open

- The pictures `preview-result` and `configuration-changed` (S4): their backlog entry.
- A filament's 21st profile: its backlog entry.
- M19, M20 in part, M21, M22 and M23 in part, as the table says.
- The whole-build review's notes N3 to N7, as the review advises.
- `slice/tools`, untracked, was there at the start (the link to the main checkout's Orca) and is
  left.
- Six folders `/tmp/docs-pictures-check-*` from 11:46 to 12:24 PT, each holding the three small
  pictures of the pictures command's fast test of `CHECK=1` from before its scratch folder was
  removed in a `finally`, are not this pass's and are left; this pass removed every scratch folder
  it made.
