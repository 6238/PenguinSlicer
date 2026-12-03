# Record of batch "panel-1": the Parts step, the Settings step and advanced settings

Built Wed 12-02 14:33 PT to Wed 12-02 15:12 PT, on the branch `feedback/wizard-panel` in the
worktree `.worktrees/fb-wizard-panel`, from items 1 to 9 and 27 of
[the owner's feedback](../../../phase-2-review-feedback.md), against the contracts as they stand
on `feedback/phase-2-review` ([the contracts batch's record](contracts.md), "For each lane").
Only `wizard/` was changed, and none of the Layout step's files. Pictures of every changed
screen at 320 and 680 px are in [look/panel-1](../look/panel-1/README.md).

## What was built, item by item

- **Item 1, Remove all parts.** The Parts step's button reads "Remove all parts"; its
  confirmation asks "Remove all parts?" with **Cancel** (first and focused) and **Remove all**.
  No "plate" in any of them (`REMOVE_ALL_PARTS`, `REMOVE_ALL_QUESTION`, `REMOVE_ALL`, `CANCEL`
  in `wizard/src/sentences.js`; the class `.remove-all` in `index.html`). What it does is
  unchanged (`parts.newPlate`).
- **Item 2, what holds the user: one style, at the top.** The style is the red message
  (`message` of kind `error`: white, a pale red outline, a 4 px red left edge, a semi-bold red
  first line). On the Parts step both limit messages sit in a new `.step-holds` box under the
  step's title, above the upload area: the message past 150 instances (moved from under the
  list) and the refusal of a twenty-sixth part (no longer a notification; kept by `parts.js` as
  `refusals()`, one per refused part, with a × that calls `dismissRefusal`, and gone when there
  is room again, at Remove all parts, and when the user leaves the step). The Layout step's line
  of problems (`#layout-alert`), already at the top of its step, takes the same colours by CSS
  alone. The Preview step's failure message is already a red message and, with the slicing card
  hidden, already the first thing under the step's title. The sentences lose "plate":
  "163 instances are too many to print together." / "Up to 150 can be printed together. Lower
  some quantities and print the rest later."; "Up to 25 different parts can be printed
  together, so Gusset Plate was not added." / "Remove a part to make room, or print it later.";
  the panel line's reason "Parts first: up to 150 instances can be printed together."
- **Item 3, the Parts step one column.** The step is at most 480 px wide and held at the left;
  the mockup's two columns from 680 px are undone in `css/wizard.css`.
- **Item 4, the Settings step one column.** Filament, Profile and the four quick changes one
  below the other at every width; the step at most 480 px wide and held at the left; advanced
  settings' `.adv-col` stays 480 px; the 3D views keep the panel's full width. "The three
  widths" in the guide rewritten.
- **Item 5, the chevron.** Every `select` of the panel draws its own chevron as a background
  image 12 px in from its right edge (8 px for advanced settings' smaller menus), with
  `padding-right` keeping the text clear of it.
- **Item 6, Infill and Walls.** Infill 10, 15, 20, 30, 40, 50, 90, 100 %; Walls 2, 3, 4, 5, 6. A
  value off the list still shows as one more entry at the top (unchanged code, tests moved to
  values still off the lists: 35 %, 70 %, 7 walls).
- **Item 7, one right edge.** The unit after every control in advanced settings is 38 px wide;
  a unit "X or %" is drawn on two lines, "X" then "or %" (`unitNode` in
  `panel/settings-step.js`), so every value box and menu shares one right edge at 320 and 680 px.
- **Item 8, three levels.** The section's heading is a band of `#eef1f4` across its card and is
  sticky at the top of the list while its card's rows scroll (below 480 px); from 480 px the
  column's top (the chosen section's name and its double chevron) is sticky the same way. A
  setting group's heading is 13 px all-small-caps, letter-spaced, semi-bold, muted grey, its
  changed count beside it, no rule under it, 14 px above and 2 px below. The group's chevron and
  the rows' indent are unchanged, as the owner ordered.
- **Item 9, "Advanced settings".** The button, the view's header, the changes box's button, the
  quick changes' tooltips ("Sparse infill density in advanced settings") and the box lines'
  tooltips ("Open advanced settings at Brim type"); the term in every comment, test name,
  look script, `wizard/README.md` and `wizard/README-details.md`. Unchanged: the store's and the
  stored plate's `advanced`, the ids (`#advanced`, `#btn-advanced`, `adv-*`), and the report's
  step value `advanced`.
- **Item 27, 334 settings.** The wizard draws whatever the table holds, so the slice service's
  new table shows 334 settings and nothing for the four; a stored change of one of the four is
  dropped as any change the table no longer holds. A browser test drives the real table less
  the four and counts 334 rows and no row for any of the four. The guide and the details say
  334, name the four and why they are left out.
- **The departures** are listed in the guide under "The look's departures on the owner's order"
  and in the details under "Departures on the owner's order".

## Decisions made

1. **The one style is the red message,** not the notification's card: the guide already defines a
   red message as what holds the user, the instance message and the Preview step's failures were
   already in it, and only the twenty-sixth part's refusal had to change.
2. **The refusal of a twenty-sixth part keeps a ×,** since it tells of something that happened
   once; the instance message has none, since it lasts exactly while it is true.
3. **The refusal goes when it stops being true or belongs to nothing**: when the user closes it,
   when a part is removed (there is room again), at Remove all parts, and when the user leaves
   the step, as a notification does.
4. **"At the top" is under the step's title**, above the upload area, not above the title where
   notifications sit: the title names the step, then what holds the user on it.
5. **The Layout step's red messages sit at the top of the step** (replaced in review round 2,
   decision R2-1; the first build only recoloured the one-line status there).
6. **The words chosen:** "Remove all parts" / "Remove all parts?" / "Remove all" / "Cancel", and
   "printed together" for both limits.
7. **The whole Parts step and the whole Settings step are capped at 480 px,** not only the list
   and the menus, so the upload area, the messages and the changes box line up with the column
   they belong to.
8. **The chevron is drawn by the page** (an SVG background image allowed by the page's
   `img-src data:`) rather than nudged inside the browser's own, which no style can move and
   which differs between browsers.
9. **A unit that may be a percentage takes two lines** rather than one wide unit column, which
   would cost every label 20 px at 320 px.
10. **"Advanced settings" is treated as the name of one view** in the guide ("Advanced settings
    shows…"); code comments may read it as plural.
11. **The heading "Advanced mode" of both documents becomes "Advanced settings"**, with an
    `<a id="advanced-mode">` kept before it, so links from other components' documents still
    land.
12. **The open item "A quick change whose value is not on its menu" stays open** in the guide,
    with its values updated: the feedback restates the built behaviour, but the plan lists the
    item as open and this batch may not change the plan.
13. **Item 27 is tested on the real table less the four**, so the test passes before and after
    the slice lane's new table lands.

## Targets missed

- The look scripts `look-parts-step` and `look-settings-step`, updated for the new markup and
  words, were not run again: they write into `docs/orchestration/phase-2/look/`, the phase 2
  record, which this batch leaves as it was. `look-panel-feedback` pictures the changed screens.
- The fast suite's five failing tests are the Layout lane's (the shared plates of the spacing
  rule's shadows: `tests/geometry/placement.test.js`, `tests/plate-configuration.test.js`), as
  the contracts batch's record lists.
- The browser suite needs `PLAYWRIGHT_BROWSERS_PATH=/home/agent/.cache/ms-playwright` in this
  container: the environment's `/opt/ms-playwright` holds Chromium 1232, the worktree's
  Playwright 1.65.2 wants 1255, and `/opt` is not writable.

## Not done

- Item 20 (sizes) and item 21 (failure sentences) in the wizard, and the contracts' "Wizard
  panel" list beyond items 1 to 9 and 27, were not in this batch's assignment.
- The Parts step's line under the list keeps "on one plate" ("2 parts, 5 instances on one
  plate."): items 1 and 2 name the button, the confirmation and the limit sentences only.

## Needed from another lane

- **Layout lane:** the Layout step's own sentences still say "print the rest on a new plate"
  (`ARRANGE_PARTIAL_OFFER`, `ARRANGE_PARTIAL_TODO` and a no-room remedy in
  `wizard/src/layout-sentences.js`). The Parts step now says "print the rest later"; the lane
  may want the same words. Since review round 2 the step's messages (`#layout-errors`) sit
  above the view and `#layout-alert` is hidden while there are problems (`index.html`,
  `css/wizard.css`, `panel/layout-step.js`); the lane's look pictures and any test that expects
  the messages under the view, or the red status line visible, follow from that.
- **Integration:** the repository's `CLAUDE.md` still says "the Settings step with advanced
  mode" in the wizard's row and "advanced mode's pictures" for `look-settings-step`; rename to
  "advanced settings".
- **Contracts or integration:** documents outside `wizard/` that link to
  `wizard/README.md#advanced-mode` still land (an anchor is kept), but their link text and
  words ("advanced mode") are for the integration to rename, and the plan's text of the open
  item "A quick change whose value is not on its menu" lists the old Infill and Walls values if
  it quotes them.

## For the owner to look at

- The pictures in [look/panel-1](../look/panel-1/README.md), above all the three levels of
  advanced settings (`320-advanced-scrolled.png`) and the two red messages at the top of the
  Parts step (`320-parts-holds.png`).
- The words of items 1 and 2 (decision 6).
- Whether "on one plate" under the list should go too.
- The Layout step's red messages above the view (`320-layout-holds.png`): with many problems
  they push the view down the panel (decision R2-2).

## Suites run

- `make -C wizard test-page` (Wed 12-02 15:08 PT): 1,290 run, 1,285 passed, 5 failed, the five
  of the Layout lane above.
- `make -C wizard test-tools`: 320 passed.
- `contracts/scripts/check_user_words.py`: ok.
- Browser, `tests_browser/test_parts_step.py`, `test_settings_step.py`, `test_panel.py`,
  `test_printer_icon.py` (Wed 12-02 14:58 PT): 160 passed. With the new CSS removed, 13 of the new
  or changed checks failed, as they should.
- The whole browser suite, `tests_browser/`, in random order after the documents were done
  (Wed 12-02 15:10 PT): 315 passed.

## Review round 1

The review's three blocking findings were each confirmed, each with a test that failed before
the fix (Wed 12-02 15:45 PT) and passes after it.

1. **Focus hid under the pinned heading (item 8): confirmed.** With the list scrolled so that
   Sparse infill density sat 6 px under the list's top, Shift+Tab focused it under the pinned
   Strength band, at 320 px and at 680 px under the column's heading. The pinned heading also
   stood 10 px below the list's top at 320 px (the accordion's padding) and 4 px at 680 px, rows
   showing through the strip. Fix (`css/wizard.css`): the section's band is pinned at
   `top: -10px` and the column's heading at `top: -4px`, flush with the list's top, and the list
   keeps `scroll-padding-top: 44px`, more than either heading's height, so a control reached by
   the keyboard is scrolled clear of it. Tests:
   `test_a_focused_setting_is_never_hidden_under_the_pinned_heading[320, 680]` and
   `test_the_pinned_heading_sits_flush_with_the_lists_top[320, 680]`.
2. **The look pictures did not show the heading pinned: confirmed.** `look_panel_feedback.py`
   now scrolls 300 px past Speed's first row and stops with an error unless the pinned heading
   sits at the list's top; `320-advanced-scrolled.png` and `680-advanced-scrolled.png` were taken
   again (Wed 12-02 16:00 PT) and show the band and the column's heading pinned over the rows.
3. **A long part name ran out of its message (item 2): confirmed**, with 120 letters and with
   a 52-character underscored name. Fix: `overflow-wrap: anywhere` on every `.msg` and
   `.notice` of the panel. Test: `test_a_long_part_name_wraps_inside_the_twenty_sixth_parts_message`,
   which checks every line box of the message's text against the box's inner right edge.

Minor findings:

4. **Closing a refusal by its × with the keyboard sent focus to the page's body: fixed.** The
   focus goes to the next refusal's ×, else to the upload area
   (`test_closing_a_refusal_by_the_keyboard_keeps_focus_in_the_step`).
5. **"advanced settings write it" in the guide and the details file: fixed** to "writes", as
   decision 10 has it. "The Settings step and advanced settings are built" keeps its plural:
   two subjects.
6. **"on one plate" under the Parts step's list: not changed.** It is the mockup's wording, and
   items 1 and 2 name the button, its confirmation and the limit sentences; changing more would
   depart from the mockup without the owner's order. It stays under "For the owner to look at".
7. **The Layout step's full red messages below its 3D view: not changed here**, as decision 5
   says (the Layout lane's files). For the owner: only the one-line summary is at the top.
8. **"advanced mode" outside `wizard/`** (the repository's `CLAUDE.md` wizard row and
   `look-settings-step`'s description, link texts in other documents): outside this lane's
   folders; listed under "Needed from another lane" for the integration.
9. **The mockup's comments "advanced mode" in `css/panel.css`:** kept, as the reviewer agrees;
   the file is the mockup's.
10. **A refusal that completes after the user left the Parts step** stays until the user comes
    back, as the notification did: not changed (an edge case the step's clearing on leaving
    already covers for every refusal shown while on the step).
11. **The open item "A quick change whose value is not on its menu"** stays open (decision 12):
    the owner may close it.

Suites after round 1:

- `make -C wizard test-page` (Wed 12-02 15:50 PT): 1,290 run, 1,285 passed, the same 5 of the
  Layout lane failing.
- `make -C wizard test-tools`: 320 passed.
- `make -C wizard test-browser`, twice in random order (seeds 2573561088 and 2273887314,
  Wed 12-02 16:05 and 16:07 PT): 322 passed each time.
- Mutation: with the column heading's `top: -4px` set back to `0`, the flush test at 680 px
  failed.
- `contracts/scripts/check_user_words.py`: ok.

## Review round 2

Worked Wed 12-02 16:10 PT to Wed 12-02 16:45 PT. Each finding was checked against the code
first; each real fault has a test that failed before its fix.

**Blocking: item 2 not built on the Layout step. Confirmed.** The red messages ("Fix this
before Next:" with their remedies, `#layout-errors`) sat under the 3D view and the selection
row; only the one-line status was at the top. `index.html`, `css/wizard.css` and
`panel/layout-step.js` are this lane's files (the Layout lane's are `layout.js`,
`layout-sentences.js`, `panel/layout-view.js` and the geometry), so the fix is made here.

- R2-1. **The messages move above the view**, right after the status line, under the toolbar
  (`index.html`). They were already red messages (`message`, kind `error`), the Parts step's
  style, so only their place changes. While they show, the one-line status is hidden
  (`#wizard .layout-alert:not(.ok) { display: none }`): it would only repeat their first line
  one line above it. For a plate that fits it is back in green. Test:
  `tests_browser/test_layout_holds.py::test_the_layout_steps_red_messages_sit_above_the_view_in_the_parts_steps_style[320, 680]`
  (failed before: the message's top 619 px against the view's 271 px at 320 px).
- R2-2. **The view never moves under a drag.** With the messages above the view, a problem
  that came mid-drag pushed the view down under the pointer (seen: the drag in the test above
  missed its target at 320 px). While a pointer is held on the view, `draw` leaves the status
  line and the messages as they were and draws them at the let-go; the view's own red
  instances change at once. Test: `test_the_view_never_moves_under_a_drag_the_messages_come_when_it_is_let_go[320, 680]`;
  with the hold removed by hand it failed at both widths. With many problems the messages push
  the view down the panel; the owner's words put them at the top, so that is accepted.
- R2-3. **The page test of the mockup's id order** names `layout-errors` as moved on the
  owner's order and checks it follows `layout-alert`.
- The guide ("What is on the step", the departures, the message table, the placement check)
  and the details file (the same, the departures table, the test lists) say so. Pictures
  `320-layout-holds.png` and `680-layout-holds.png` replace the `layout-alert` pair.

**Minor findings.**

1. `telling.js` comment "New plate under a long list": **fixed** to "Remove all parts".
2. The weak Node test "a refusal told to the drawing": **fixed.** It now records the number of
   refusals at each telling, and checks a telling saw the refusal and the last one saw none.
   With `dismissRefusal` telling its listeners before dropping the refusal, the new test failed
   and the old one passed.
3. `.step-holds` re-announcing: **fixed.** `drawHolds` knows each message by what it says
   (`data-hold`) and leaves one already shown in its element and place; only new ones are
   inserted and gone ones removed. Test:
   `test_a_message_already_shown_stays_in_place_as_others_come_and_go_so_it_is_not_read_out_again`
   (a `MutationObserver` sees only the refusal removed); it failed before the fix.
4. Forced colours: **fixed.** Chromium keeps a `url()` background in forced-colours mode, so
   the grey chevron stayed, at risk on a dark system background. Under
   `@media (forced-colors: active)` every menu goes back to the browser's own chevron
   (`appearance: auto`, no image). Test: `test_in_forced_colours_every_menu_shows_the_browsers_own_chevron`,
   which failed before. The house rule against media queries is for the owner's dark reports,
   not the wizard, which has its own look.
5. The text-kind field's right edge: **not changed.** No table, example or real, holds a text
   setting today (the four are not offered, item 27), so nothing on screen can be out of line,
   and the reviewer's probe found every control on one edge. A test would need a table made up
   for it; it belongs with the change that offers a text setting again.
6. "on one plate" under the Parts list: **not changed**, as round 1's minor 6 says.
7. "advanced mode" outside `wizard/`: still routed under "Needed from another lane".

Suites after round 2:

- `make -C wizard test-page`, twice (Wed 12-02 16:35 PT): 1,290 run, 1,285 passed, the same 5 of
  the Layout lane failing (shared plates, `tests/geometry/placement.test.js`,
  `tests/plate-configuration.test.js`).
- `make -C wizard test-tools`: 320 passed.
- `make -C wizard test-browser`, twice in random order (seeds 1428708004 and 3721876653,
  Wed 12-02 16:40 PT): 328 passed each time.
- `contracts/scripts/check_user_words.py`: ok.

## Review round 3

Worked Wed 12-02 16:50 PT to Wed 12-02 17:20 PT. Each finding was checked against the code
first; the real fault has a test that failed before its fix.

**Blocking: on the Layout step Next was held with no red message. Confirmed.** In `layout.js`'s
`holdsByNote` case (instances beside the plate that no problem names, such as one laid down on a
face with no free spot left) the status is not ok but `problems` is empty, so round 2's
`#wizard .layout-alert:not(.ok) { display: none }` hid the only red line and the only message
left was the amber note. `layout.js` and `layout-sentences.js` are the Layout lane's, so the fix
is in this lane's `panel/layout-step.js`.

- R3-1. **Every hold is a red message.** `drawMessages` adds a red message in the Parts step's
  style when instances wait beside the plate and no problem names any of them, by the same
  rule as `holdsByNote`, in the status line's own sentence `DO_NOT_FIT(n)` ("1 instance does
  not fit on the plate.") with no remedy button (the amber note under it explains the move,
  and Arrange is in the toolbar); a click on it selects the instances beside the plate. The
  status line stays hidden while not ok, which is now exactly while a red message shows. Test:
  `tests_browser/test_layout_holds.py::test_an_instance_laid_down_with_no_room_holds_next_with_a_red_message_at_the_top[320, 680]`
  (the reviewer's scratch case; it failed before the fix with 0 red messages at both widths).
- R3-2. **What holds Next comes first.** The red messages, under "Fix this before Next:", now
  come before the notes about moves (amber or green), so the messages that stop the user sit at
  the top of the step as item 2 says and as the comment in `index.html` already said. No test
  relied on the old order; the new test checks the heading is the first child.
- R3-3. A Node test's stand-in for the layout's model (`tests/drawing-summaries.test.js`) lacked
  `instances`, which the real model always has; it now carries an empty list.
- The guide ("What is on the step") and the details file (the message table, the status line's
  row, the paragraph on the Layout step's messages) say so. Pictures `320-layout-beside.png` and
  `680-layout-beside.png` show the case (`make -C wizard look-panel-feedback`).

**Minor findings.**

1. Items 1, 3 to 9 and 27 built: no change needed.
2. Hand mutations caught: no change needed.
3. `test_a_focused_setting_is_never_hidden_under_the_pinned_heading[320]` passing without the
   sticky band: **not changed.** It tests the scroll padding, which holds with or without the
   band; the flush test covers the sticky itself, as the reviewer says. Together they cover both.
4. `look-panel-feedback` missing from `.PHONY`: **fixed** in `wizard/Makefile`. The repository's
   `CLAUDE.md` target list is the integration lane's: listed under "Needed from another lane".
5. "advanced settings" as a plural in test names and comments: **fixed** to the singular in
   `tests/settings.test.js` (three test names), `tests_browser/test_settings_step.py`, and the
   comments in `settings.js`, `state.js`, `storage.js` and `panel/printer-icon.js`.
6. Merge risk with the Layout lane over `index.html`, `layout-step.js` and `#layout-errors`:
   still listed under "Needed from another lane"; round 3 adds `drawMessages`' order and its
   copy of `holdsByNote`'s rule, which must follow any change the Layout lane makes to that rule.
7. `PLAYWRIGHT_BROWSERS_PATH` when pytest is called directly: as recorded.

**Needed from another lane (round 3).** The integration lane: name `look-panel-feedback` in the
repository's `CLAUDE.md` list of the wizard's targets. The Layout lane: if `holdsByNote` in
`layout.js` changes, `drawMessages` in `panel/layout-step.js` follows it (or the model could
carry the beside hold itself, which would remove the copy of the rule).

Suites after round 3 (Wed 12-02 17:00 to 17:20 PT):

- `make -C wizard test-page` (random order, seed 3365246694): 1,290 run, 1,285 passed, the same
  5 of the Layout lane failing (shared plates).
- `make -C wizard test-tools`: 320 passed.
- `make -C wizard test-browser` under `fb-browser.lock`, random order (seed 438541324): 330
  passed (328 before, plus the new test at two widths).
- `contracts/scripts/check_user_words.py`: ok.
