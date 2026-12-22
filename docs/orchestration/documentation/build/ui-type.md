# The panel's type and spacing: build record

Branch `build/ui-type`, from `feature/docs-polish`, Tue 2026-12-22. The owner's request: the use of
fonts (sizes, weights, spacing) and white space follows a small number of consistent patterns
across the panel. The documentation site is another session's.

## What changed

- `wizard/src/css/type.css` holds the only values; `wizard/src/index.html` links it first, before
  `panel.css`. The build picks it up from `index.html` like every other style sheet. The fake
  Onshape page embeds the built wizard and links no panel style sheet of its own.
- Every `font-size`, `line-height`, `font-weight`, `letter-spacing`, `font` and `font-family` in
  `wizard/src/css/*.css` is a token of `type.css` or `inherit`, but for the four exceptions below.
- `onshape/src/open/open.css` (the Connect page and the small window's last page, which load no
  other style sheet) copies the five tokens it uses under the same names; the wizard's test holds
  each copy equal to `type.css`.
- A size always comes with its own line height in the same rule. Line heights are 16, 20 or 24 px.
- White space between text and blocks snapped to the steps (2, 4, 6, 8, 12, 16, 24, 36), each
  relationship one step on every screen (the table in `type.css` and in
  [Type and spacing](../../../../wizard/README-details.md#type-and-spacing)).
- `wizard/tests/type-scale.test.js` replaces `page.test.js`'s byte-for-byte equality of
  `panel.css` with the mockup's. Nothing under `docs/mockups/` was edited.
- `CLAUDE.md` (the bullet "The wizard looks like the mockup" and the gotcha on the text table),
  `wizard/README-details.md` (a new section "Type and spacing", and the four sentences that said
  `panel.css` is the mockup's byte for byte) and `wizard/README.md` (one paragraph in plain words,
  and the mockup bullet) say the same.

## Role → token

| Role | Token |
|---|---|
| A screen's title: a step's title, advanced settings', a configuration screen's (head from 480 px, band below), the help overlay's | title 18/24, strong |
| A section's heading in a screen: "What it changes", "For download", "Profiles", advanced settings' section (accordion card, column head), the slicing card's and the print card's head and percentage, the busy printer's card, "Send again" | lead 16/24, strong |
| A box's own heading: the printer details' "Printers", "What to do", Save as profile's title, Print from, Add a filament's count, "Troubleshooting details" | body 14/20, strong |
| A capital label over a group: the band's caption, FILAMENTS (list and menu), a setting group in advanced settings, "For download" in a menu of rows, the help overlay's kind | micro 11/16, strong, uppercase, `--caps-spacing` |
| Body text, messages, notifications, the line under a screen's title, list rows, menu items, tabs, popover text, the tooltip, field values, every button (the primary one too), a link alone on its line | body 14/20, regular |
| Emphasis: a part's or a printer's name, a message's first sentence, the current menu item, a figure's value, "PenguinSlicer" | body 14/20, strong |
| Secondary text: field labels, hints and notes under a field, refusals under a field, a row's second line, a figure's label, the plate summary, the configuration line, the step pills, the printer-status icon, the panel line, Sign out, a small button, Details, advanced settings' units and "Profile … Reset" | small 12/16, regular |
| A link inside a line | the line's own |
| Count badges, the compact stepper's number, the print card's stage track, the labels over the 3D views | micro 11/16 |
| Glyphs: × (24 px box), › and ▾, "?" | title, lead, body (the token whose line height is the box) |

## Counts, before and after (`wizard/src/css/`, `type.css` left out)

| | Before | After |
|---|---|---|
| Distinct font sizes | 13 (8, 9, 10, 11, 12, 13, 14, 15, 16, 18, 20 px, 0.9em, inherit); 12 px 78 times, 13 px 48 | 5 tokens (micro 20, small 73, body 39, lead 10, title 11), `inherit` 6, one exception (8 px) |
| Distinct weights | 3 (400, 600, 700) | 2 tokens (strong 65, regular 5), plus one rule setting b, strong and headings to strong |
| Distinct line heights | 13 (16px, 20px, 14px, 18px, 8px, 1, 1.15, 1.2, 1.25, 1.3, 1.4, 1.45, inherit) | 5 tokens, `inherit` 1, two exceptions (14 px twice, 8 px once) |
| Letter spacings | 5 (.05em ×2, 0.05em ×2, 0.3px, 0.4px, 0.04em) | 1 token (`--caps-spacing`, 7 uses) |
| Spacing values in margins, gaps, padding | 22 distinct; 10 px 75 times, 14 px 31, 3 px 20, 5 px 16, 7 px 5, 18 px 4, 9 px 3 | 20 distinct; the odd ones left are the inside of controls (5 px in the configuration area's fields and buttons, 22 px and 30 px aligning text after a radio button, a dot or a swatch, 34 and 40 px clearing a chevron, 1 and 3 px in the 3D view's thumbnails, negative margins centring a glyph) |

## Exceptions (in `EXCEPTIONS` of `wizard/tests/type-scale.test.js`)

| Where | Value | Why |
|---|---|---|
| `panel.css` `.face-dot` | `line-height: 14px` | a number centred in a 16 px square with a 1 px border |
| `config.css` `.pstat-pop .pp-badge` | `line-height: 14px` | a mark (! or a tick) centred in a 14 px circle beside a printer's name |
| `wizard.css` `#wizard .pstat .pbadge` | `font-size: 8px`, `line-height: 8px` | a mark in a 10 px circle on the printer glyph's corner, which adds no width to the header at 320 px |

## Test expectations changed

- `tests_browser/test_parts_step.py`: the list's left edge 14 → 16 px from the body (the panel's
  edge is 16, a spacing step; 14 is not).
- `tests_browser/test_settings_step.py`: the menus' left edge 14 → 16 px, the same reason; the
  setting group's heading is checked as the capital label (uppercase, spaced, 11 px, strong,
  muted) instead of small capitals, and the section's heading as lead strong (600, 16 px) instead
  of 700; `· 1 changed` in a group's heading read with `text_content` (the words are unchanged; a
  capital label draws them in capitals, which `inner_text` returns).
