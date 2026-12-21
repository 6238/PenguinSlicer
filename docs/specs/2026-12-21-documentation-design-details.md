# User documentation: the builder's details

The design is [User documentation: design](2026-12-21-documentation-design.md), written on
Mon 2026-12-21; its terms hold here. This file holds what a builder needs and the approval did
not: each page's contents and pictures, the redirects and the anchors they keep, the Markdown
the sources use, how pages are rendered and served, the help icon's markup and behaviour, every
help text, the pictures command and its scene, every rule of the documentation check, the
export, the writers' brief and the files. A detail marked *proposed* is the builder's to settle.

## Contents

- [The pages one by one](#the-pages-one-by-one)
- [Navigation and the reading order](#navigation-and-the-reading-order)
- [Redirects and the anchors they keep](#redirects-and-the-anchors-they-keep)
- [Documentation sources and their Markdown](#documentation-sources-and-their-markdown)
- [Rendering](#rendering)
- [Serving](#serving)
- [The help icon and the help overlay](#the-help-icon-and-the-help-overlay)
- [The help texts](#the-help-texts)
- [Pictures](#pictures)
- [The documentation check](#the-documentation-check)
- [The export for the cold reader](#the-export-for-the-cold-reader)
- [The writers' brief](#the-writers-brief)
- [Files](#files)
- [Tests](#tests)

## The pages one by one

For each page: its sections, its pictures (by name, from [the list of pictures](#the-list-of-pictures)),
and for a reference page what "complete" is held to. A guide links to the reference page named
for depth and never repeats its lists. The worked example of every guide is the pictures' scene:
the Onshape group Riverside Makers, Sam Rivera printing two brackets on the printer Shop H2S.

### Contents page, `/docs`

"PenguinSlicer documentation". Two sentences of what PenguinSlicer is (3D printing from Onshape:
pick parts, lay them out, slice them on PenguinSlicer's server with Orca Slicer, and send them to
a Bambu Lab printer or download the file) and who the documentation is for. Then "Guides: read
these in order" (the seven, numbered, each with one line) and "Reference" in four groups: the
wizard's steps (parts, settings, advanced settings, layout, preview, send, printer status), the
configuration area (configuration area, printers section, filaments section), printers (printer
connector, printer models, built-in profiles), and when you need to look something up (errors,
limits, glossary). Pictures: none.

### 1. Getting started, `/docs/getting-started`

What PenguinSlicer does and the five steps in one paragraph each sentence long; the two places it
runs (Onshape's right panel, and a Chrome tab at the address); signing in with Onshape, and what
an Onshape group is and why the configuration and printers are shared across it; the panel's
header (the "PenguinSlicer" line with the help icon and the printer-status icon, the "Config:"
line with the gear, the step tabs, Back and Next); how to get help (the help icon, these pages).
"If someone in your Onshape group has already set up the printer, go on to Print parts from
Onshape." Next: Set up a printer. Pictures: `parts-empty`, `header`.

### 2. Set up a printer, `/docs/set-up-a-printer`

The whole of pairing a printer, done once per Onshape group, in order: what you need (a Bambu Lab
printer PenguinSlicer sends to, a computer on the same network as the printer that stays on, its
serial number, IP address and access code); getting the printer ready (LAN Only Mode and Developer
Mode: what they change and why PenguinSlicer needs them, linking `printer-models` for each family's
menus); running the printer connector the first time; "Add the printer connector" (its code, its
name); "Add the printer" (name, serial number, IP address, access code; what each is and where on
the printer's screen it is); the nozzles; the first send. Each list of steps ends with what the
reader sees when it worked ("Shop H2S is listed under Shop with Free"). Next: Print parts. Links:
`printer-connector`, `printers-section`, `printer-models`. Pictures: `printers-empty`, `pair-task`,
`add-printer-task`, `printers-rows`, `printer-screen`.

### 3. Print parts from Onshape, `/docs/print-parts`

The worked example through the five steps: clicking parts in a Part Studio to add them (and adding
an STL file in a tab), quantities; Settings (Filament, Printer, Nozzle, Profile, and when to open
advanced settings); Layout (how parts arrive laid their best way, Arrange, laying a part on a face,
the placement rules in one paragraph); Preview (slicing, the layer preview, why a sliced file lasts
two hours); Send (choosing the printer, Print from, Send), or Download for a printer PenguinSlicer
does not send to. What PenguinSlicer keeps if the tab closes. Next: Watch a print. Pictures:
`parts-rows`, `settings-step`, `layout-step`, `preview-result`, `send-printer-choice`.

### 4. Watch a print and stop it, `/docs/watch-a-print`

The print card's stages (sending, starting, preparing, printing, waiting for a person); the
printer-status icon and the printer details; stopping a print from the page and what the printer
does then; the badge when a print ends, and what the times "at", "between" and "by" mean; coming
back later in another tab or after closing it; Stop following a print nobody can hear. Next: Keep
the printer connector running. Links: `send-step`, `printer-status`. Pictures: `print-card-printing`,
`printer-details-printing`, `last-ending-note`.

### 5. Keep the printer connector running, `/docs/run-the-printer-connector`

Task order, keeping every anchor of the old guide page: before you start, where the printer
connector is; check that it is running; start it; restart it; after the update, getting your
printer back; bringing the printer connector up to date (a restart fetches the new code); after the
computer restarts; a computer that starts it by itself; moving the printer connector to another
computer; if a command does not work; where its log is. Next: Add a filament and make your own
profile. Links: `printer-connector`. Pictures: none (its screen is shown as text in a code block).

### 6. Add a filament and make your own profile, `/docs/filaments-and-profiles`

When to add a filament and when a profile; adding one from the catalog (search, the menus, why a
second copy is named "… 2"); making a profile (Start from, What it is for, Layers, What it changes);
changing advanced settings in a profile, a value for each nozzle flow; Save as profile from a plate
that printed well; what other users see after a save, and the line "The configuration changed after
these parts were sliced."; putting back an earlier save from the History when a change went wrong.
Next: When something goes wrong. Links: `filaments-section`, `advanced-settings`,
`configuration-area`, `built-in-profiles`. Pictures: `add-filament-search`, `filament-section`,
`profile-screen`, `profile-advanced`, `save-as-profile`, `history-entries`.

### 7. When something goes wrong, `/docs/when-something-goes-wrong`

How PenguinSlicer handles problems, before any list: the message colours (red holds you on the
step, amber is a caution, grey informs, green says something was done); a notification; the line
under the step tabs while PenguinSlicer retries by itself, and why it waits before saying anything;
the two kinds of failure; "Something went wrong inside PenguinSlicer." and what to tell PenguinSlicer
developers (what you were doing and when; no code to copy, since the log keeps the rest); slice
failures and the button that takes you back to the step that fixes them. Then **the troubleshooting
path for the printer connector**, as numbered checks that each end with what you see when it
worked: read the word on the printer-status icon; open the printer details and read the case's
steps; Offline means the printer connector: check that it is running and restart it; a printer that
does not answer: on, same network, the IP address (the printer connector follows the printer to a
new one on its own network; otherwise change it on the printer's screen in the Printers section);
the access code rejected (change it there); "needs a restart to take PenguinSlicer's update";
a print that does not start (the two modes); the printer connector's own screen and its connection
check. Then a print that fails at the printer, another user's change to the configuration, and
work kept across a reload. Ends with "Back to the contents". Links: `errors` throughout,
`printer-connector`, `printer-status`. Pictures: `preview-failure`, `printer-not-connected`,
`panel-line-retrying`, `configuration-changed`.

### The Parts step, `/docs/parts-step`

Every control: the upload area and its units switch, a click in Onshape and the prompt, a part's
row (picture, name, units, quantity, remove), a part still arriving, Remove all parts and its
question, the limits on what can be printed together and on a part's size, every refusal and
notification of the step. Complete: every sentence of the step's sentence sources quoted or
covered by a mark. Pictures: `parts-rows`, `parts-refused`.

### The Settings step, `/docs/settings-step`

Filament, Printer, Nozzle, Profile and how each choice limits the next (a printer greyed "Not for
PETG", a filament moved to the first that fits); the plate summary's three lines and the pill
"+2 changes" with its change details; the check of a profile against the printer; Advanced
settings' button. Pictures: `settings-step`, `change-details`.

### Advanced settings, `/docs/advanced-settings`

The view: its two tabs (Print settings, Filament), the sections, quick changes, a changed setting's
dot and bar, Reset and Reset all, what a value the printer cannot take says, Save as profile. Then
**every setting a user can change**, generated at rendering from the table of settings
(`slice/src/penguin_slice/settings/table.json`: `settings` and `filament_settings`), one table per
section and group: the label, the unit, the values it takes (its bounds or choices), whether it
follows the nozzle or is set per flow, and Orca Slicer's own explanation, marked "Orca Slicer:".
Pictures: `advanced-settings-tabs`, `save-as-profile`.

### The Layout step, `/docs/layout-step`

The view and its controls (moving, turning, the orbit centre, F, Ctrl+1, Ctrl+A, Escape),
selection and its colour, laying an instance on a face, Auto-orient, Arrange, the figures line,
the status line at the top, every placement rule and the message each gives, "print the rest later".
Pictures: `layout-step`, `layout-problem`.

### The Preview step, `/docs/preview-step`

Submitting, the slicing card and its stages, waiting while the slicer is busy or restarting, the
result (time, filament, the layer preview and its colours, the layer bar), the two hours a sliced
file is kept and what "expired" means, Slice again, the configuration changed after slicing, every
slice failure with its buttons and Details. Pictures: `slicing-card`, `preview-result`,
`preview-failure`.

### The Send step and the print card, `/docs/send-step`

The printer choice and its four outcomes (sends, slices again for another printer type, held for a
nozzle the printer type lacks with Change settings and Go back, cannot send), the nozzle's lines,
Print from (the filament source), the plate-clear line, Send and its menu, Download, every stage of
the print card, Cancel sending, Stop following, the last-print note. Pictures: `send-printer-choice`,
`send-nozzle-held`, `print-card-printing`.

### The printer-status icon and the printer details, `/docs/printer-status`

Every state word the icon shows (from the printer object's `state`: no printer, not heard from,
offline, sending, starting, preparing, printing, waiting for a person, unreachable as Not
connected, not understood, free), the badge and how long an ending stays news (12 hours), the
printer details' lines, the printer notice in amber, the honest time forms, several printers and
which one the icon follows. Complete: every state, held by a coverage mark. Pictures:
`printer-details-printing`, `printer-details-several`, `last-ending-note`.

### The configuration area and the History, `/docs/configuration-area`

The gear and who may open it (every user of the Onshape group), the band, the list or menu of
sections, the six rules of the navigation in plain words (one screen edited at a time, the question
on leaving with changes, where Back goes), saving and its green line, the three conflict messages
when another user saved first, a saved configuration that cannot be used; the History: its entries,
Download, Put back, Put back from a file and its question, what is kept (the newest 100 saves).
Pictures: `config-area-320`, `config-conflict`, `history-entries`, `history-file-question`.

### Printers, printer connectors and nozzles in the configuration area, `/docs/printers-section`

The rows and every status line; a printer's screen (name, the three values fetched once and why they
are shown only there, Change and Do not change, the nozzles); a printer connector's screen; Add a
printer connector; Add a printer and every result; For download and Add a printer type for download;
the removal questions; the limits. Pictures: `printers-rows`, `printer-screen`, `connector-screen`,
`for-download`.

### Filaments and profiles in the configuration area, `/docs/filaments-section`

A filament's section, This filament, From PenguinSlicer's catalog and its lost and no longer offered
lines, Add a filament, Remove this filament; a profile's screen (Name, What it is for, Layers, What it
changes, Also set by), a setting PenguinSlicer no longer has and Drop this setting, Add a profile,
Remove this profile, a profile's advanced settings with a value per flow and the ceiling of a
temperature. Pictures: `filament-section`, `add-filament-search`, `profile-screen`,
`profile-lost-setting`, `profile-advanced`.

### The printer connector, `/docs/printer-connector`

What it is and why it exists (the printer takes commands only on its own network); what it needs
(Python through `uv`, a computer that stays on); its file and how it fetches its code at each start;
every line its screen shows; the connection check, each step and its sentence (the six
`delivery.check_*` codes); its settings file and why its files hold access codes; how many printers
(10) and printer connectors (20); its log. Pictures: none.

### Printer models and nozzles, `/docs/printer-models`

Keeps every anchor of the old guide page "Getting a Bambu Lab printer ready": what PenguinSlicer
needs, what this changes on the printer, turning the two modes on with a section per family (H2,
X1, P1, A1, the P2S), if a print does not start, which models PenguinSlicer sends to (each model's
standing in words, held to printer delivery's table of model families), two-nozzle printers, nozzle
sizes and flows, and "First prints on a new model" (what may be wrong until then, what PenguinSlicer
developers do with first prints, which prints help most). Says plainly: the P2S is sliced for and not
yet sent to; the X1, P1 and A1 families are supported on belief until a first print; the H2D is not
offered. Pictures: none.

### The built-in profiles, `/docs/built-in-profiles`

The PETG profiles guide, rewritten in the brief's style, keeping its anchors: the four profiles,
what every profile shares, the flow limit, settings profile by profile, the costs, what is left out,
and what tests would settle. Pictures: none.

### Errors and warnings, `/docs/errors`

Organised by where the reader sees the message, each entry giving what they see (the quoted
sentences), what it means, what PenguinSlicer does by itself, and what to do. Sections: adding parts;
the Layout step; a slice that fails; the Send step and a print; Not connected (each case of a printer
that cannot be connected to, `connector_offline` to `connector_needs_restart` and `not_known`); the
configuration area; signing in and Onshape; the printer connector's screen; warnings (amber:
the printer notice, "may not take commands from PenguinSlicer", a model's standing, the
configuration changed, standard nozzle values on a High Flow nozzle, no longer offered, lost); and
"Something went wrong inside PenguinSlicer.", which covers every code of the service's kind at once.
Each section carries a coverage mark ([Coverage](#coverage)). Pictures: `preview-failure`,
`printer-not-connected`.

### Limits and figures, `/docs/limits`

One table: each limit in plain words, its figure, why it exists in one sentence, and a figure key
the check reads ([Figures](#figures)). Rows *proposed* from the code as built: instances printed
together (150), different parts, a part's size (7.5 MB), a sliced file's size (50 MB), how long a
sliced file is kept (2 hours), filaments in a configuration (20), profiles per filament (20), a
name's length (40 characters), nozzles on a printer (8), printers on a printer connector (10),
printer connectors in an Onshape group (20), saves the History keeps (100), how long an ending stays
news (12 hours), how long a part waits in the browser (12 hours). Pictures: none.

### Words PenguinSlicer uses, `/docs/glossary`

One section per term, its heading the term, so its anchor is the term's: access code, advanced
settings, built-in default, catalog, configuration, configuration area, Developer Mode,
filament, filament source, High Flow, History, instance, LAN Only Mode, Layers, model, nozzle flow,
Onshape group, printer connector, printer details, printer type, printer-status icon, profile,
serial number, slice, sliced file, step. Each says what it is, where the reader meets it, and links
to the page that covers it. The list is the check's list of glossary terms.

### The page for a missing address

`not-found`: "There is no documentation page at this address." and a link to the contents. Not in
the contents or the reading order.

## Navigation and the reading order

- The reading order is the guides' numbers: `getting-started`, `set-up-a-printer`, `print-parts`,
  `watch-a-print`, `run-the-printer-connector`, `filaments-and-profiles`,
  `when-something-goes-wrong`. It is written once, in `docs/user/order.json` (*proposed* name),
  which the renderer, the check and the export read.
- Every page's first line: "PenguinSlicer documentation › Contents" with Contents a link; a guide's
  title carries its number. A guide's last line: "Next: <title>" or, for the last, "Back to the
  contents". The renderer writes these lines from `order.json`; a source never writes them.
- No menu column and no script. The reading column is about 76 characters at a fixed left margin,
  as the house layout has it; tables and code blocks scroll inside themselves.

## Redirects and the anchors they keep

`GET /guides/<guide>` answers `301` with `Location` the new address and `Cache-Control: public,
max-age=86400` (*proposed*: a day, so a mistake in the table is not cached forever). A browser
carries the old address's fragment over a redirect whose `Location` has none, so
`/guides/printer-connector#restart-it` lands on `/docs/run-the-printer-connector#restart-it`; a
`Location` with its own fragment replaces it. Any other `/guides/<name>` answers `404`
`front.no_such_request`, as today.

| Old address | `Location` | Anchors the new page must have |
|---|---|---|
| `/guides/printer-connector` | `/docs/run-the-printer-connector` | `after-the-update-getting-your-printer-back`, `before-you-start-where-the-printer-connector-is`, `check-that-it-is-running`, `start-it`, `restart-it`, `after-the-computer-restarts`, `a-computer-that-starts-it-by-itself`, `moving-the-printer-connector-to-another-computer`, `if-a-command-does-not-work`, `where-its-log-is` |
| `/guides/bambu-lab-printer-ready` | `/docs/printer-models` | `what-penguinslicer-needs`, `what-this-changes-on-the-printer`, `turning-the-two-modes-on`, `the-h2-family-the-bambu-lab-h2s`, `the-x1-family-the-bambu-lab-x1-carbon-x1-and-x1e`, `the-p1-family-the-bambu-lab-p1p-and-p1s`, `the-a1-family-the-bambu-lab-a1-and-a1-mini`, `the-bambu-lab-p2s`, `if-a-print-does-not-start`, `which-models-penguinslicer-sends-to` |
| `/guides/first-prints-on-a-new-model` | `/docs/printer-models#first-prints-on-a-new-model` | `first-prints-on-a-new-model` |
| `/guides/petg-profiles` | `/docs/built-in-profiles` | every anchor of the old page's headings |

The table lives once, in `front/src/penguin_front/docs.py` (`REDIRECTS`, with each row's anchors),
and the test reads the rendered pages' ids against it. The page running in an open tab of before
links to the old addresses for as long as it runs; the redirects serve it.

**The wizard's links** move to `wizard/src/docs-links.js`, one exported object of relative
addresses, each a documentation page and an anchor: the printer connector's check and start, restart,
after the update, start, moving (now `run-the-printer-connector#…`); how to pair a printer and how
to update it (now `set-up-a-printer` and `run-the-printer-connector#bringing-the-printer-connector-up-to-date`);
each family's section and the models list (now `printer-models#…`); what the two modes change and
where to find them (now `printer-models#…`). `outage-model.js`, `printer-model.js`, `send-choice.js`
and `config/printers/section.js` import them. A relative address reaches the same front server from
a tab, from Onshape's panel and on one machine. The contract's table "The guide page the steps link
to" names the new addresses.

## Documentation sources and their Markdown

```
docs/user/
  README.md              how to write and render; links the writers' brief in this spec
  order.json             the reading order and the contents' groups
  pages/<page>.md        one per documentation page (index.md is the contents, not-found.md)
  help/<help id>.md      one per help text
  pictures.json          the list of pictures (name, help to reach it, width, page(s))
```

A page source is CommonMark with tables, as the guide pages use, and these additions, all of
which the renderer reads and nothing else may use:

- **The title** is the first `# ` heading; a guide's number is not written (the renderer adds it).
- **A picture** is `![<what it shows, for a screen reader>](picture:<name>)`, the name from
  `pictures.json`. The renderer writes `<img>` with its width and height, so nothing moves as it
  loads.
- **A link to another page** is `[label](/docs/<page>#<anchor>)` or `[label](<page>.md#<anchor>)`
  (*proposed*: either form, so a writer's editor follows it), rendered as `/docs/<page>#<anchor>`.
  Any other link is `https://`. A link to a file beside it, `http://` or a script address is refused.
- **A generated part** is a line `<!-- generated: settings-table -->` (the only one), replaced by
  the tables of every setting.
- **A coverage mark** is a line `<!-- covers: <kind> <name> <name> … -->`, kinds `codes`,
  `service-codes` (no names: every code of the service's kind), `cases`, `states`, `standings`;
  it is invisible in the page.
- **A figure** is written in the limits page's table as the figure followed by `<!-- figure:
  <key> -->`.
- **Others' words** are quoted after "Orca Slicer:" or "The printer says:" on the same line.
- No HTML but those comments, no diagram (the pages run no script), no heading deeper than `###`.

A help text source is a smaller dialect, since the wizard draws it with its own builders:
`# <title>`, then paragraphs and at most one bullet list, `**bold**` for a control's name, and as
its last line `[Read more: <page title>](/docs/<page>#<anchor>)`. No other link, no picture, no
heading, no table, no HTML.

## Rendering

`python3 front/scripts/render_docs.py` (all sources; `--check` renders into memory and exits 1
naming each output that differs, for an agent before committing). It replaces `render_guide.py`
and, as that does, uses the Markdown renderer of the owner's document viewer where it exists
(`--viewer`, `--share`), so it is run where the viewer is installed, as the guide pages are
today. It writes:

- `front/src/penguin_front/docs_pages/<page>.html` for each page source;
- `front/src/penguin_front/docs_pages/assets/docs.css`, taken from the wizard's palette and its
  font stack, so it needs no font file (if the owner chooses the dark house style, the stylesheet
  is the viewer's and its IBM Plex fonts are copied here as files);
- `wizard/src/help/help-texts.js`, one module exporting `HELP_TEXTS`: for each help id, `title`,
  `blocks` (each `{p: [runs]}` or `{ul: [[runs], …]}`, a run being `{text}`, `{bold}`), `link`
  (`{text, href}`) and `source` (the SHA-256 of its Markdown). No markup in it: the wizard draws
  every run as text.

Each page records in a `<meta name="penguin-docs-inputs" content="<sha256>">` the hash over its
Markdown, the bytes of each picture it shows, the table of settings for the page with the generated
part, `order.json`, and the stylesheet. Assets are referenced as `/docs/assets/<file>?v=<first 12
hexadecimal characters of its SHA-256>`.

The renderer refuses, naming the source and line: a link it cannot resolve or an anchor the target
page lacks; a picture not in `pictures.json` or not taken; a construct outside the dialect; a help
text over its budget ([The help texts](#the-help-texts)). The documentation check repeats these as
checks so the suite holds them without the viewer.

## Serving

`front/src/penguin_front/docs.py`, registered beside the other routes; `guides.py` keeps only the
redirects.

- `GET /docs` serves `index.html`; `GET /docs/` answers `308` to `/docs`; `GET /docs/<page>` serves
  `<page>.html` for a name of lower-case letters, digits and single hyphens that is a rendered page
  other than `not-found`; `GET /docs/assets/<file>` serves a file of `assets/` or `assets/pictures/`
  (`docs.css`, `.png`; the kind from the existing fixed table). The pages and assets are read once at
  start, as the guide pages are; a page that cannot be read stops the start naming the folder.
- Every answer: no sign-in read, no cookie set, `X-Content-Type-Options: nosniff`,
  `Referrer-Policy: no-referrer`. A page answer: `text/html; charset=utf-8`,
  `Content-Security-Policy: default-src 'none'; style-src 'self'; img-src 'self'; font-src 'self';
  base-uri 'none'; form-action 'none'; frame-ancestors 'none'`, `Cache-Control: no-cache`, and an
  `ETag` of the page's bytes, answering `304` to a matching `If-None-Match`. An asset answer:
  `Cache-Control: public, max-age=31536000, immutable`. These replace the front server's default
  `no-store` for these routes only.
- A name that is no page, and an asset that does not exist: `404` with `not-found.html` for a page
  (an HTML page a person can use), and `front.no_such_request` for an asset. A page's `404` writes
  `docs_not_found` with `asked` (the name, cut at 64 characters, characters outside the name's form
  replaced by `?`), not an `error` line.
- Each page answered `200` or `304` writes `docs_page` with `page` and `from` (`help` when the query
  holds `from=help`, else `null`; any other query is ignored). At most 600 `docs_page` and
  `docs_not_found` lines an hour together (*proposed*, `DOCS_LINES_PER_HOUR`); past it, the rest are
  counted and one `docs_lines_dropped` with `count` is written when the hour ends or at the stop. No
  line carries the client's address, a user or a cookie.
- `/robots.txt` stays as it is ([the owner's choices](2026-12-21-documentation-design.md#search-engines)).
- During a deploy's overlap a page from one front server may ask an asset of the other: an address
  with an older `?v=` gets the newer file, which is harmless.

## The help icon and the help overlay

**Markup** (`wizard/src/index.html`). A button in each of the three "PenguinSlicer" lines:
`#help-open` in `#wiz-header`'s `.brand-row` before `#pstat`, `#adv-help-open` in advanced
settings' `.adv-brand`, `#cfg-help-open` in the configuration area's brand line. Each is
`<button type="button" class="help-open" aria-haspopup="dialog">` holding an inline SVG of a
question mark in a circle (Material's "help outline" path, as the statbotics mirror's icon), with
the panel's tooltip "Help" (`HELP_TIP`) and the accessible name "Help: <screen name>" kept in step
with the help text chosen. One `<dialog id="help" class="help-sheet" aria-labelledby="help-title">`
after `#config` holds `.help-kind` ("Help"), `h2#help-title`, `#help-close` (× with the accessible
name "Close help", `HELP_CLOSE`), `#help-body` and `#help-foot`. `tests/page.test.js`'s list of ids
not in the mockup gains these six.

**Style** (`wizard/src/css/help.css`, linked from `index.html`; `panel.css` untouched). The icon:
a 32 by 32 px target, the glyph 20 px in the accent `#2f81f7`, hover the step tab's light hover,
focus visible as the panel's other icons. The dialog: below 480 px of panel width it covers the
panel (`inset: 0`, the panel's white, 14 px padding); from 480 px a sheet 420 px wide at the right
edge, full height, a hairline at its left, the backdrop the panel dimmed (`::backdrop` at
`rgba(31, 35, 40, 0.35)`). Body text 14 px, line height 1.45, title 18 px, as the panel's. The
body scrolls inside the dialog; the foot stays at its bottom. Widths are taken on the panel, as
every rule of the panel is.

**Behaviour** (`wizard/src/help/help-overlay.js`, `createHelpOverlay({doc, store, reports, texts})`).

- A press, Enter or Space on a help icon chooses the help text (`helpFor`, below), fills the dialog
  through `telling.js`'s text builders, and calls `showModal()`. The browser makes the rest of the
  page inert and keeps Tab inside the dialog. The focus goes to `#help-close`.
- Closing: `#help-close`, Escape (the dialog's `cancel`), or a press on the backdrop (a press whose
  target is the dialog itself, outside its box). The focus goes back to the help icon that opened it.
- The link in the foot: `target="_blank"`, `rel="noopener"`, `referrerpolicy="no-referrer"`, its
  `href` the help text's link with `from=help` added to the query. The overlay refuses (draws no
  link) an `href` that is not a relative `/docs/` address.
- While the dialog is open, the store's `helpOpen` is true and neither moment of reloading for a new
  version reloads; once it closes the idle moment counts from then.
- No request is made to open help.

**Which help text** (`wizard/src/help/help-choice.js`, `helpFor(state)`, pure). The configuration
area tells the store the section and screen it draws (`configScreen: {section, screen}`), which it
already knows; advanced settings sets `advancedOpen`. Then:

| State | Help id |
|---|---|
| `configOpen` and section `printers`, screen `list` | `config-printers` |
| … screen `printer` | `config-printer` |
| … screen `connector` | `config-connector` |
| … screen `pair` | `config-pair` |
| … screen `add` | `config-add-printer` |
| … screen `add_download` | `config-add-download` |
| `configOpen`, a filament's section, screen `filament` | `config-filament` |
| … screen `profile` | `config-profile` |
| … screen `add_profile` | `config-add-profile` |
| … screen `profile_advanced` | `config-profile-advanced` |
| `configOpen`, section `add_filament` | `config-add-filament` |
| `configOpen`, section `history` | `config-history` |
| `configOpen`, anything else | `config-printers` |
| `advancedOpen` | `advanced-settings` |
| else the step | `step-parts`, `step-settings`, `step-layout`, `step-preview`, `step-send` |

A question, a conflict or a state of a screen (the `:remove`, `:menu` states of the navigation
test's list) takes its screen's row.

**The page lines** (`reports.pageLine`, the contract's `PAGE_LINES` gaining two): `help_opened`
with `help` and `in_onshape` (from `in=onshape` on the page's address), when the dialog opens;
`help_link_followed` with `help` and `docs_page` (the page's id), on the link's press. Each at most
once per help id per page load (the overlay keeps the sets), so the page's six reports a minute and
its rule that a refused line ends the lines of its family are never reached by help. Both are notes
(`reports.WHAT_KINDS` in the front server: nothing to Sentry). Sentences: `HELP_TIP`, `HELP_CLOSE`,
`HELP_KIND` ("Help") and `HELP_NAME` ("Help: <name>") in `wizard/src/sentences/help-sentences.js`.

## The help texts

**Budget**, held by the documentation check: the title at most 40 characters and the screen's own
name; the body at most 180 words and at most four blocks; exactly one link, last, to a documentation
page and an anchor that exists. *Proposed* shape: one sentence on what the screen is for, two to four
things the user does there (a bullet list where they are separate actions), and one sentence on what
most often goes wrong there and what to do.

| Help id | Screen | "Read more" goes to |
|---|---|---|
| `step-parts` | The Parts step | `parts-step` |
| `step-settings` | The Settings step | `settings-step` |
| `step-layout` | The Layout step | `layout-step` |
| `step-preview` | The Preview step | `preview-step` |
| `step-send` | The Send step, and the print card on it | `send-step` |
| `advanced-settings` | Advanced settings on the Settings step | `advanced-settings` |
| `config-printers` | The Printers section's rows | `printers-section` |
| `config-printer` | A printer's screen | `printers-section#a-printers-screen` |
| `config-connector` | A printer connector's screen | `printers-section#a-printer-connectors-screen` |
| `config-pair` | Add a printer connector | `set-up-a-printer#add-the-printer-connector` |
| `config-add-printer` | Add a printer | `set-up-a-printer#add-the-printer` |
| `config-add-download` | Add a printer type for download | `printers-section#for-download` |
| `config-filament` | A filament's section | `filaments-section#a-filaments-section` |
| `config-add-filament` | Add a filament | `filaments-and-profiles#add-a-filament` |
| `config-profile` | A profile's screen | `filaments-section#a-profiles-screen` |
| `config-add-profile` | Add a profile | `filaments-and-profiles#make-a-profile` |
| `config-profile-advanced` | A profile's advanced settings | `filaments-section#a-profiles-advanced-settings` |
| `config-history` | The History | `configuration-area#the-history` |

A task (Add a printer connector, Add a printer, Add a filament, Add a profile) links to the guide,
since the reader is doing it now; a screen links to its reference page.

## Pictures

**The command.** `make -C wizard docs-pictures` builds the wizard and runs
`tests_browser/docs_pictures.py`, which starts `FakeFrontServer(DIST, printer=True)` with the
scene and takes each picture of `docs/user/pictures.json` in Chromium (the WebGL recipe the
`look-*` targets already use, for the Layout and Preview steps), writing
`front/src/penguin_front/docs_pages/assets/pictures/<name>.png` and the manifest
`pictures/manifest.json` (each picture's size, pixel size and SHA-256, and the hash of `wizard/src`
it was taken from). It writes a file only when its bytes changed, so a retake of one screen changes
one file. With `CHECK=1` it writes into a scratch folder and prints the names that differ, and
writes nothing in the checkout. Not a test: each step waits on an event, never on a duration, as the
`look-*` targets do. It reaches nothing outside the machine.

**The scene** (`tests_browser/docs_scene.py`): the fake front server's group named Riverside Makers
(the name the fakes take through `new_answer(name=…)`), the user Sam Rivera and another user Alex
Chen; the printer connector Shop with the printers Shop H2S (Bambu Lab H2S, 0.6 mm High Flow and
0.4 mm standard nozzles) and Lab P1S; IP addresses in 192.0.2.0/24; serial numbers and access codes
made up of letters that spell nothing; the kept trial parts (bracket, pulley); the browser's clock
fixed at Tue 2026-12-15 10:30 and its time zone America/Los_Angeles, so times in pictures are the
same on every machine. Every string of the scene goes through the documentation check.

**Size.** Taken at the listed width (480 px unless the row says 320) and twice the pixel density,
cropped to the panel and to at most 900 px of height (CSS). Each file at most 300 KB, all together
at most 8 MB; the command refuses a picture over its budget, and the front server's suite holds both
figures exactly from the files.

### The list of pictures

| Name | Screen and state | Width |
|---|---|---|
| `parts-empty` | The Parts step with no part | 480 |
| `header` | The header alone, configuration name, icons and tabs (an element shot) | 480 |
| `parts-rows` | The Parts step with two parts, one with quantity 2 | 480 |
| `parts-refused` | A part refused for its size, the red message at the top | 480 |
| `settings-step` | The Settings step, PETG · Structural on Shop H2S | 480 |
| `change-details` | The pill "+2 changes" open | 480 |
| `advanced-settings-tabs` | Advanced settings, the Print settings tab, one value changed | 480 |
| `save-as-profile` | Save as profile open | 480 |
| `layout-step` | The Layout step after Arrange | 480 |
| `layout-problem` | Two instances too close, the status line and the red message | 480 |
| `slicing-card` | The slicing card during a slice | 480 |
| `preview-result` | The result with the layer preview | 480 |
| `preview-failure` | A slice failed with a gap under a part: Turn on Supports and slice again, Details | 480 |
| `configuration-changed` | The line "The configuration changed after these parts were sliced." with Slice again | 480 |
| `send-printer-choice` | The Send step with Shop H2S chosen, Print from, Send | 480 |
| `send-nozzle-held` | A printer type without the nozzle chosen, held with Change settings | 480 |
| `print-card-printing` | The print card printing at 61% | 480 |
| `printer-details-printing` | The printer details open, printing | 480 |
| `printer-details-several` | The printer details with two printers | 480 |
| `last-ending-note` | The badge and the last ending's lines | 480 |
| `printer-not-connected` | The printer details, Not connected, access code rejected, its steps | 480 |
| `panel-line-retrying` | The line under the tabs while a request is retried | 480 |
| `printers-empty` | The Printers section with no printer connector | 480 |
| `pair-task` | Add a printer connector | 480 |
| `add-printer-task` | Add a printer, fields filled | 480 |
| `printers-rows` | The Printers section with Shop and its two printers | 480 |
| `printer-screen` | Shop H2S's screen, its values shown, its nozzles | 480 |
| `connector-screen` | Shop's screen | 480 |
| `for-download` | For download with one printer type | 480 |
| `filament-section` | PETG's section | 480 |
| `add-filament-search` | Add a filament, "PLA" typed, two ticked | 480 |
| `profile-screen` | PETG · Structural's screen | 480 |
| `profile-lost-setting` | A profile with a setting PenguinSlicer no longer has | 480 |
| `profile-advanced` | A profile's advanced settings, a value per flow | 480 |
| `config-area-320` | The configuration area below 480 px, its menu open | 320 |
| `config-conflict` | Another user saved first: the amber message, Save again, Revert | 480 |
| `history-entries` | The History with four entries | 480 |
| `history-file-question` | Put back from a file's question | 480 |

Each row's reach is written beside it in `pictures.json` as the name of a reach of the existing
look lists where one exists (`look_configuration_<unit>.py`, `look_printer.py`, …), so a screen has
one way to be reached.

## The documentation check

`contracts/scripts/check_docs.py`, standard library only, like the contracts' other checks; it
prints each fault with its file and line and exits 1, else prints "ok". `--self-test` plants one
fault of each kind below in a copy and checks each is found. The front server's fast suite runs both
(`tests/test_docs_check.py`); no other suite runs it, so it costs the whole suite one run.

1. **Words never used.** In every page source, help text and string of the pictures' scene:
   "student", "mentor", "team", "FRC" (whole words, any case, with plurals) and "6238"; a contraction
   (the contracts' check's `CONTRACTION_RE`); a retired phrase and the connector's placing words
   (`RETIRED_PHRASES`, `NOT_THE_CONNECTORS_WORDS` imported from `check_user_words.py`, never copied);
   "group" not after "Onshape " (its `GROUP_RE`), outside code spans.
2. **Quoted sentences.** Every text in straight double quotes in a page source or help text, not
   after "Orca Slicer:" or "The printer says:" on its line, must match a **sentence pattern**: a
   string literal of a sentence source (`wizard/src`, `onshape/src`, `front/src`, `slice/src`,
   `delivery/relay`, `delivery/connector`: JavaScript strings and template literals, Python strings,
   adjacent literals joined), a `message`, `remedy` or hint of the contracts' examples, or a quoted
   sentence of `contracts/error-report.md` and `contracts/wizard-front-server.md`. In a pattern,
   `${…}`, `{…}` and `<…>` match any run of 1 to 60 characters with no sentence end; a pattern with
   fewer than three literal words is not used, so a bare placeholder matches nothing. The quote
   matches the whole pattern after spaces are made single. A sentence the code builds from pieces is
   quoted by a piece, or said without quotes.
3. **Bold names.** Every `**…**` in a page source or help text must equal a string literal of
   `wizard/src` (a control's, a step's or a screen's name), or be a heading's own words.
4. **Links and anchors.** Every link of a page source and help text resolves to a page source and to
   a heading's anchor on it (the anchor rule of the renderer); every address in
   `wizard/src/docs-links.js` does too; every anchor `REDIRECTS` lists exists. No relative file link,
   no `http://`.
5. **Coverage.** The union of a page's coverage marks equals, for `errors`: every code under "Every
   code and its kind" of `contracts/error-report.md` of the kind "Can act on", but those the contract
   says are never shown (`slice.cancelled`, `front.too_many_reports`, `onshape.still_reading`, and the
   codes of `POST`/`DELETE /api/printer/pairing` no relay of now sends), listed in the script with
   their reasons; `service-codes` standing for every code of the service's kind; every name of
   `outage.case` (`wizard/src/outage-model.js`'s `CASES` and `connector_needs_restart`); every
   `model_standing`. For `printer-status`: every state of `PRINTER_STATES` but those of before. A new
   code, case, standing or state without a mark fails the check.
6. **Figures.** Each `figure` key on the limits page names a row of the script's `FIGURES`: a file and
   a regular expression that reads the constant's value (`MAX_INSTANCES` in
   `wizard/src/geometry/constants.js`, `FILAMENTS_MAX` in
   `wizard/src/config/filaments/filament-model.js`, `NOZZLES_MAX` in
   `wizard/src/config/printers/printers-model.js`, `MAX_FILAMENTS` in
   `front/src/penguin_front/configuration_formats.py`, and so on); the figure written must equal it
   in the page's units. A row whose expression matches nothing fails, so a rename is noticed.
7. **Glossary.** Every term of the glossary page has a section; on every other page source the first
   use of each term outside headings and code is a link to its glossary anchor.
8. **Reading order.** `order.json` names every page source once (guides in order, reference pages in
   groups, the contents and `not-found` apart); a guide links to no later guide; the guides' numbers
   follow the order.
9. **Help texts.** One source for each help id of `help-choice.js`'s table and no other; each within
   its budget; its link last and to `/docs/`.
10. **The scene.** Every string of `tests_browser/docs_scene.py` passes rule 1, and every IP address
    in it is in 192.0.2.0/24, 198.51.100.0/24 or 203.0.113.0/24.

What the check cannot read, the reviews do: whether a quoted sentence is the one the reader will
see at that point, whether a paraphrase is true, and the voice.

## The export for the cold reader

`make -C front docs-export OUT=<folder>` (`front/scripts/export_docs.py`, standard library) copies
every rendered page into `<folder>` as `<page>.html` with its links rewritten to the files beside it,
the stylesheet and pictures under `assets/`, and `READING-ORDER.txt`: the guides in order, then the
reference pages in their groups. It refuses a folder that is not empty. It also writes
`help-texts.txt`, every help text as plain text under its help id and screen, for the
voice-and-audience review; the cold reader is not given it. The folder holds nothing else: no
source, no spec, no address of the repository. A fast test runs it into a temporary folder.

## The writers' brief

Every agent who writes or rewrites a documentation source gets this, whole.

> Be complete and write for a person who has 3D printed before and knows Onshape, and is learning how
> PenguinSlicer works and how it handles problems. Be careful to not sound like AI: use active voice,
> be specific, keep sentence structure simpler.
>
> Write in a direct, practical, conversational style with understated confidence. Use plain English,
> active voice, and concrete examples. Explain not just what something does, but why it matters or
> how to think about it. Be intellectually honest about limitations, nuances, and trade-offs.
>
> Assume the reader is intelligent but may be unfamiliar with the subject. Use concise paragraphs,
> descriptive headings, and bullets where they improve readability.
>
> Avoid marketing hype, corporate jargon, filler, excessive emphasis, and generic AI-sounding
> language. Sound like an experienced, thoughtful person explaining something to a colleague rather
> than a marketer selling a product. Prioritize clarity over cleverness and substance over polish.

And the project's rules, from [Rules](../../contracts/error-report.md#rules) of the error report's
contract:

- Say it as a support engineer would say it aloud: name who does what, use the words people use
  (offline, online, connect, rejected, restart, network, access code), say what was seen rather than
  a guessed cause, and use only what is known at that point.
- A step is one action a person who has never seen this printer or this program can do exactly; it
  says where ("on the printer's screen", "in the Printers section"); a list of steps ends with what
  the reader sees when it worked.
- The printer connector's computer is placed by its network, never by its distance from the printer:
  "the computer running the printer connector", "on the same network as the printer"; never beside,
  next to, near, by or at the printer.
- "Plate" is not the user's word for the user's work: speak of the parts and what "can be printed
  together". "Onshape group", never "group" alone. A name stands as it is, never in quotation marks.
  No contractions.
- Never "student", "mentor", "team" or "FRC"; the reader is "you", the others in the Onshape group
  are "other users" or "everyone in Riverside Makers".
- Quote a sentence the product shows in double quotes, exactly; write a button or screen name in
  bold; quote Orca's or the printer's own words only after "Orca Slicer:" or "The printer says:".
- Promise nothing unproven: the P2S is sliced for, not sent to; the X1, P1 and A1 families are
  supported on what is believed of them until a first print; two-nozzle printers are not offered;
  Firefox and Safari are not tested.
- On a page, define each term at its first use or link it to the glossary. In a guide, never repeat a
  reference page's lists: say what most people choose and link.
- A help text is at most 180 words: what the screen is for, what you do there, what most often goes
  wrong.

## Files

| File | New or changed |
|---|---|
| `docs/user/README.md`, `order.json`, `pictures.json`, `pages/*.md` (24 and `not-found`), `help/*.md` (18) | New |
| `docs/guides/printer-connector.md`, `bambu-lab-printer-ready.md`, `first-prints-on-a-new-model.md`, `petg-profiles.md` | Removed, their content in `docs/user/pages/` |
| `docs/guides/how-to-pair-a-printer.md` | A short pointer to `/docs/set-up-a-printer` |
| `front/scripts/render_docs.py`, `front/scripts/export_docs.py` | New; `render_guide.py` removed |
| `front/src/penguin_front/docs.py`, `docs_pages/` with `assets/` and `assets/pictures/` | New |
| `front/src/penguin_front/guides.py` | Redirects only; `guide_pages/` removed |
| `front/src/penguin_front/reports.py` | `WHAT_KINDS` and the page lines' fields gain `help_opened`, `help_link_followed` |
| `front/Makefile` | `docs-export` |
| `contracts/scripts/check_docs.py` | New |
| `contracts/wizard-front-server.md`, `contracts/examples/wizard-front/report-failure-help-*.json` | The routes, redirects, page lines and their examples |
| `wizard/src/help/help-overlay.js`, `help-choice.js`, `help-texts.js`, `wizard/src/docs-links.js`, `wizard/src/sentences/help-sentences.js`, `wizard/src/css/help.css` | New (`help-texts.js` rendered) |
| `wizard/src/index.html`, `main.js`, `reports.js`, `reloading.js`, `config/area.js`, `panel/advanced-settings.js`, `outage-model.js`, `printer-model.js`, `send-choice.js`, `config/printers/section.js` | The icons and dialog, wiring, page lines, the reload's wait, `configScreen` and `advancedOpen`, the links |
| `wizard/tests_browser/docs_pictures.py`, `docs_scene.py`, `wizard/Makefile` | New, `docs-pictures` |
| `front/README.md`, `front/README-details.md`, `wizard/README.md`, `wizard/README-details.md`, `CLAUDE.md` | "Guide pages" becomes "The documentation site"; the help icon and overlay; the paragraph on guide pages |

Every new file under `wizard/src/` has a base name no other file there has.

## Tests

| Test | What it holds |
|---|---|
| front `tests/test_docs.py` | Every page served without sign-in, byte for byte, with the policy, `nosniff`, `no-referrer`, `no-cache` and its ETag; `304` on a matching ETag; `/docs/` to `/docs`; assets with their kind and year-long caching; a missing page's `404` HTML and its line, the name cut and cleaned; a missing asset's `404`; `docs_page` with `from`; the hour's limit on the lines and `docs_lines_dropped` on a fake clock; each `REDIRECTS` row's `301`, `Location` and anchors; another `/guides/` name `404`; each page's recorded inputs equal to its sources now; every picture used exists, every picture is used, each at most 300 KB and all at most 8 MB; the model families' list equal to `model_families.MODEL_FAMILIES`; no page holds a script; hostile names (`..`, upper case, `%2e`, a long name) |
| front `tests/test_docs_check.py` | `check_docs.py` and its `--self-test` pass |
| front `tests/test_docs_export.py` | The export into a temporary folder: every page, links rewritten and resolving, the reading order, refused when the folder is not empty |
| front `tests/test_reports.py` | The two page lines accepted with exactly their fields, notes |
| wizard `tests/help-texts.test.js` | Each help text's recorded `source` equals the SHA-256 of its Markdown now |
| wizard `tests/help-choice.test.js` | Every row of the table above, every screen of `sections.js` and of the navigation test's lists mapped to a help text that exists, no help text unreachable |
| wizard `tests/help-overlay.test.js` | On the fake document: a hostile help text drawn as text; a link that is not `/docs/` drawn as none; `from=help` added; each page line once per help id per page load; `helpOpen` set and cleared |
| wizard `tests/reloading-config.test.js` (addition) | No reload while `helpOpen` |
| wizard `tests_browser/test_help.py` | In Chromium at 320, 480 and 640 px: the icon's place on the header, advanced settings and the configuration area, no sideways scroll; opening by press, Enter and Space; closing by Escape, × and the backdrop; focus on × then back to the icon; Tab kept inside; the help text of each step and of a configuration screen; the link's `target`, `rel` and address |
| `together/tests/test_browser_docs.py` | The one joined test, on the shared servers (it changes nothing): in Chromium, the built wizard's help link opened in a new tab from the real front server shows the page with its stylesheet and a picture loaded under the page's policy, and the log folder holds `docs_page` with `from` `help`; `/guides/printer-connector#restart-it` lands on `/docs/run-the-printer-connector#restart-it`. Only a real browser and the real front server show the policy at work and a redirect keeping its anchor |
