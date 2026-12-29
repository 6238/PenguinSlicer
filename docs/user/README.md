# The user documentation's sources

This folder is a small project of its own: the documentation sources of the documentation site
(`/docs`) and of the help texts, the renderer that turns them into what the front server serves
and the wizard shows, and the export for the content reviews. The design is
[User documentation: design](../specs/2026-12-21-documentation-design.md), with
[its details](../specs/2026-12-21-documentation-design-details.md). Every page and help text is
written to [the writers' brief](../specs/2026-12-21-documentation-design-details.md#the-writers-brief).

## Commands

| Command | What it does |
|---|---|
| `make -C docs/user install` | Makes `.venv` (seeing the system Python's packages) with the test tools of `uv.lock`, then checks the pinned Markdown library |
| `make -C docs/user test` | The renderer's tests (`tests/test_render.py`) and the export's (`tests/test_export.py`), in random order |
| `make -C docs/user render` | Renders every source; writes only the outputs whose bytes changed, and removes the page of a removed source |
| `make -C docs/user render-check` | Renders into memory and exits 1 naming each output that differs (`<file> differs from its sources`, `<file> has no source`); run it before committing |
| `make -C docs/user stub-pictures` | A grey picture for each name of `pictures.json` that has no file yet |
| `make -C docs/user export OUT=<folder>` | Every rendered page but the missing-page page as plain files in `OUT`, an empty folder or a new one, with links between the files, `assets/`, `READING-ORDER.txt` and `help-texts.txt`, for a reader outside the checkout (`export.py`) |
| `python3 contracts/scripts/check_docs.py [--only <id> …]` | The documentation check ([below](#the-documentation-check)) |
| `DISPLAY=:99 make -C wizard docs-pictures [CHECK=1] [ONLY="<name> …"]` | The pictures command ([below](#the-pictures)) |

A run of the renderer with any fault writes nothing. It prints each fault as
`<file>:<line>: <what>`, then `render: <n> faults; nothing written`, and exits 1.

The renderer only ever adds to `published.json` (an address linked for the first time);
`order.json` and `redirects.json` it never writes. A change whose render adds to
`published.json` publishes an address for good: commit it only when the link is meant.

## Changing a documentation page or a help text

1. Edit its source, `pages/<page>.md` or `help/<id>.md`, to
   [the writers' brief](../specs/2026-12-21-documentation-design-details.md#the-writers-brief).
2. `make -C docs/user render`, then `python3 contracts/scripts/check_docs.py --only <id>`, and fix
   what either prints. The check reads anchors and links from the rendered pages, so render first.
3. Commit the source and every output the render changed together. The front server's suite runs
   the render check (`render.py --check` in this folder's environment, so `make -C docs/user
   install` must have run once) and fails while any page or the help texts' module differs from
   what its sources render, a hand edit of a rendered output included, and runs the whole
   documentation check; the wizard's suite fails while the help texts' module's recorded source
   hash differs from its sources, and while a screen shows another screen's help text.
4. The pages ship with the front server and the help texts with the wizard's build: a deploy of
   the front server (`make -C deploy deploy COMMIT=<commit of main>`) puts them live, and its
   deploy check reads `/docs` and one of its assets.

A page id, or an anchor that the wizard or a help text has linked to, is never renamed or removed
without a row in `redirects.json` (`docs`); the documentation check holds every address of
`published.json` to a page and an anchor.

When a change touches a screen of the wizard that a picture shows, or the header (every picture
holds it), it retakes those pictures in the same change
([The pictures](#the-pictures)).

## Changing the landing page or the site's bar

The landing page, `https://penguinslicer.popcornpenguins.com/`, is one HTML file and one style sheet:
`landing/landing.html` and `landing/landing.css`. Change the words there, run `make -C docs/user
render`, and commit the sources with what the render wrote; a deploy of the front server ships it.
A picture is one of the documentation's, written `src="picture:<name>"`, so it is retaken with them.
The documentation check does not read this page: it speaks to a visitor, not to a user.

The bar across the landing page, the documentation and the app in a browser tab is made once: its
links are the `nav.site-bar` of `wizard/src/index.html` and its style is
`wizard/src/css/site-bar.css`. After a change to either, render.

## The environment

The renderer uses markdown-it-py with mdit-py-plugins' anchors plugin, which is the only
definition of how a heading becomes an anchor. Both are pinned by `render.py` itself
(`PINNED`: markdown-it-py 3.0.0, mdit-py-plugins 0.4.0): it refuses to parse with any other
version, so every machine renders the same bytes. `make install` makes `.venv` with the system
Python (`SYSTEM_PYTHON`, `/usr/bin/python3`) and its packages visible, since the agent
container's Python carries both versions and neither is in the shared uv cache; `uv.lock`
holds only the test tools. On a machine without them, install those two versions into `.venv`.

`render.py` imports the Markdown library only where it parses, so `recorded_inputs()` and its
path helpers need nothing but the standard library.

## What the renderer writes

| Output | From |
|---|---|
| `front/src/penguin_front/docs_pages/<page>.html` | `pages/<page>.md` |
| `front/src/penguin_front/docs_pages/assets/docs.css` | the type scale (the `:root` rule of `wizard/src/css/type.css`, whole), the colours of the `#wizard` rule of `wizard/src/css/panel.css`, and the site's own rules in `render.py` |
| `front/src/penguin_front/landing.html`, `front/src/penguin_front/docs_pages/assets/landing.css` | `landing/`, the site's bar, the type scale and the colours |
| `wizard/src/help/screen-help-texts.js` | `help/*.md` |
| new addresses in `published.json` | the help texts' links, and every `'/docs…'` string literal of `wizard/src/docs-links.js` |

**A page** is a whole HTML document: a meta `penguin-docs-inputs` (below), the title (a how-to
page's with its number; `<title>` adds " · PenguinSlicer documentation", but for the contents
page), one stylesheet `<link>`, no script, no inline style. Its body, in order:

- **The site's bar** `<nav class="site-bar">`: the landing page, Docs, GitHub and Open app; under it,
  in a narrow window only, "All pages", a link to the navigation.
- **The navigation** `<nav class="site-nav" id="all-pages">`, the same on every page: the how-to
  pages numbered in their order under "How-to", then the reference pages under "Reference" by
  the groups of `order.json`. The page being read carries `aria-current="page"`. A page's label
  there is its title, or the shorter label `order.json`'s `nav_titles` gives it.
- **The page** `<main class="docs">`: a line saying where the page is (`docs-crumb`: "How-to ·
  page 3 of 7" or "Reference · The five steps"), the rendered source, and for a how-to page a
  last line with Previous and Next (`docs-step`).
- **The section list** `<nav class="page-toc">`, "On this page": the page's second-level
  headings, on a page with two or more.

In a window of 1360 px or more the three sit side by side, the navigation and the section list
staying in sight while the page scrolls. Below that the section list goes, and below 900 px the
navigation moves under the page. The page is up to 60 rem wide, its paragraphs and lists 50 rem.
A source never writes the number or any of these lines. Each link the renderer adds sits on a
line marked `class="docs-nav"` (`class="docs-next"` for Next), which is how the documentation
check tells them from a page's own links.

**A table** is wrapped in `<div class="table-wrap">`, which scrolls inside itself when the table
needs more than the page, and is laid out from what its cells hold (`render._lay_tables`): a
column whose longest cell is 26 characters or fewer keeps each cell on one line and takes only
the room it needs; the other columns share the rest by the square root of their average length,
in steps of 5 percent (`<col class="w35">`); of those, a column of sentences (cells averaging 60
characters or more) is never under 14 rem and a column of names and phrases never under 7 rem.
A source gives no width. The wizard's browser suite holds the layout in Chromium
(`wizard/tests_browser/test_docs_site.py`): no sideways scroll at 400, 800, 1280 and 1440 px,
no short value on two lines, and from 1280 px no table scrolling inside itself.

**A message quoted from the screen** is written in straight double quotes, which the
documentation check holds to the product's text. A sentence the check has no source for (one the
slicer or the printer connector writes, or one built from pieces) is written as a code span
holding the quoted sentence, `` `"Bracket: this part is flat."` ``: the check reads no code
span, and the renderer sets such a span as a quote in the text's own type, so every message
looks the same. Any other code span is code: a command, a file name, a line of a terminal window.

**Type and spacing.** `docs.css` writes no font size, line height, weight, letter spacing or
font family of its own: each is a name of the type scale in `wizard/src/css/type.css`, which the
panel's style sheets use too, so the site and the panel share one scale. A test of the renderer
holds that.

**Assets** are addressed `/docs/assets/<name>.<first 12 hexadecimal characters of the file's
SHA-256>.<ext>`, flat: the stylesheet is `docs.css` in `assets/`, a picture `<name>.png` in
`assets/pictures/`, and both are addressed under `/docs/assets/`. The files keep their plain
names. A picture's name is never `docs`.

**The recorded inputs.** Each page's meta `penguin-docs-inputs` holds the SHA-256 over the lines
`<label>\t<SHA-256 of the part>\n`, in this order: `page` (its Markdown), `order.json`,
`docs.css`, `picture:<name>` for each picture it shows (sorted by name), `settings-table`
(`slice/src/penguin_slice/settings/table.json`, for the page with the generated part), and
`titles` (every page's id and `# ` line, since the navigation on every page shows them). The one
definition is `render.recorded_inputs(root, page)`, standard library only; the front server's
suite loads `render.py` by its path and compares.

**The help texts' module** exports `SCREEN_HELP_TEXTS`, frozen, keyed by help id in sorted
order. Each is `{title, screens, blocks, link, source}`: `screens` the front matter's keys;
`blocks` each `{p: [runs]}` or `{ul: [[runs], …]}`, a run being `{text}` or `{bold}`, always
text, never markup (an entity such as `&lt;` is already the character); `link` `{text, href}`,
`href` being `/docs/<page>` or `/docs/<page>#<anchor>`; `source` the SHA-256 of the help text's
Markdown file. The object between `Object.freeze(` and the last `);` is JSON.

## A page source

CommonMark with tables, and only these additions. Anything else is refused.

- **The title** is the first line, the only `# ` heading. A how-to page's number is not written.
- **Headings** go no deeper than `###`. Each `#`, `##` and `###` heading gets an `id` from the
  anchors plugin: lower case, spaces as hyphens, every character but letters, digits, `_` and
  `-` dropped, and `-1`, `-2` added to a repeat ("A printer's screen" is `a-printers-screen`).
- **A picture** is `![<what it shows, for a screen reader>](picture:<name>)`, the name from
  `pictures.json` and its file taken. It becomes `<img>` with its width from `pictures.json` and
  its height from the file, so nothing moves as it loads.
- **A link to another page** is `[label](<page>.md)` or `[label](<page>.md#<anchor>)`, rendered
  as `/docs/<page>#<anchor>` (`index.md` is `/docs`). The page must exist, and the anchor must be
  an `id` on it. Any other link is `https://`. `http://`, a link to a file, a bare `#anchor`,
  `not-found.md` and any other scheme are refused.
- **The generated part** is the line `<!-- generated: settings-table -->`, once a page. It becomes
  a `###` heading `<section>: <group>` and a table for each section and group of the table of
  settings (settings, then filament settings), with the columns Setting, Unit, Values, Nozzle
  and "Orca Slicer's explanation", whose every cell begins "Orca Slicer:".
- **A coverage mark** is a line `<!-- covers: <kind> <name> <name> … -->`. Its kind is one of
  `codes`, `service-codes` (no names: every code of the service's kind), `cases`, `states`,
  `standings` and `screens`. The renderer keeps it in the page as a comment.
- **A figure** is written in the limits page's table as the figure followed by
  `<!-- figure: <key> -->` in the same cell. The renderer keeps it as a comment.
- **Others' words** are quoted after "Orca Slicer:" or "The printer says:" on the same line.
- Nothing else: no HTML but those comments, no `mermaid` block, no heading deeper than `###`.

**The marks' names.** `codes`: error report codes (`slice.too_many_parts`). `cases`: the names
of `outage.case`. `states`: the printer's states of `PRINTER_STATES` in
`wizard/src/printer-model.js`. `standings`: the standings of `model_families.STANDINGS`.
`screens`: the screen keys of the help texts (below).

**The figure keys** of the limits page, one per row; the documentation check's `FIGURES` gives
each its file and expression. The keys are `max_instances`, `max_parts`, `part_bytes`,
`sliced_file_bytes`, `sliced_file_kept_h`, `filaments_max`, `profiles_max`, `name_chars`,
`nozzles_max`, `printers_per_connector`, `connectors_max`, `history_kept`, `news_window_h` and
`part_wait_h`, for the rows the details propose in that order; then `upload_s`, `slice_s`,
`slices_running`, `slices_waiting`, `quiet_print_h` and `sign_in_days`, the five limits the second
cold read found missing (the slicer's places counted as two).

## A help text source

```
---
screens: config:printers/printer
---
# A printer

One to four blocks: paragraphs and at most one bullet list, with **bold** for a control's name.

[Read more: Printers, printer connectors and nozzles in the configuration area](printers-section.md#a-printers-screen)
```

- **Front matter** holds only `screens`: one or more screen keys, separated by spaces.
  `step:<step>` (`parts`, `settings`, `layout`, `preview`, `send`), `advanced`, or
  `config:<section>/<screen>`, where every filament's section is `filament`.
- **The title**, `# `, is the screen's own name, at most 40 characters.
- **The body** is at most 140 words in at most four blocks: paragraphs and at most one bullet
  list, of text and `**bold**` only. No other link, no picture, heading, table, HTML, emphasis
  or code.
- **The last line** is the one link: `[Read more: <page title>](<page>.md#<anchor>)`, the page's
  title as its source writes it (a how-to page's without its number).

## The shared data files

**`order.json`.** `contents` (`index`) and `not_found` (`not-found`), apart; `how_to`, the seven
how-to pages in reading order; `reference`, the reference pages as the contents' groups, each
`{group, pages}`; `unlinked`, the pages that no page links to and no navigation shows, for
whoever is given the address (the documentation check fails a link to one); `glossary` (`glossary`); `glossary_terms`, every term the glossary has a
section for (its heading is the term); `enforced_terms`, the terms the documentation check's
first-use rule reads.

**`redirects.json`.** `guides`: each `{from, to, anchors}`, `from` the `/guides/<guide>` address,
`to` its `Location`, `anchors` the ids the new page must keep. `docs`: the redirects inside
`/docs` from then on, each `{from, to}` as `<page>` or `<page>#<anchor>`; a page row is a
redirect the front server answers, an anchor row resolves a published address only. The
renderer refuses a page lacking an anchor of a `guides` row.

**`published.json`.** `{about, addresses}`: every address ever linked from
`wizard/src/docs-links.js` or a help text, as `<page>` or `<page>#<anchor>`, sorted. It was
seeded with every address of the details' tables, so no later unit's render changes it. The
renderer reads `docs-links.js` for each string literal that is `/docs`, `/docs/<page>` or
`/docs/<page>#<anchor>`; `docs-links.js` writes its addresses in that form.

**`pictures.json`.** `{about, pictures}`, each picture `{name, shows, width, pages, reach}`:
`width` in CSS pixels (taken at twice the density), `pages` the pages that show it, `reach` the
name of the pictures command's function in `REACHES` that brings the page to that screen. The
renderer reads `name` and `width` only.

## The page ids, the help ids and the anchors

The 27 page ids are the sources' names: `index`, `not-found`, the seven how-to pages of
`order.json`, the seventeen reference pages and the one unlinked page, `printer-connector-program`. The 18 help ids are the names of `help/*.md`.

Each page carries a heading for each section its description in the details names, and those
headings' anchors are the ones other pages, the help texts and the wizard link to: a change keeps
them (it may add more). `printer-models` carries the list under "Which models PenguinSlicer sends
to" in the form the front server's models test reads, which holds it equal to printer delivery's
table of model families.

## The pictures

`DISPLAY=:99 make -C wizard docs-pictures` builds the wizard and takes each picture of
`pictures.json` in Chromium, at its width and twice the pixel density, against the fake front
server with one scene of made-up data in front of it (`wizard/tests_browser/docs_scene.py`: the
Onshape group Quillmont Makers, the users Sam Rivera and Alex Chen, the printer connector Shop
with Shop H2S and Lab P1S, addresses of the documentation ranges, a fixed clock and time zone).
The scene answers every request the pictured screens make, from the slice service's own catalog
code for the table of settings and the catalog; a request it does not answer refuses the picture.
It writes only the pictures that show something else, into
`front/src/penguin_front/docs_pages/assets/pictures/`, with `manifest.json` beside them.

- **Each picture's text is checked as it is taken**: the visible text and every `title`,
  `data-tip` (the panel turns each `title` into its own tooltip's `data-tip`), `aria-label`,
  `placeholder` and field value. A word the documentation never uses, an IPv4 address outside
  the documentation ranges, or a name or serial number the scene does not hold refuses the
  picture, naming the text. Orca's explanations of settings are set aside first.
- **Budgets:** 300,000 bytes a picture and 8,000,000 in all; the command refuses a picture over
  either, and the front server's suite holds both from the files.
- **What counts as a change.** Two takes of an unchanged screen are not always the same bytes: on a
  loaded machine Chromium draws a blurred shadow a level apart from one take to the next, and an
  anti-aliased corner a little more. A picture changed only when its size differs or more than
  `PIXELS_PAST_TOLERANCE` (16) pixels have a colour channel more than `PIXEL_TOLERANCE` (8 of 255)
  apart; one figure of text drawn or gone moves about 300 pixels by tens to hundreds.
- **`CHECK=1`** takes every picture into a scratch folder, which it names, and lists the ones that
  show something else than the committed ones, writing nothing in the checkout. Another machine or
  browser draws every picture slightly differently, so it runs in the agent container with the
  pinned Chromium. `ONLY="<name> …"` takes only those pictures.
- A full run of the 43 pictures takes about a minute with the build on an aarch64 Linux machine.
- After a change to the header, every picture changes; after a change to one screen, the pictures
  of that screen. Retake them, then render the pages again, since a picture is a recorded input
  of each page that shows it.

## The documentation check

```
python3 contracts/scripts/check_docs.py [--only <page or help id> …] [--self-test]
```

Standard library only. It prints each fault as `<file>:<line>: <rule>: <what>` and exits 1, or
prints `ok`. `--only` keeps the faults of the named sources (page ids, help ids and `scene`) but
still reads the whole tree. `--self-test` lays each planted fault over
`contracts/scripts/fixtures/docs/` in memory and fails unless each is found. The front server's
suite runs both (`front/tests/test_docs_check.py`); a full run takes under a second.

Its ten rules: words, quotes, bold names, links and anchors, coverage, figures, the glossary's
first use, the reading order, the help texts, and the pictures' scene; and a fault `sources` for a
product file it reads that is gone. It imports its word lists and its readers of string literals
from `check_user_words.py` and copies none.

- **Where a quoted sentence or a bold name is looked for** is found by rule wherever a rule
  exists, so a new file needs no entry: every `*-sentences.js`, `errors.js` and `*-errors.js`
  under `wizard/src`, and every `.js` under `onshape/src`. Only files without a naming rule are
  listed one by one (`SENTENCE_FILES`: `sentences.js`, `service-words.js`, `panel/steps.js`,
  `index.html`'s visible text and labels, the front server's `plain_pages.py` and `errors.py`, the
  slice service's and the relay's `errors.py`, five modules of the printer connector, the error
  report's contract and this one's), and the `message`, `remedy` and `hint` of every example
  under `contracts/examples/`. A quote may be the whole of a sentence the product shows, or one or more
  consecutive sentences of it; a name or figure inside it matches anything.
- **"Beside it"** is a fault only in a sentence that names a computer or the printer connector;
  every other placing word of the error report's list is a fault wherever it stands.
- **Coverage:** the errors page names every code a user can act on (the contract's table of
  kinds and every key of the relay's `CODES`, less the rows whose note begins "Never shown" or
  "Nothing:"), every case and every standing; the printer-status page every state; and every
  screen a help text covers has a reference page's `screens` mark.
- **IP addresses** in a source must be in the documentation ranges; a dotted number with a
  leading zero in a group (a firmware version) is no address.
