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
5. **The Layout step's line of problems is restyled by CSS only** (its colours, its height kept),
   in place and not moved: it is already at the top of its step, and the Layout lane owns its
   code and is changing the view at the same time.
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
  may want the same words. Its look pictures will show `#layout-alert` in the red message's
  colours (`css/wizard.css`, "Item 2").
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
- On the Layout step only the one-line summary of problems is at the top of the step; its full
  red messages ("Fix this before Next:") stay below the 3D view (decision 5, the Layout lane's
  files).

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
