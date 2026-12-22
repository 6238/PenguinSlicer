# User documentation: the builder's details

The design is [User documentation: design](2026-12-21-documentation-design.md), written on
Mon 2026-12-21; its terms hold here. This file holds what a builder needs and the approval did
not: each page's contents and pictures, the redirects and the anchors they keep, the sources and
their Markdown, the renderer, serving, the help icon's markup and behaviour, every help text,
the pictures command and its scene, every rule of the documentation check, the export, the
writers' brief, the files and the tests. A detail marked *proposed* is the builder's to settle.

## Contents

- [The pages one by one](#the-pages-one-by-one)
- [Navigation and the reading order](#navigation-and-the-reading-order)
- [Redirects, the anchors they keep, and published addresses](#redirects-the-anchors-they-keep-and-published-addresses)
- [Documentation sources and their Markdown](#documentation-sources-and-their-markdown)
- [The renderer](#the-renderer)
- [Serving](#serving)
- [The help icon and the help overlay](#the-help-icon-and-the-help-overlay)
- [The help texts](#the-help-texts)
- [The help lines](#the-help-lines)
- [Pictures](#pictures)
- [The documentation check](#the-documentation-check)
- [The export and the cold reader](#the-export-and-the-cold-reader)
- [The writers' brief](#the-writers-brief)
- [Files](#files)
- [Tests](#tests)

## The pages one by one

For each page: its sections, its pictures (by name, from [the list of pictures](#the-list-of-pictures)),
and for a reference page what "complete" is held to. A how-to page links to the reference page
named for depth and never repeats its lists. The worked example of every how-to page is the
pictures' scene: Sam Rivera of the Onshape group Quillmont Makers prints two brackets on the
printer Shop H2S.

### Contents page, `/docs`

"PenguinSlicer documentation". Two sentences of what PenguinSlicer is (3D printing from Onshape:
pick parts, lay them out, slice them on PenguinSlicer's server with Orca Slicer, and send them
to a Bambu Lab printer or download the file) and who the documentation is for. Then "How-to
pages: read these in order" (the seven, numbered, each with one line) and "Reference" in five
groups: using PenguinSlicer (signing in); the wizard's steps (parts, settings, advanced settings,
layout, preview, send, printer status); the configuration area (configuration area, printers
section, filaments section); printers (printer connector, printer models, built-in profiles);
looking something up (errors, limits, glossary). Pictures: none.

### 1. Getting started, `/docs/getting-started`

What PenguinSlicer does, and the five steps in one sentence each. The two places it runs:
Onshape's right panel, and a Chrome tab at the address (Edge works too; Safari is refused with
its own page). Signing in with Onshape, what an Onshape group is, and why the configuration and
printers are shared across it. The panel's header: the "PenguinSlicer" line with the help icon
and the printer-status icon, the "Config:" line with the gear, the step tabs, Back and Next. How
to get help: the help icon and these pages. Then: "If someone in your Onshape group has already
set up the printer, go on to Print parts from Onshape." Next: Set up a printer. Links:
`signing-in`. Pictures: `parts-empty`, `header`.

### 2. Set up a printer, `/docs/set-up-a-printer`

The whole of pairing a printer, done once per Onshape group, in order:

1. What you need: a Bambu Lab printer PenguinSlicer sends to; a computer on the same network as
   the printer that stays on; the printer's serial number, IP address and access code.
2. Getting the printer ready: LAN Only Mode and Developer Mode, what they change and why
   PenguinSlicer needs them. Links to `printer-models` for each family's menus.
3. Running the printer connector the first time.
4. "Add the printer connector": its code and its name.
5. "Add the printer": its name, serial number, IP address and access code, what each is, and
   where on the printer's screen to find it.
6. The nozzles.
7. The first send.

Each list of steps ends with what the reader sees when it worked ("Shop H2S is listed under Shop
with Free"). Next: Print parts. Links: `printer-connector`, `printers-section`,
`printer-models`. Pictures: `printers-empty`, `pair-task`, `add-printer-task`, `printers-rows`,
`printer-screen`.

### 3. Print parts from Onshape, `/docs/print-parts`

The worked example through the five steps:

- **Parts.** Clicking parts in a Part Studio to add them; adding an STL file in a tab;
  quantities.
- **Settings.** Filament, Printer, Nozzle, Profile, and when to open advanced settings.
- **Layout.** How parts arrive laid their best way, Arrange, laying a part on a face, the
  placement rules in one paragraph, and the view tips.
- **Preview.** Slicing, the layer preview, and why a sliced file lasts two hours.
- **Send.** Choosing the printer, Print from, Send; or Download for a printer PenguinSlicer does
  not send to.

It ends with what PenguinSlicer keeps if the tab closes. Next: Watch a print. Pictures:
`parts-rows`, `settings-step`, `layout-step`, `preview-result`, `send-printer-choice`.

### 4. Watch a print and stop it, `/docs/watch-a-print`

- The print card's stages: sending, starting, preparing, printing, waiting for a person.
- The printer-status icon and the printer details.
- Stopping a print from the page, and what the printer does then.
- The badge when a print ends, and what "at", "between" and "by" mean in its time.
- Coming back later, in another tab or after closing it.
- Stop following, for a print nobody can hear.

It describes what the page is designed to show and says plainly that a print that fails by
itself, a stop while the printer prepares or waits for a person, and the ending's time forms
have not yet been seen at a real printer. Next: Keep the printer connector running. Links:
`send-step`, `printer-status`. Pictures: `print-card-printing`, `printer-details-printing`,
`last-ending-note`.

### 5. Keep the printer connector running, `/docs/run-the-printer-connector`

In task order, keeping every anchor the redirects list:

- before you start: where the printer connector is;
- check that it is running;
- start it;
- restart it;
- after the update: getting your printer back;
- bringing the printer connector up to date (a restart fetches the new code);
- after the computer restarts;
- a computer that starts it by itself;
- moving the printer connector to another computer;
- if a command does not work;
- where its log is.

Next: Add a filament and make your own profile. Links: `printer-connector`. Pictures: none. Its
screen is shown as text in a code block.

### 6. Add a filament and make your own profile, `/docs/filaments-and-profiles`

- When to add a filament and when to add a profile.
- Adding a filament from the catalog: the search and the menus, and why a second copy is named
  "… 2".
- Making a profile: Start from, What it is for, Layers, What it changes.
- Changing advanced settings in a profile, with a value for each nozzle flow.
- Save as profile, from a plate that printed well.
- What other users see after a save, and the line "The configuration changed after these parts
  were sliced.".
- Putting back an earlier save from the History when a change went wrong.

It says that a profile an Onshape group made has not yet been printed at a real printer. Next:
When something goes wrong. Links: `filaments-section`, `advanced-settings`,
`configuration-area`, `built-in-profiles`. Pictures: `add-filament-search`, `filament-section`,
`profile-screen`, `profile-advanced`, `save-as-profile`, `history-entries`.

### 7. When something goes wrong, `/docs/when-something-goes-wrong`

First, how PenguinSlicer handles problems, before any list:

- The message colours: red holds you on the step, amber is a caution, grey informs, green says
  something was done.
- A notification.
- The line under the step tabs while PenguinSlicer retries by itself, and why it waits before
  saying anything.
- The two kinds of failure. "Something went wrong inside PenguinSlicer." and what to tell
  PenguinSlicer developers: what you were doing and when. There is no code to copy, since the
  log keeps the rest.
- Slice failures, and the button that takes you back to the step that fixes them.

Then **the troubleshooting path for the printer connector**, as numbered checks that each end
with what you see when it worked:

1. Read the word on the printer-status icon.
2. Open the printer details and read the case's steps.
3. Offline means the printer connector: check that it is running, and restart it.
4. A printer that does not answer: check that it is on and on the same network. If its IP
   address changed, the printer connector follows the printer to a new address on its own
   network; otherwise change the address on the printer's screen in the Printers section.
5. The access code is rejected: change it there.
6. "needs a restart to take PenguinSlicer's update".
7. A print that does not start: the two modes.
8. The printer connector's own screen and its connection check.

Then three more situations: a print that fails at the printer, another user's change to the
configuration, and the work kept across a reload. As the last how-to page it ends with Previous alone.
Links: `errors` throughout, `printer-connector`, `printer-status`. Pictures: `preview-failure`,
`printer-not-connected`, `panel-line-retrying`, `configuration-changed`.

### Signing in, signing out and your Onshape group, `/docs/signing-in`

- Signing in with Onshape in a tab: the trip to Onshape and back, and a page back from a failed
  trip.
- In Onshape's panel: Connect and its small window, and what to do when the window is blocked.
- The Safari page, and the browsers that work.
- Sign out (in a tab only), and the signed-out page.
- What is kept in the browser and for whom.
- Being in several Onshape groups: choosing one in a tab. In Onshape's panel the Onshape group
  follows the document, and the panel remembers that for 24 hours.

Complete: every sentence of `plain_pages.py` and the sign-in's sentences quoted or covered.
Pictures: `group-details` (the Onshape group menu in a tab).

### The Parts step, `/docs/parts-step`

Every control:
- the upload area and its units switch;
- a click in Onshape, and the prompt;
- a part's row: its picture, name, units, quantity and remove;
- a part still arriving;
- Remove all parts and its question;
- the limits on what can be printed together and on a part's size;
- every refusal and notification of the step.

Pictures: `parts-rows`, `parts-refused`.

### The Settings step, `/docs/settings-step`

- Filament, Printer, Nozzle and Profile, and how each choice limits the next: a printer greyed
  "Not for PETG", or a filament moved to the first that fits.
- The plate summary's three lines, and the pill "+2 changes" with its change details.
- The check of a profile against the printer.
- The Advanced settings button.
- The H2S's 0.8 mm nozzle: every built-in profile fails at the Preview step there. Choose
  another nozzle, or a profile with supports off.

Pictures: `settings-step`, `change-details`.

### Advanced settings, `/docs/advanced-settings`

The view:
- its two tabs, Print settings and Filament;
- the sections and quick changes;
- a changed setting's dot and bar;
- Reset and Reset all;
- what a value the printer cannot take says;
- Save as profile.

Then **every setting a user can change**, generated by the renderer from the table of settings
(`slice/src/penguin_slice/settings/table.json`, both `settings` and `filament_settings`). There
is one table per section and group. Each row gives the label, the unit, the values it takes (its
bounds or choices), and whether it follows the nozzle or is set per flow. Orca Slicer's own
explanation follows, marked "Orca Slicer:". Pictures: `advanced-settings-tabs`,
`save-as-profile`.

### The Layout step, `/docs/layout-step`

- The view and its controls: moving, turning, the orbit centre, F, Ctrl+1, Ctrl+A, Escape.
- The view tips.
- Selection and its colour.
- Laying an instance on a face, and Auto-orient.
- Arrange.
- The figures line and the status line at the top.
- Every placement rule and the message each gives.
- "print the rest later".

Pictures: `layout-step`, `layout-problem`.

### The Preview step, `/docs/preview-step`

- Submitting, the slicing card and its stages.
- Waiting while the slicer is busy or restarting.
- The result: time, filament, the layer preview and its colours, the layer bar and the view
  tips.
- The two hours a sliced file is kept, and what "expired" means.
- Slice again.
- The configuration changed after slicing.
- Every slice failure, with its buttons and Details.

Pictures: `slicing-card`, `preview-result`, `preview-failure`.

### The Send step and the print card, `/docs/send-step`

- The printer choice and its four outcomes:
  - it sends;
  - it slices again for another printer type;
  - it is held for a nozzle the printer type lacks, with Change settings and Go back;
  - it cannot send.
- The nozzle's lines.
- Print from: the filament source.
- The plate-clear line.
- Send and its menu, and Download.
- Every stage of the print card, Cancel sending, Stop following, and the last-print note.

Pictures: `send-printer-choice`, `send-nozzle-held`, `print-card-printing`.

### The printer-status icon and the printer details, `/docs/printer-status`

- Every state word the icon shows (`PRINTER_STATES` of `wizard/src/printer-model.js` but those
  of `OF_BEFORE`): no printer, not heard from, offline, sending, starting, preparing, printing,
  waiting for a person, Not connected, not understood, free.
- The badge, and how long an ending stays news: 12 hours.
- The printer details' lines.
- The printer notice in amber.
- The time forms.
- Several printers, and which one the icon follows.

Pictures: `printer-details-printing`, `printer-details-several`, `last-ending-note`.

### The configuration area and the History, `/docs/configuration-area`

- The gear, and who may open it: every user of the Onshape group.
- The band, and the list or menu of sections.
- The six rules of the navigation in plain words: one screen edited at a time, the question on
  leaving with changes, and where Back goes.
- Saving and its green line.
- The three conflict messages when another user saved first.
- A saved configuration that cannot be used.
- The History: its entries, Download, Put back, Put back from a file and its question, and what
  is kept (the newest 100 saves). Download and Put back from a file are believed, not seen,
  inside Onshape's panel; a browser tab does the same job.

Pictures: `config-area-320`, `config-conflict`, `history-entries`, `history-file-question`.

### Printers, printer connectors and nozzles in the configuration area, `/docs/printers-section`

- The rows and every status line.
- A printer's screen: its name; the three values, fetched once, and why they are shown only
  there; Change and Do not change; the nozzles.
- A printer connector's screen.
- Add a printer connector.
- Add a printer and every result.
- For download, and Add a printer type for download.
- The removal questions.
- The limits.

Pictures: `printers-rows`, `printer-screen`, `connector-screen`, `for-download`.

### Filaments and profiles in the configuration area, `/docs/filaments-section`

- A filament's section: This filament; From PenguinSlicer's catalog, with its lost and no longer
  offered lines; Add a filament; Remove this filament.
- A profile's screen: Name, What it is for, Layers, What it changes, Also set by.
- A setting PenguinSlicer no longer has, and Drop this setting.
- Add a profile, and Remove this profile.
- A profile's advanced settings: a value per flow, and the ceiling of a temperature.

Pictures: `filament-section`, `add-filament-search`, `profile-screen`, `profile-lost-setting`,
`profile-advanced`.

### The printer connector, `/docs/printer-connector`

- What it is, and why it exists: the printer takes commands only on its own network.
- What it needs: Python through `uv`, and a computer that stays on.
- Its file, and how it fetches its code at each start.
- Every line its screen shows.
- The connection check: each step and its sentence (the six `delivery.check_*` codes).
- Its settings file, and why its files hold access codes.
- How many printers it serves (10), and how many printer connectors an Onshape group may have
  (20).
- Its log.

Pictures: none.

### Printer models and nozzles, `/docs/printer-models`

It keeps every anchor the redirects list:
- what PenguinSlicer needs;
- what this changes on the printer;
- turning the two modes on, with a section per family: H2, X1, P1, A1 and the P2S;
- if a print does not start;
- which models PenguinSlicer sends to: each model's standing in words, held to printer
  delivery's table of model families;
- two-nozzle printers;
- nozzle sizes and flows, and the H2S's 0.8 mm nozzle refused by every built-in profile;
- "First prints on a new model": what may be wrong until then, what PenguinSlicer developers do
  with first prints, and which prints help most.

It says plainly that the P2S is sliced for and not yet sent to, that the X1, P1 and A1 families
are supported on belief until a first print, and that the H2D is not offered. Pictures: none.

### The built-in profiles, `/docs/built-in-profiles`

The PETG profiles document, rewritten in the brief's style:
- the four profiles;
- what every profile shares;
- the flow limit;
- the settings, profile by profile;
- what the profiles cost on the sliced parts;
- what is left out;
- what tests would settle.

The evidence it rests on is described as reports from people who print PETG on Bambu Lab
printers. The pages it cites keep their addresses, which the word rule does not read. Its
headings may change, since no link uses its anchors today (the redirect row lists none).
Pictures: none.

### Errors and warnings, `/docs/errors`

Organised by where the reader sees the message. Each entry gives what they see (the quoted
sentences), what it means, what PenguinSlicer does by itself, and what to do. Sections:

- adding parts;
- the Layout step;
- a slice that fails, the 0.8 mm nozzle among them;
- the Send step and a print;
- Not connected: each case of a printer that cannot be connected to, from `connector_offline`
  to `connector_needs_restart` and `not_known`;
- the configuration area;
- signing in and Onshape;
- the printer connector's screen;
- warnings in amber: the printer notice, "may not take commands from PenguinSlicer", a model's
  standing, the configuration changed, standard nozzle values on a High Flow nozzle, no longer
  offered, lost;
- "Something went wrong inside PenguinSlicer.", which covers every code of the service's kind at
  once.

Each section carries a coverage mark ([rule 5](#the-documentation-check)). Pictures:
`preview-failure`, `printer-not-connected`.

### Limits and figures, `/docs/limits`

One table. Each row gives the limit in plain words, its figure, why it exists in one sentence,
and a figure key the check reads (rule 6). Rows *proposed* from the code as built:

- instances printed together (150);
- different parts;
- a part's size (7.5 MB);
- a sliced file's size (50 MB);
- how long a sliced file is kept (2 hours);
- filaments in a configuration (20);
- profiles per filament (20);
- a name's length (40 characters);
- nozzles on a printer (8);
- printers on a printer connector (10);
- printer connectors in an Onshape group (20);
- saves the History keeps (100);
- how long an ending stays news (12 hours);
- how long a part waits in the browser (12 hours).

Pictures: none.

### Words PenguinSlicer uses, `/docs/glossary`

One section per term, its heading the term. Each section says what the term is, where the reader
meets it, and links to the page that covers it. The terms:

> access code, advanced settings, built-in default, catalog, configuration, configuration area,
> Developer Mode, filament, filament source, High Flow, History, instance, LAN Only Mode, Layers,
> model, nozzle flow, Onshape group, printer connector, printer details, printer type,
> printer-status icon, profile, serial number, slice, sliced file, step, view tips.

The **enforced terms** are the product's own multi-word names, which an ordinary sentence would
not use in another sense. These are the only terms the check's first-use rule reads (rule 7),
kept in `docs/user/order.json` under `enforced_terms`:

> Onshape group, printer connector, configuration area, printer-status icon, printer details,
> printer type, nozzle flow, High Flow, LAN Only Mode, Developer Mode, access code, serial
> number, sliced file, built-in default, filament source, advanced settings, view tips.

### The page for a missing address

`not-found`: "There is no documentation page at this address." and a link to the contents. It is
not in the contents or the reading order.

## Navigation and the reading order

- **The reading order** is the how-to pages' numbers: `getting-started`, `set-up-a-printer`,
  `print-parts`, `watch-a-print`, `run-the-printer-connector`, `filaments-and-profiles`,
  `when-something-goes-wrong`.
  - It is written once, in `docs/user/order.json`, which also holds the contents' groups and the
    enforced terms.
  - The renderer, the check and the export read it from there.
- **The lines the renderer adds.** The band, the navigation, the line above the title, the
  section list and a how-to page's Previous and Next, as
  [docs/user/README.md](../user/README.md#what-the-renderer-writes) describes them. A how-to
  page's title carries its number. The renderer writes all of these from `order.json`; a source
  never writes them.
- **Layout.** No script. Three columns in a wide window (the navigation, the page, the section
  list), two below 1240 px, one below 900 px with the navigation under the page; these three
  widths are the stylesheet's only media queries. The page is up to 60 rem wide and its
  paragraphs 50 rem. Tables are laid out from what their cells hold and scroll inside
  themselves, as code blocks do.
- **Type and spacing.** One type scale, `wizard/src/css/type.css`, shared with the panel: seven
  text sizes each with its line height, two weights, one letter spacing for capital labels and
  eight spacing steps. The site uses body text 16/24, table and navigation text 14/20, capital
  labels 12/16, and headings 18/24, 22/28 and 30/36.

## Redirects, the anchors they keep, and published addresses

**The redirect answer.** `GET /guides/<guide>` answers `301`, with `Location` the new address
and `Cache-Control: public, max-age=86400` (*proposed*: a day, so a mistake in the table is not
cached forever).

**What happens to the fragment.** `Location` carries no fragment except where its row names one.
A browser carries the old address's fragment over a redirect whose `Location` has none, so
`/guides/printer-connector#restart-it` lands on `/docs/run-the-printer-connector#restart-it`.
For `/guides/first-prints-on-a-new-model`, the row's own fragment replaces an old link's
fragment. No link uses that page's inner anchors, and the section it lands on is the right one.

Any other `/guides/<name>` answers `404` `front.no_such_request`, as today.

| Old address | `Location` | Anchors the new page must have |
|---|---|---|
| `/guides/printer-connector` | `/docs/run-the-printer-connector` | `after-the-update-getting-your-printer-back`, `before-you-start-where-the-printer-connector-is`, `check-that-it-is-running`, `start-it`, `restart-it`, `after-the-computer-restarts`, `a-computer-that-starts-it-by-itself`, `moving-the-printer-connector-to-another-computer`, `if-a-command-does-not-work`, `where-its-log-is` |
| `/guides/bambu-lab-printer-ready` | `/docs/printer-models` | `what-penguinslicer-needs`, `what-this-changes-on-the-printer`, `turning-the-two-modes-on`, `the-h2-family-the-bambu-lab-h2s`, `the-x1-family-the-bambu-lab-x1-carbon-x1-and-x1e`, `the-p1-family-the-bambu-lab-p1p-and-p1s`, `the-a1-family-the-bambu-lab-a1-and-a1-mini`, `the-bambu-lab-p2s`, `if-a-print-does-not-start`, `which-models-penguinslicer-sends-to` |
| `/guides/first-prints-on-a-new-model` | `/docs/printer-models#first-prints-on-a-new-model` | `first-prints-on-a-new-model` |
| `/guides/petg-profiles` | `/docs/built-in-profiles` | none |

**Published addresses.** `docs/user/published.json` lists every address ever linked from the
wizard's link module or a help text, each as `<page>#<anchor>`. The renderer adds each new one
and never removes one. The check fails when a listed address no longer resolves, either directly
or through a row of `docs/user/redirects.json`, which lists the redirects inside `/docs` (a
renamed page or anchor, from then on). The table of `/guides/` redirects above also lives in
`redirects.json`. `docs.py` reads it at start, and the check reads it, so it is written once.

**The wizard's links** move to `wizard/src/docs-links.js`, one exported object of relative
addresses, each a documentation page and an anchor:

| Link | Old address | New address |
|---|---|---|
| The printer connector: check and start, restart, after the update, start, moving | `/guides/printer-connector#…` | `run-the-printer-connector#…` |
| How to pair a printer | GitHub | `set-up-a-printer` |
| How to update it | GitHub | `run-the-printer-connector#bringing-the-printer-connector-up-to-date` |
| Each family's section, and the models list | `/guides/bambu-lab-printer-ready#…` | `printer-models#…` |
| What the two modes change, and where to find them | `/guides/bambu-lab-printer-ready#…` | `printer-models#…` |

`outage-model.js`, `printer-model.js`, `send-choice.js`, `sending.js` and
`config/printers/section.js` import them. A relative address reaches the same front server from
a tab, from Onshape's panel and on one machine. The contract's table "The guide page the steps
link to" names the new addresses.

## Documentation sources and their Markdown

```
docs/user/
  pyproject.toml, uv.lock, Makefile   the project: markdown-it-py and mdit-py-plugins pinned
  README.md        how to write, render and export; links the writers' brief in this spec
  render.py        the renderer
  export.py        the export
  tests/           the renderer's and the export's tests
  order.json       the reading order, the contents' groups, the enforced terms
  redirects.json   every redirect, /guides/ and inside /docs, with the anchors each must keep
  published.json   every address ever linked from the wizard or a help text
  pictures.json    the list of pictures: name, reach, width, the pages that show it
  pages/<page>.md  one per documentation page (index.md is the contents; not-found.md)
  help/<help id>.md  one per help text
```

**A page source** is CommonMark with tables, with these additions. The renderer reads them, and
nothing else may be used:

- **The title** is the first `# ` heading. A how-to page's number is not written; the renderer
  adds it.
- **A picture** is `![<what it shows, for a screen reader>](picture:<name>)`, the name from
  `pictures.json`. The renderer writes `<img>` with its width and height, so nothing moves as it
  loads.
- **A link to another page** is `[label](<page>.md#<anchor>)`, rendered as
  `/docs/<page>#<anchor>`. Any other link is `https://`. A link to another kind of file,
  `http://` or a script address is refused.
- **A generated part** is the line `<!-- generated: settings-table -->`, the only one. It is
  replaced by the tables of every setting.
- **A coverage mark** is a line `<!-- covers: <kind> <name> <name> … -->`, invisible in the
  page. Its kinds are `codes`, `service-codes` (no names: every code of the service's kind),
  `cases`, `states`, `standings` and `screens`.
- **A figure** is written in the limits page's table as the figure followed by
  `<!-- figure: <key> -->`.
- **Others' words** are quoted after "Orca Slicer:" or "The printer says:" on the same line.
- Nothing else: no HTML but those comments, no diagram (the pages run no script), and no heading
  deeper than `###`.

**A help text source** is a smaller dialect, since the wizard draws it with its own builders. It
starts with front matter:

```
---
screens: config:printers/printer
---
```

`screens` is one or more screen keys, separated by spaces:
- `step:<step>`, with the step's name as the store has it;
- `advanced`;
- `config:<section>/<screen>`, where a filament's section is written `filament` and stands for
  every one.

Then the body:
- `# <title>`;
- paragraphs, and at most one bullet list;
- `**bold**` for a control's name;
- as its last line, `[Read more: <page title>](<page>.md#<anchor>)`.

No other link, no picture, no heading, no table and no HTML.

## The renderer

`make -C docs/user render` runs `render.py` over all sources. `make -C docs/user render-check`
renders into memory and exits 1 naming each output that differs; an agent runs it before
committing. The renderer uses the pinned markdown-it-py with its anchors plugin, and that plugin
is the only definition of how a heading becomes an anchor. It writes:

- `front/src/penguin_front/docs_pages/<page>.html` for each page source.
- `front/src/penguin_front/docs_pages/assets/docs.css`, made from the custom properties of
  `wizard/src/css/panel.css`'s `#wizard` rule (its colours) and the type scale of
  `wizard/src/css/type.css`, so it needs no font file. If the owner chooses the dark house style, the stylesheet and the IBM Plex fonts
  come from the owner's viewer instead, and are copied here as files.
- `wizard/src/help/screen-help-texts.js`, one module exporting `SCREEN_HELP_TEXTS`. For each help
  id it holds:
  - `title`;
  - `screens` (the front matter's keys);
  - `blocks`, each `{p: [runs]}` or `{ul: [[runs], …]}`, a run being `{text}` or `{bold}`;
  - `link` (`{text, href}`);
  - `source`, the SHA-256 of its Markdown.

  There is no markup in it: the wizard draws every run as text.
- The new addresses in `published.json`.

**The recorded inputs.** Each page records `<meta name="penguin-docs-inputs" content="<sha256>">`,
a hash over its Markdown, the bytes of each picture it shows, the table of settings for the page
with the generated part, `order.json`, and the stylesheet. Assets are referenced as
`/docs/assets/<name>.<first 12 hexadecimal characters of the file's SHA-256>.<ext>`. The files
keep their plain names in the folder; only the address carries the hash.

**What it refuses**, naming the source and line:
- a link it cannot resolve, or an anchor the target page lacks;
- a picture not in `pictures.json` or not taken;
- a construct outside the dialect;
- a help text over its budget.

The documentation check holds the same things over the committed outputs, so the suite needs
neither the renderer nor its library.

## Serving

`front/src/penguin_front/docs.py`, registered beside the other routes. `guides.py` keeps only the
redirects, read from `redirects.json`.

**Reading the files.** The folder is read once per process into a module-level cache keyed by the
folder's path. Each application the suite builds shares that read, so the guide pages' read per
`create_app` goes away. A rendered page that cannot be read stops the start, naming the folder.
The build record gives the front suite's time before and after.

**The routes.**
- `GET /docs` serves `index.html`.
- `GET /docs/` answers `308` to `/docs`.
- `GET /docs/<page>` serves `<page>.html` for a name of lower-case letters, digits and single
  hyphens that is a rendered page other than `index` and `not-found`.
- `GET /docs/assets/<name>.<hash>.<ext>` serves a file of `assets/` or `assets/pictures/` only
  when `<hash>` is that file's hash in this release. Any other hash, and any other name, answers
  `404` `front.no_such_request`. The file's kind comes from the existing fixed table.

**Every answer.** No sign-in is read and no cookie is set. Each carries
`X-Content-Type-Options: nosniff` and `Referrer-Policy: no-referrer`.

**A page answer** carries:
- `text/html; charset=utf-8`;
- `Content-Security-Policy: default-src 'none'; style-src 'self'; img-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'`;
- `Cache-Control: no-cache`;
- an `ETag` of the page's bytes, answering `304` to a matching `If-None-Match`.

These replace the front server's default `no-store` for these routes only (through
`penguin_page_file`).

**An asset answer** carries `Cache-Control: public, max-age=31536000, immutable`.

**A missing page.** A name that is no page answers `404` with `not-found.html`, so the person who
followed the link gets a page they can use. It writes `docs_not_found` with `asked`: the name,
cut at 64 characters, with characters outside the name's form replaced by `?`. It is not an
`error` line.

**The `docs_page` line.** Each page answered `200` or `304` writes `docs_page`, with `page` and
`from`. `from` is `help` when the query holds `from=help`, else `null`; any other query is
ignored. A shared link that keeps `from=help` also counts as from help.

**The limit on the lines.** At most 600 `docs_page` and `docs_not_found` lines an hour together
(*proposed*: `DOCS_LINES_PER_HOUR`). Past that, the rest are counted, and one
`docs_lines_dropped` with `count` is written when the hour ends or at the stop. No line carries
the client's address, a user or a cookie. Sentry's table routes all three lines nowhere.

**What else changes, and what does not.**
- `test_rules.py`'s lists of built routes and page files, `test_identity.py`'s set of paths
  without a sign-in, `requests_timing.py`'s fixed prefixes and `sentry.py`'s `FIXED_PREFIXES`
  gain `/docs`.
- `/robots.txt` stays as it is ([the owner's choices](2026-12-21-documentation-design.md#search-engines)).

## The help icon and the help overlay

**Markup** (`wizard/src/index.html`).
- A button in each of the three "PenguinSlicer" lines:
  - `#screen-help-open` in `#wiz-header`'s `.brand-row`, before `#pstat`;
  - `#adv-screen-help-open` in advanced settings' `.adv-brand`;
  - `#cfg-screen-help-open` in the configuration area's brand line.
- Each is `<button type="button" class="screen-help-open" aria-haspopup="dialog">` holding an
  inline SVG of a question mark in a circle (Material's "help outline" path, as the statbotics
  mirror's icon).
- Each has the panel's tooltip "Help" (`SCREEN_HELP_TIP`), and the accessible name "Help: <screen
  name>" (`SCREEN_HELP_NAME`), kept in step with the help text chosen.
- One dialog follows `#config`: `<dialog id="screen-help" class="screen-help-sheet"
  aria-labelledby="screen-help-title">`. It holds:
  - `.screen-help-kind` ("Help", `SCREEN_HELP_KIND`);
  - `h2#screen-help-title`;
  - `#screen-help-close`, an × with the accessible name "Close help" (`SCREEN_HELP_CLOSE`);
  - `#screen-help-body`;
  - `#screen-help-foot`.
- `tests/page.test.js`'s list of ids not in the mockup gains these eight.

**Style** (`wizard/src/css/screen-help.css`, linked from `index.html`; `panel.css` untouched).

The icon:
- The glyph is 20 px in the accent `#2f81f7`, with negative block margins so the line keeps
  its height, as the gear does.
- A `::before` of 32 by 32 px, centred, takes the press.
- Its hover is the step tab's light hover, and its focus is visible as the panel's other icons'.

At 320 px the line holds "PenguinSlicer", the printer-status icon's widest word with its badge,
and the help icon. `test_printer_icon.py`'s checks at 320 px keep passing with it.

The dialog:
- Below 480 px of panel width it covers the panel: `inset: 0`, the panel's white, 14 px padding.
- From 480 px it is a sheet at the right edge, full height, with a hairline at its left. Its
  width is two thirds of the panel's, 420 px at least and 800 px at most
  (`clamp(420px, 66.667cqw, 800px)`), so it widens with Onshape's panel.
- The backdrop is the panel dimmed: `::backdrop` at `rgba(31, 35, 40, 0.35)`.
- Body text is 14 px with line height 1.45, and the title 18 px, as the panel's.
- The body scrolls inside the dialog, and the foot stays at its bottom.
- Widths come from the panel's container queries. `#wizard` fills the viewport, and the browser
  test checks the width at each figure.

**Behaviour** (`wizard/src/help/screen-help-overlay.js`,
`createScreenHelp({doc, store, reports, texts})`).

- **Opening.** A press, Enter or Space on a help icon chooses the help text (below), fills the
  dialog through `telling.js`'s text builders, and calls `showModal()`. The browser makes the
  rest of the page inert and keeps Tab inside. The focus goes to `#screen-help-close`.
- **Closing.** `#screen-help-close`, Escape (the dialog's `cancel`), or a press on the backdrop
  (a press whose target is the dialog itself, outside its box). The focus goes back to the help
  icon that opened it.
- **The link in the foot.** It carries `target="_blank"`, `rel="noopener"` and
  `referrerpolicy="no-referrer"`. Its `href` is the help text's link with `from=help` added to
  the query. The overlay draws no link when the `href` is not a relative `/docs/` address.
- **While it is open,** the store's `screenHelpOpen` is true, and neither moment of reloading for
  a new version reloads. Once it closes, the idle moment counts from then.
- No request is made to open it.

**Which help text** (`wizard/src/help/screen-help-choice.js`, `screenHelpFor(state, texts)`,
pure). The configuration area tells the store which screen it draws as `configScreen:
{section, screen}`; this is the store's one new field. Advanced settings is the store's existing
`advanced`. The current screen's key is worked out in this order:

1. When `configOpen` is true: `config:<section>/<screen>`. A filament's section is turned into
   `filament` with `filamentIdOf` from `config/sections.js`.
2. Else, when `advanced` is true: `advanced`.
3. Else: `step:<step>`.

The help text chosen is the one whose `screens` holds that key. A key no help text holds falls to
`config:printers/list` inside the configuration area, and to the step's text outside it. A
question, a conflict or a state of a screen keeps its screen's key.

The screen names are imported, never written as literals:
- `FILAMENT_SCREENS`, `ADD_FILAMENT_SCREENS` and `HISTORY_SCREENS` from `config/sections.js`;
- `ADD_DOWNLOAD_SCREEN` from `config/for-download.js`;
- `PRINTERS_SCREENS`, a new export of `config/printers/section.js` (`list`, `printer`,
  `connector`, `pair`, `add`), which its own `screens` object is built from.

## The help texts

**Budget**, held by the documentation check:
- the title is at most 40 characters and is the screen's own name;
- the body is at most 140 words, in at most four blocks;
- there is exactly one link, last, to a documentation page and an anchor that exists.

*Proposed* shape: one sentence on what the screen is for; two to four things the user does there
(a bullet list where they are separate actions); and one sentence on what most often goes wrong
there and what to do. `step-layout` and `step-preview` mention the view tips.

| Help id | `screens` | "Read more" goes to |
|---|---|---|
| `step-parts` | `step:parts` | `parts-step` |
| `step-settings` | `step:settings` | `settings-step` |
| `step-layout` | `step:layout` | `layout-step` |
| `step-preview` | `step:preview` | `preview-step` |
| `step-send` | `step:send` | `send-step` |
| `advanced-settings` | `advanced` | `advanced-settings` |
| `config-printers` | `config:printers/list` | `printers-section` |
| `config-printer` | `config:printers/printer` | `printers-section#a-printers-screen` |
| `config-connector` | `config:printers/connector` | `printers-section#a-printer-connectors-screen` |
| `config-pair` | `config:printers/pair` | `set-up-a-printer#add-the-printer-connector` |
| `config-add-printer` | `config:printers/add` | `set-up-a-printer#add-the-printer` |
| `config-add-download` | `config:printers/add_download` | `printers-section#for-download` |
| `config-filament` | `config:filament/filament` | `filaments-section#a-filaments-section` |
| `config-add-filament` | `config:add_filament/search` | `filaments-and-profiles#add-a-filament` |
| `config-profile` | `config:filament/profile` | `filaments-section#a-profiles-screen` |
| `config-add-profile` | `config:filament/add_profile` | `filaments-and-profiles#make-a-profile` |
| `config-profile-advanced` | `config:filament/profile_advanced` | `filaments-section#a-profiles-advanced-settings` |
| `config-history` | `config:history/entries` | `configuration-area#the-history` |

A task (Add a printer connector, Add a printer, Add a filament, Add a profile) links to the how-to
page, since the reader is doing it now. A screen links to its reference page. The printer
details, the Onshape group menu and the pages before signing in have no help text, and the icon
shows the step's.

## The help lines

**The page's side** (`wizard/src/reports.js`). `screenHelpLine(what, fields)` sends
`screen_help_opened` (`help`, `in_onshape`) and `screen_help_link_followed` (`help`,
`docs_page`) through `POST /api/reports/failure`, with exactly the contract's fields.

- **Its own budget.** At most `SCREEN_HELP_LINES_PER_MIN` (*proposed* 4) in any 60 seconds, held
  apart from `take()`. A line over that budget is dropped, never waited for.
- **Once per help id.** Each line at most once per help id per page load, from the overlay's two
  sets.
- **Its own family** in `groupOf`, `'screen help'`. A refused help line stops only the help lines
  for the page load.

**The front server's side** (`front/src/penguin_front/reports.py`).
- `WHAT_KINDS` gains both lines as notes.
- They are counted on their own limit, not the reports' six a minute per page or thirty per user:
  `SCREEN_HELP_LINES_PER_PAGE_PER_HOUR` (*proposed* 40, more than the 36 a page load can send) and
  `SCREEN_HELP_LINES_PER_USER_PER_HOUR` (*proposed* 200). A refused line is not counted.

**The changeover, both ways.**
- A page of this release talking to a front server of before is refused `400`
  `front.bad_request`. That refusal ends only `'screen help'`. A refused report is counted by
  neither of that server's limits, so the failure reports and the printer lines go on.
- A page of before never sends a help line to a front server of this release.

The contract's examples: `report-failure-screen-help-opened.json` and
`report-failure-screen-help-link-followed.json`.

## Pictures

**The command.** `make -C wizard docs-pictures` builds the wizard and runs
`tests_browser/docs_pictures.py`.

- It starts `FakeFrontServer(DIST, printer=True)` with the scene, and takes each picture of
  `docs/user/pictures.json` in Chromium, with the WebGL recipe the `look-*` targets already use
  for the Layout and Preview steps.
- It writes `front/src/penguin_front/docs_pages/assets/pictures/<name>.png`, and the manifest
  `pictures/manifest.json`: each picture's size, pixel size and SHA-256, and the hash of
  `wizard/src` it was taken from.
- It writes a file only when its bytes changed, so a retake of one screen changes one file.
- With `CHECK=1` it writes into a scratch folder, prints the names that differ, and writes
  nothing in the checkout. CHECK runs in the agent container with the pinned Chromium; another
  machine draws every picture slightly differently. It is an item of the whole-change review's
  checklist.
- It is not a test. Each step waits on an event, never on a duration, and it reaches nothing
  outside the machine.

**The scene** (`tests_browser/docs_scene.py`) answers, from its own data, every request a
pictured screen makes:
- `/api/me`: the user Sam Rivera, in one Onshape group, Quillmont Makers;
- the configuration (`new_answer(name="Quillmont Makers")`, with its filaments and profiles);
- `/api/printers`, `/api/printer` and `/api/printer/mine`: the printer connector Shop, with the
  printers Shop H2S (Bambu Lab H2S, 0.6 mm High Flow and 0.4 mm standard nozzles) and Lab P1S,
  and another user, Alex Chen;
- a printer's three values: IP addresses in 192.0.2.0/24, and a serial number and an access code
  made of letters that spell nothing;
- the History's entries, the catalog's search and the parts. The parts are the kept trial parts,
  named `bracket` and `pulley`, never the fakes' default part name.

The browser's clock is fixed at Tue 2026-12-15 10:30, in the time zone America/Los_Angeles, so
times in pictures are the same on every machine. A request the scene does not answer fails the
picture, so no contract example or fake default reaches one.

**The check of each picture.** Before writing a picture, the command reads the panel's
`innerText` and every `title`, `aria-label`, `placeholder` and `value`. It refuses the picture,
naming the text found, on any of:
- a word of rule 1;
- an IPv4 address outside 192.0.2.0/24, 198.51.100.0/24 and 203.0.113.0/24;
- a person's, Onshape group's, printer's or printer connector's name, or a serial number, that
  the scene does not hold.

**Reaching each screen.** A picture reaches its screen through the passing walks' reaches
(`test_stage3_walk.py`, `look_printer.py`, `look_configuration_<unit>.py`), or through a reach of
its own in `docs_pictures.py`. It never uses `look-preview-step`, `look-final-fixes`,
`look-settings-step` or `look-panel-feedback`, which are recorded as broken.

**Size.** Each picture is taken at the listed width (480 px unless the row says 320) and twice the
pixel density, cropped to the panel and to at most 900 px of height (CSS). Each file is at most
300 KB and all together at most 8 MB. The command refuses a picture over its budget, and the
front server's suite holds both figures exactly from the files.

### The list of pictures

| Name | Screen and state | Width |
|---|---|---|
| `parts-empty` | The Parts step with no part | 480 |
| `header` | The header alone: configuration name, icons and tabs (an element shot) | 480 |
| `group-details` | The Onshape group menu in a tab, two Onshape groups | 480 |
| `parts-rows` | The Parts step with two parts, one with quantity 2 | 480 |
| `parts-refused` | A part refused for its size, the red message at the top | 480 |
| `settings-step` | The Settings step, PETG · Structural on Shop H2S | 480 |
| `change-details` | The pill "+2 changes" open | 480 |
| `advanced-settings-tabs` | Advanced settings, the Print settings tab, one value changed | 480 |
| `save-as-profile` | Save as profile open | 480 |
| `layout-step` | The Layout step after Arrange | 480 |
| `layout-problem` | Two instances too close: the status line and the red message | 480 |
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
| `printer-not-connected` | The printer details: Not connected, access code rejected, its steps | 480 |
| `panel-line-retrying` | The line under the tabs while a request is retried | 480 |
| `printers-empty` | The Printers section with no printer connector | 480 |
| `pair-task` | Add a printer connector | 480 |
| `add-printer-task` | Add a printer, fields filled | 480 |
| `printers-rows` | The Printers section with Shop and its two printers | 480 |
| `printer-screen` | Shop H2S's screen: its values shown, its nozzles | 480 |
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

## The documentation check

`contracts/scripts/check_docs.py` uses the standard library only, like the contracts' other
checks.

- It reads the documentation sources, the committed rendered pages and help texts' module, and
  the sentence sources.
- It prints each fault with its file and line and exits 1; otherwise it prints "ok".
- It extracts the sentence patterns once per run. *Proposed* target: about two seconds, printed
  by its test so drift is seen.
- `--self-test` runs every rule over the small fixture tree `contracts/scripts/fixtures/docs/`,
  with one fault of each kind planted, and checks each fault is found.
- The front server's fast suite runs both (`tests/test_docs_check.py`). No other suite runs it.
- It imports `CONTRACTION_RE`, `RETIRED_PHRASES`, `NOT_THE_CONNECTORS_WORDS`, `GROUP_RE` and the
  JavaScript string scanner from `check_user_words.py`, never copying them.

The rules:

1. **Words never used.** In every page source, help text and the scene's strings:
   - "student", "mentor", "team" and "FRC" (whole words, any case, with plurals), and "6238";
   - a contraction;
   - a retired phrase, or the connector's placing words;
   - "group" not after "Onshape ".

   Code spans and link targets are not read.
2. **Quoted sentences.** Every text in straight double quotes in a page source or help text must
   match a **sentence pattern**, unless it follows "Orca Slicer:" or "The printer says:" on its
   line. The sentence sources are:
   - `wizard/src/**/*-sentences.js`, `wizard/src/sentences.js`, `wizard/src/service-words.js`;
   - `front/src/penguin_front/plain_pages.py`;
   - the `message` and `remedy` of the error modules (`slice/src/penguin_slice/errors.py`,
     `front/src/penguin_front/errors.py`, `delivery/relay/penguin_delivery_relay/errors.py`);
   - the connector's screen lines and its connection check's sentences
     (`delivery/connector/penguin_delivery_connector/telling.py` and `connection_check.py`;
     *proposed*: the builder confirms these are where they live);
   - the `message`, `remedy` and hint of the contracts' examples;
   - the quoted sentences of `contracts/error-report.md` and `contracts/wizard-front-server.md`.

   Docstrings, comments and the first argument of any `log.write` are not sentence sources.
   Adjacent literals are joined. In a pattern, `${…}`, `{…}` and `<…>` match any run of 1 to 60
   characters with no sentence end. A pattern with fewer than three literal words is not used,
   so a bare placeholder matches nothing. The quote must match the whole pattern, after spaces
   are made single. A sentence the code builds from pieces is quoted by a piece, or said without
   quotes.
3. **Bold names.** Every `**…**` in a page source or help text must equal a string literal of
   the wizard's sentence sources (a control's, a step's or a screen's name).
4. **Links and anchors.** Read from the rendered pages' `id` and `href` attributes:
   - every link of a page and of a help text resolves to a page and an `id` on it;
   - every address in `wizard/src/docs-links.js` resolves;
   - every address in `published.json` resolves, directly or through `redirects.json`;
   - every anchor `redirects.json` lists exists;
   - no `http://`, and no link to a file.
5. **Coverage.** The union of a page's coverage marks must equal:
   - for `errors`, every code under "Every code and its kind" of `contracts/error-report.md` of
     the kind "Can act on", but those whose Note cell begins "Never shown" or "Nothing:";
   - `service-codes`, standing for every code of the service's kind;
   - every name of `outage.case` (`CASES` and `NEEDS_RESTART` of `wizard/src/outage-model.js`);
   - every standing (`STANDINGS` of `delivery/relay/penguin_delivery_relay/model_families.py`);
   - for `printer-status`, every state of `PRINTER_STATES` in `wizard/src/printer-model.js` but
     the keys of `OF_BEFORE`;
   - across the reference pages, `screens`: every screen key that a help text's front matter
     names.

   A new code, case, standing, state or screen without a mark fails the check. The contract
   gains a Note "Never shown: no relay of now sends it" on `delivery.already_paired` and
   `delivery.unpair_while_printing`, so its Note column is the only list.
6. **Figures.** Each `figure` key on the limits page names a row of the script's `FIGURES`: a
   file and a regular expression that reads the constant's value. Examples:
   - `MAX_INSTANCES` in `wizard/src/geometry/constants.js`;
   - `FILAMENTS_MAX` in `wizard/src/config/filaments/filament-model.js`;
   - `NOZZLES_MAX` in `wizard/src/config/printers/printers-model.js`;
   - `NEWS_WINDOW_H` in `wizard/src/page-constants.js`;
   - `MAX_PROFILES` in `front/src/penguin_front/configuration_formats.py`, whose pattern reads
     the chained form `MAX_FILAMENTS = MAX_PROFILES = 20`.

   The figure written must equal the constant, in the page's units. A row whose expression
   matches nothing fails, so a rename is noticed.
7. **Glossary.** Every term of the glossary has a section. On every other page, the first use of
   each enforced term outside headings and code is a link to its glossary anchor.
8. **Reading order.**
   - `order.json` names every page source once: the how-to pages in order, the reference pages in
     groups, and the contents and `not-found` apart.
   - A how-to page links to no later how-to page.
   - The how-to pages' numbers follow the order.
9. **Help texts.**
   - One source for each help id, and no help id without a source.
   - The screen keys of the help texts are distinct.
   - Each help text is within its budget, with its link last and to `/docs/`.
10. **The scene.** Every string of `tests_browser/docs_scene.py` passes rule 1. Every IP address
    in it is in one of the three documentation ranges.

What the check cannot read, the reviews do: whether a quoted sentence is the one the reader will
see at that point, whether a paraphrase is true, and the voice.

## The export and the cold reader

`make -C docs/user export OUT=<folder>` (`export.py`) writes:
- every rendered page as `<page>.html`, with its links rewritten to the files beside it;
- the stylesheet and the pictures under `assets/`;
- `READING-ORDER.txt`: the how-to pages in order, then the reference pages in their groups;
- `help-texts.txt`: every help text as plain text under its help id and screen, for the
  voice-and-audience review only.

It refuses a folder that is not empty. The folder holds no source, no spec and no address of the
repository.

**The cold reader's run:**

1. The orchestrator exports into a scratch folder outside the checkout and removes
   `help-texts.txt` from that copy.
2. The reviewer is briefed with only the folder's path and the audience sentence: has 3D printed
   before, knows Onshape, new to PenguinSlicer. The brief forbids reading anything outside the
   folder.
3. The reviewer reads `READING-ORDER.txt`, then the how-to pages in order, then the reference
   pages, and checks what the design's Verification lists.
4. The reviewer writes numbered findings, each with its page and paragraph, and stops.
5. After the fixes, one second pass reads the changed pages only.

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

And the project's rules, from [Rules](../../contracts/error-report.md#rules) of the error
report's contract:

- **Say it as a support engineer would say it aloud.** Name who does what. Use the words people
  use: offline, online, connect, rejected, restart, network, access code. Say what was seen
  rather than a guessed cause, and use only what is known at that point.
- **A step is one action** that a person who has never seen this printer or this program can do
  exactly. It says where ("on the printer's screen", "in the Printers section"). A list of steps
  ends with what the reader sees when it worked.
- **The printer connector's computer is placed by its network,** never by its distance from the
  printer: "the computer running the printer connector", "on the same network as the printer".
  Never beside, next to, near, by or at the printer.
- **Words.**
  - "Plate" is not the user's word for the user's work: speak of the parts and of what "can be
    printed together".
  - "Onshape group", never "group" alone.
  - A name stands as it is, never in quotation marks.
  - No contractions.
- **Never "student", "mentor", "team" or "FRC".** The reader is "you"; the others in the Onshape
  group are "other users" or "everyone in Quillmont Makers".
- **Quoting.** Quote a sentence the product shows in double quotes, exactly. Write a button or
  screen name in bold. Quote Orca's or the printer's own words only after "Orca Slicer:" or "The
  printer says:".
- **Terms.** On a page, define each term at its first use or link it to the glossary. On a how-to
  page, never repeat a reference page's lists: say what most people choose and link.
- **Help texts.** A help text is at most 140 words: what the screen is for, what you do there,
  and what most often goes wrong.
- **State only what is true as built.** Describe what the product is designed to do, never what a
  printer was seen doing. Where an item below touches what the reader does, say so plainly on that
  page. Check the overview's "What is not proven" and the plan's "For the owner when he is back"
  for items settled since Mon 2026-12-21.
  - Safari is refused with its own page. Chrome is the supported browser, Edge is tested, and
    Firefox is not tested.
  - The P2S is sliced for, not sent to. Two-nozzle printers (the H2D) are not offered.
  - The X1, P1 and A1 families are supported on what is believed of them until a first print. On
    those printers a printer's fault shows its code without Bambu Lab's sentence.
  - Every built-in profile fails at the Preview step on the H2S's 0.8 mm nozzle (Orca refuses
    their supports there).
  - No send has been made to the H2S through the printer connector of stage 2 at the time of
    writing; check the log's evidence in the overview.
  - A profile an Onshape group made, G-Flex PETG's among them, has not been printed. G-Flex PETG
    slices as Generic PETG with G-Flex's changes.
  - Which of Orca's print settings each Layers takes on printers other than the H2S was worked
    out by rule.
  - Download and Put back from a file are believed, not seen, inside Onshape's panel.
  - At the H2S, never seen:
    - a print that fails by itself;
    - a stop while the printer prepares or waits for a person;
    - an AMS beyond a print from its first slot: another slot, a change of filament during a
      print, a slot run out, a tagged spool, an AMS HT, a slot emptied before the start;
    - the cases of a printer that cannot be connected to;
    - the forms of a last print's ending.

## Files

| File | New or changed |
|---|---|
| `docs/user/` whole: `pyproject.toml`, `uv.lock`, `Makefile`, `README.md`, `render.py`, `export.py`, `tests/`, `order.json`, `redirects.json`, `published.json`, `pictures.json`, `pages/*.md` (25 and `not-found`), `help/*.md` (18) | New |
| `docs/guides/printer-connector.md`, `bambu-lab-printer-ready.md`, `first-prints-on-a-new-model.md`, `petg-profiles.md` | Removed; their content is in `docs/user/pages/` |
| `docs/guides/how-to-pair-a-printer.md` | A short pointer to `/docs/set-up-a-printer` |
| `front/scripts/render_guide.py`, `front/src/penguin_front/guide_pages/` | Removed |
| `front/src/penguin_front/docs.py`, `docs_pages/` with `assets/` and `assets/pictures/` | New |
| `front/src/penguin_front/guides.py`, `app.py` | Redirects only; the per-`create_app` load replaced by the per-process cache |
| `front/src/penguin_front/reports.py` | `WHAT_KINDS`, the help lines' fields and their own limit |
| `front/src/penguin_front/requests_timing.py`, `sentry.py` | `/docs` in the fixed prefixes; the three docs lines routed nowhere |
| `front/tests/test_guides.py`, `test_guide_models.py` | Folded into `test_docs.py` |
| `front/tests/test_rules.py`, `test_identity.py`, `test_reports.py` | The routes, the page files, the paths without a sign-in, the contract table's count, the help lines |
| `contracts/scripts/check_docs.py`, `contracts/scripts/fixtures/docs/` | New |
| `contracts/wizard-front-server.md`, `contracts/examples/wizard-front/report-failure-screen-help-*.json` | The routes, the redirects, the page lines and their examples; the table of the page the steps link to |
| `contracts/error-report.md` | The "Never shown" note on the two pairing codes |
| `wizard/src/help/screen-help-overlay.js`, `screen-help-choice.js`, `screen-help-texts.js`, `wizard/src/docs-links.js`, `wizard/src/sentences/screen-help-sentences.js`, `wizard/src/css/screen-help.css` | New (`screen-help-texts.js` rendered) |
| `wizard/src/index.html`, `main.js`, `state.js`, `reports.js`, `reloading.js`, `config/area.js`, `config/printers/section.js` | The icons and dialog, wiring, `configScreen` and `screenHelpOpen`, the help lines' budget and family, the reload's wait, the area telling its screen, `PRINTERS_SCREENS` |
| `wizard/src/outage-model.js`, `printer-model.js`, `send-choice.js`, `sending.js`, `config/printers/section.js` | The links from `docs-links.js` |
| `wizard/tests/user-words.test.js`, `printer-cases.test.js`, `printer-case-several.test.js`, `printer-connection-change.test.js`, `sending.test.js`, `send-choice.test.js`, `printer-status.test.js`, `page.test.js`, `reports.test.js`, `tests_browser/test_send_printer.py` | The new addresses; the words test's reading of the pointer; the eight ids; the help lines |
| `wizard/tests_browser/docs_pictures.py`, `docs_scene.py`, `test_screen_help.py`, `wizard/Makefile` | New; the target `docs-pictures` |
| `together/tests/test_browser_docs.py` | New |
| `front/README.md`, `front/README-details.md`, `wizard/README.md`, `wizard/README-details.md`, `docs/architecture.md`, `CLAUDE.md` | "Guide pages" becomes "The documentation site"; the help icon and overlay; the two links to moved guides; CLAUDE.md's bullets "A guide for a person" and "A guide page", the front row's guide page, and a table row for `docs/user` |

Every new file under `wizard/src/` has a base name no other file there has.

## Tests

| Test | What it holds |
|---|---|
| front `tests/test_docs.py` | Pages and serving: every page served without a sign-in, byte for byte, with the policy, `nosniff`, `no-referrer`, `no-cache` and its ETag; `304` on a matching ETag; `/docs/` to `/docs`, and `/docs/index` `404`; assets with their kind and year-long caching only under this release's hash, and `404` for another hash, a bare name, `..`, upper case and `%2e`; a missing page's `404` HTML and its line, the name cut and cleaned. Lines: `docs_page` with `from`; the hour's limit and `docs_lines_dropped` on a fake clock. Redirects: each `redirects.json` row's `301`, a `Location` with no fragment but its row's, and its anchors; another `/guides/` name `404`. Sources: each page's recorded inputs equal to its sources now; every picture used exists and every picture is used, each at most 300 KB and all at most 8 MB; the model families' list equal to `model_families.MODEL_FAMILIES`; no page holds a script. Reading: the folder read once for two applications |
| front `tests/test_docs_check.py` | `check_docs.py` and its `--self-test` pass, and their time is printed |
| front `tests/test_reports.py` | The two help lines accepted with exactly their fields, as notes, counted on their own limit and not on the reports' |
| `docs/user` `tests/` (`make -C docs/user test`) | The renderer: each construct of the dialect, each refusal, the anchors plugin's ids, the recorded inputs, `published.json` only growing, a help text's runs carrying no markup. The export: every page, links rewritten and resolving, the reading order, refused when the folder is not empty |
| wizard `tests/screen-help-texts.test.js` | Each help text's recorded `source` equals the SHA-256 of its Markdown now |
| wizard `tests/screen-help-choice.test.js` | Every screen the sections register (`PRINTERS_SCREENS`, `ADD_DOWNLOAD_SCREEN`, `FILAMENT_SCREENS`, `ADD_FILAMENT_SCREENS`, `HISTORY_SCREENS`), advanced settings and every step have a help text; no help text is unreachable; the key worked out for each state |
| wizard `tests/screen-help-overlay.test.js` | On the fake document: a hostile help text drawn as text; a link that is not `/docs/` drawn as none; `from=help` added; each line once per help id per page load; `screenHelpOpen` set and cleared |
| wizard `tests/reports.test.js` (additions) | After four help lines in a minute, `failure('page_failed')` is still taken; a `400` on `screen_help_opened` leaves `printer_chosen` sendable; a help line over its budget is dropped, not waited for |
| wizard `tests/reloading-config.test.js` (addition) | No reload while `screenHelpOpen` |
| wizard `tests_browser/test_screen_help.py` | In Chromium, one page load per width (320, 480, 640), moving between the header, advanced settings and the configuration area: the icon's place, `#wiz-header`'s height equal to that without the icon, no sideways scroll, the dialog's width; opening by press and Enter; closing by Escape, × and the backdrop; focus on × then back to the icon; Tab kept inside; one step's and one configuration screen's help text as wiring cases; the link's `target`, `rel` and address. Three page loads |
| `together/tests/test_browser_docs.py` | The one joined test, on the shared servers (it changes nothing). In Chromium, the built wizard's help link opened in a new tab from the real front server shows the page, with its stylesheet and a picture loaded under the page's policy, and the log folder holds `docs_page` with `from` `help`. Only a real browser and the real front server show the policy at work |