- `tests_browser/test_advanced_filament.py`: "Also set by Standard", a group heading, read with
  `text_content`, the same reason.
- `tests/page.test.js`: the byte-for-byte test removed, replaced by `tests/type-scale.test.js`.
- No check was loosened. `test_result_send.py`'s readout at 320 px failed once (the panel's edge
  went 14 → 16 px): fixed at its cause, the layer row's gaps below 480 px 4 → 2 px (4 before the
  "?"), the test unchanged.

## What does not fit, and points for others

- Nothing failed to fit at 320 px with the five sizes. Two layouts were adjusted: the step pills'
  padding is 4 × 8 px (4 × 12 wrapped "5. Send" to a second line at 480 px with every step done),
  and advanced settings' head wraps its two buttons under the title on a narrow panel instead of
  squeezing the 18 px title (one line from 480 px).
- **For the documentation session:** `docs/user/render.py` builds `docs.css` from `panel.css`'s
  `#wizard` rule. Its `font` is now `var(--text-body)/var(--lh-body) var(--font-sans)`, so the
  rendered `docs.css` would read `var(--font-sans)`, defined only if `render.py` also copies
  `type.css`'s `:root` (as `type.css`'s comment already says). Until it renders again, the front
  server's suite fails its render check (the committed `docs.css` differs from its source). The
  documentation pictures all differ (`docs-pictures CHECK=1` lists all 41); not retaken or
  rendered here, as agreed.
- The connector's screen has a link ("Moving this printer connector to another computer") drawn
  in the browser's default blue and underline, unlike every other link of the area; colours were
  out of scope here, so it is left as it was.
- Buttons are regular everywhere now; the configuration area's Save, Remove and the back button
  were semi-bold before.

## What was looked at

- `docs-pictures CHECK=1` before and after (41 pictures at 480 px, each picture's text checked):
  the five steps, advanced settings, the configuration area's screens (printers, a printer and a
  connector, a filament, a profile and its advanced settings, Add a filament, the History, the
  conflict), the printer details (printing, several, not connected), the help overlay, the
  plate-clear line, the print card. Read: settings-step, profile-screen, advanced-settings-tabs,
  printer-details-printing, help-overlay, print-card-printing, config-area-320, preview-result,
  send-printer-choice, printer-not-connected, layout-problem, history-entries, slicing-card,
  add-filament-search.
- `look`, `look-configuration` and `look-printer-choice` at 320 px (and 640 px), copied out and
  the tracked look folders restored: send, advanced settings (320 and 640), a profile's advanced
  settings, the compact stepper, the printer details, a filament, a connector, the History's file
  question, the summary card, the Settings step's printer menu. No sideways scroll, no clipped
  text, no wrapped button; headings larger than their body on every screen.
