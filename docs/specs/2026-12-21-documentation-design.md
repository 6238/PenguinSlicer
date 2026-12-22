# User documentation: design

PenguinSlicer gets documentation for the people who use it, in two places. A help icon on
every screen of the wizard opens about one screenful of help for that screen. A set of public
web pages at https://penguinslicer.popcornpenguins.com/docs can be read by anyone without
signing in. The owner set the scope and four decisions on Mon 2026-12-21; this design settles
the rest. Everything a builder needs beyond this page is in
[the details](2026-12-21-documentation-design-details.md): each page's contents, every help
text, every picture, every rule of the checks, and the writers' brief.

**Who it is for.** A person who has 3D printed before and knows Onshape, and is learning how
PenguinSlicer works and how it handles problems. That includes the members of a school
robotics group and the adults who help them, and anyone else who prints from Onshape. The
documentation never names FRC and never says "student", "mentor" or "team".

**Terms.** These are used with exactly these meanings here, in the details, in the code and in
the documentation itself.

- The **documentation site** is everything served under `/docs`.
- A **documentation page** is one page of it. There are two kinds:
  - A **how-to page** is built around something the reader wants to get done (print parts,
    set up a printer, recover from a problem). The how-to pages are read in a fixed
    **reading order**.
  - A **reference page** covers one screen, feature or topic completely: every control,
    setting, state, error and figure.
- The **contents page** at `/docs` lists both kinds. The **glossary** is the reference page
  that defines the documentation's terms.
- A **documentation source** is the Markdown file that a documentation page or a help text is
  made from.
- The **help icon** is a question-mark button at the right end of the "PenguinSlicer" line. It
  opens the **help overlay**, a dialog over the panel that shows the **help text** for the
  screen the user is on. Each help text has a **help id**.
- The **view tips** are a different, older feature: the "?" buttons inside the Layout and
  Preview steps' 3D views, whose small boxes say how to move the view. They stay as they are.
- A **picture** is an image of a real screen of the built wizard. The **pictures command**
  takes the pictures against the wizard's fakes, with made-up names.
- The **renderer** turns the documentation sources into the documentation pages and the help
  texts' module. The **documentation check** is one script that holds the documentation
  sources to the product: its sentences, its screens, its codes, its figures and the wording
  rules.
- An **Onshape group** is the Onshape company or classroom whose users share one configuration
  and its printers.
- A **printer connector** is the small program an Onshape group runs on a computer on the same
  network as its printers.
- The **configuration area** is the view behind the gear where an Onshape group's printers,
  filaments, profiles and History are edited.

The project already uses "guide" for other things: a component's `README.md` and the project
documents in `docs/guides/`. Neither the documentation nor its code calls a documentation page
a guide.

## What the reader gets

```mermaid
flowchart TB
    S["A screen of the wizard"] -->|"help icon"| O["Help overlay:<br/>help text for that screen"]
    O -->|"link, new tab"| R["Documentation page"]
    C["Contents page /docs"] --> G["How-to pages, in reading order"]
    C --> F["Reference pages"]
    G -->|"links for depth"| F
    F --> X["Glossary"]
```

A user stuck on a screen presses the help icon and reads three things: what the screen is for,
what to do on it, and the one thing that most often goes wrong there. The last line links to
the documentation page that covers the screen. It opens in a new browser tab, so the user's
work stays where it was.

Someone new reads the how-to pages in order, from "Getting started" to "When something goes
wrong", and follows their links into the reference pages when they want every detail. Someone
who meets a message looks it up on "Errors and warnings", which is organised by where the
message appears.

## The documentation pages

Seven how-to pages, in reading order, and seventeen reference pages. The details give each
page's sections and pictures
([The pages one by one](2026-12-21-documentation-design-details.md#the-pages-one-by-one)).

| Address | Title | Kind |
|---|---|---|
| `/docs` | PenguinSlicer documentation | Contents page |
| `/docs/getting-started` | 1. Getting started | How-to page |
| `/docs/set-up-a-printer` | 2. Set up a printer | How-to page |
| `/docs/print-parts` | 3. Print parts from Onshape | How-to page |
| `/docs/watch-a-print` | 4. Watch a print and stop it | How-to page |
| `/docs/run-the-printer-connector` | 5. Keep the printer connector running | How-to page |
| `/docs/filaments-and-profiles` | 6. Add a filament and make your own profile | How-to page |
| `/docs/when-something-goes-wrong` | 7. When something goes wrong | How-to page |
| `/docs/signing-in` | Signing in, signing out and your Onshape group | Reference page |
| `/docs/parts-step` | The Parts step | Reference page |
| `/docs/settings-step` | The Settings step | Reference page |
| `/docs/advanced-settings` | Advanced settings, and every setting you can change | Reference page |
| `/docs/layout-step` | The Layout step | Reference page |
| `/docs/preview-step` | The Preview step | Reference page |
| `/docs/send-step` | The Send step and the print card | Reference page |
| `/docs/printer-status` | The printer-status icon and the printer details | Reference page |
| `/docs/configuration-area` | The configuration area and the History | Reference page |
| `/docs/printers-section` | Printers, printer connectors and nozzles in the configuration area | Reference page |
| `/docs/filaments-section` | Filaments and profiles in the configuration area | Reference page |
| `/docs/printer-connector` | The printer connector | Reference page |
| `/docs/printer-models` | Printer models and nozzles | Reference page |
| `/docs/built-in-profiles` | The built-in profiles, and why each setting is what it is | Reference page |
| `/docs/errors` | Errors and warnings | Reference page |
| `/docs/limits` | Limits and figures | Reference page |
| `/docs/glossary` | Words PenguinSlicer uses | Reference page |

**Why this order.** The how-to pages follow the order an Onshape group meets things: someone
sets up a printer once, then everyone prints. "Getting started" tells a reader whose Onshape
group already has a printer that they can go straight to page 3. Skipping ahead is allowed;
depending on a later page is not.

**Navigation.**
- Every documentation page carries the same navigation: a band across the top with the site's
  name, and a column on the left listing every page, the how-to pages numbered in their order
  and the reference pages by group, with the page being read marked.
- A page with two or more sections lists them on the right under "On this page".
- Above its title a page says where it is: "How-to · page 3 of 7" or "Reference · The five
  steps".
- A how-to page ends with Previous and Next.
- In a narrow window the section list goes, then the navigation moves under the page, reached by
  "All pages" in the band.
- The contents page lists the how-to pages, numbered, under "How-to pages: read these in
  order". The reference pages follow under "Reference", grouped, each with a one-line
  description.
- There is no menu column, so a page reads the same in a narrow window.

**What a how-to page does and does not do.** A how-to page tells one story with one worked
example: Sam Rivera of the Onshape group Quillmont Makers prints two brackets on the printer
Shop H2S. It links into the reference for everything else. It never repeats a reference page's
lists; where a reader might want every option, it says what most people choose and links.

A reference page assumes nothing about what the reader has read. Each term is defined at its
first use on the page or linked to the glossary.

**"When something goes wrong"** explains how PenguinSlicer handles problems before it lists
any:
- the two kinds of failure: something the user can fix, said in its own words, and a fault of
  PenguinSlicer's, always "Something went wrong inside PenguinSlicer.";
- what the wizard retries by itself;
- what each message colour means;
- a troubleshooting path for the printer connector that starts from the word the
  printer-status icon shows and ends at the step that fixes it.

**"Errors and warnings"** holds every message, grouped by where it appears:
- the Parts step and the Layout step;
- a slice that fails;
- the Send step and a print;
- the printer-status icon's Not connected cases;
- the configuration area;
- signing in;
- the printer connector's own screen;
- the warnings in amber;
- the service's own two sentences.

**The old guide pages move.** Each address under `/guides/` answers a permanent redirect to its
new page. Every anchor that the wizard or an old link uses exists on the new page:

| Old address | New page |
|---|---|
| `/guides/printer-connector` | `/docs/run-the-printer-connector` |
| `/guides/bambu-lab-printer-ready` | `/docs/printer-models` |
| `/guides/first-prints-on-a-new-model` | `/docs/printer-models#first-prints-on-a-new-model` |
| `/guides/petg-profiles` | `/docs/built-in-profiles` |

The document on pairing a printer becomes part of "Set up a printer". Nothing served it, and
the wizard linked to it on GitHub. The wizard's links to guide pages and to GitHub all point to
documentation pages, from one module of the wizard's.

**Renamed pages.** A page id, or an anchor that the wizard or a help text has linked to, is
never just renamed. A renamed one gets a redirect row, and the documentation check keeps the
list of every address ever published, so a wizard still open in someone's tab never meets a
dead link.

## How the pages are made and served

The documentation sources live in `docs/user/`, one Markdown file per documentation page and
one per help text. `docs/user/` is a small project of its own, as `deploy/` is: its renderer
pins its Markdown library, so every machine renders the same bytes. The renderer writes two
things, both committed:
- the pages, into the front server's source tree;
- the help texts, into one module the wizard's build takes.

Nothing is rendered at deploy time.

- **Served without signing in** at `/docs` and `/docs/<page>`. No page runs any script. The
  stylesheet and the pictures are files under `/docs/assets/`, named with their content's hash,
  so a page is small and each picture is fetched once.
- **Caching.**
  - A page is revalidated on every visit: `no-cache` with an ETag, so an unchanged page costs
    a short answer. A deploy therefore shows new documentation at once.
  - An asset is cached for a year.
  - An asset address whose hash is not this release's answers `404`. During a deploy's
    overlap, no cache can then keep one release's bytes under another release's address.
- **A missing page** answers `404` with a short documentation page that links to the contents.
  The log gets a line naming what was asked, so broken links can be found.
- **Kept true to its source.** Each rendered page records the hash of everything it was made
  from: its Markdown, the pictures it shows, and, for a generated part, the table it came from.
  The front server's suite fails while any of those changed and the page was not rendered
  again.
- **Cheap for the suite.** The front server reads the documentation folder once per process,
  not once per application its tests build.
- **The look** follows the wizard: its light colours and type, read from the wizard's style
  sheet when the stylesheet is rendered, with the navigation on the left, the page beside it up
  to 60 rem wide, and tables laid out from what their cells hold. Pictures are shown at the panel's width with a hairline border. The look
  is one of [the owner's choices](#the-owners-choices).

## The help icon and the help overlay

**Where it is.** At the right end of the "PenguinSlicer" line, left of the printer-status icon.
That line does not change with width, so the icon is in the same place at 320, 480 and 640 px.

The configuration area and advanced settings each cover the panel and have their own
"PenguinSlicer" line, so each has its own help icon in the same place. Exactly one is visible
at a time.

It looks like the statbotics mirror's icon: a question mark in a circle, in the panel's accent
blue. The glyph is drawn about 20 px with a larger invisible target, so the header keeps the
mockup's height. Its tooltip is "Help".

It differs from the view tips, which sit inside the Layout and Preview views and say only how
to move the view. The help texts of those two steps point to them.

**What it opens.** The help text for the screen the user is on:
- each of the five steps;
- advanced settings on the Settings step;
- each screen of the configuration area: Printers, a printer, a printer connector, Add a
  printer connector, Add a printer, Add a printer type for download, a filament's section, Add
  a filament, a profile, Add a profile, a profile's advanced settings, and the History.

A question or a conflict shown on a screen takes its screen's help text. The printer details,
the Onshape group menu and the pages before signing in have no help text of their own. With one
of them open, the icon shows the step's help text, and "Signing in, signing out and your
Onshape group" and "The printer-status icon" cover them.

Each help text names the screens it covers, and the wizard picks the one that names the
current screen. It knows that from its own state: whether the configuration area is open, and
on which section and screen; else whether advanced settings is open; else the step. Eighteen
help texts cover every screen. A fast test fails when a screen the wizard registers has none.

**How it behaves.**
- The help overlay is a modal dialog laid out by the panel's width. Below 480 px it covers the
  whole panel. From 480 px it is a sheet at the panel's right edge, two thirds of the panel wide (420 px at
  least, 800 px at most), with the panel dimmed beside it.
- It shows "Help" over the screen's name, then the help text, then one link at the bottom:
  "Read more: <the documentation page's title>".
- Opening puts the focus on its close button (×), and Tab stays inside the dialog.
- Escape, ×, or a click on the dimmed panel closes it. The focus then goes back to the help
  icon.
- It shows nothing that changes with the user's work. It needs no request and works with no
  connection.

**A help text** is about one screenful: a title, at most 140 words in short paragraphs or one
bullet list, and the link. It says what the screen is for, the few things a user does there,
and the one thing that most often goes wrong there. The help texts ship in the wizard's build,
so they arrive with the page.

**The link** opens the documentation page in a new browser tab. The wizard's links to guide
pages already work this way from inside Onshape's panel. A documentation page needs no script,
so it reads the same even in a tab that the panel's frame limits.

**The log.**
- Each help text opened writes the page line `screen_help_opened` (the help id, and whether
  the page is in Onshape's panel).
- Each press of its link writes `screen_help_link_followed`.
- Each documentation page served writes `docs_page`, naming the page and whether it came from a
  help link.

Together these show which screens people need help with and whether the link reaches the page.

The help lines never cost another report its place:
- they have their own small budget, separate from the failure reports, on the page and on the
  front server;
- each is sent at most once per help id per page load;
- they form their own family. A front server of the release before refuses them during a
  deploy's overlap. That refusal stops only the help lines and never silences the printer
  lines or a failure report.

A page of the release before never sends them, so a newer front server never waits for them.

## Pictures

The documentation pages show about forty pictures of real screens. `make -C wizard
docs-pictures` builds the wizard, serves it from the fake front server with one scene of
made-up data, and takes each picture listed in one file, at 480 px unless the list says 320,
at twice the pixel density.

**What the scene holds.**
- The Onshape group Quillmont Makers, and the users Sam Rivera and Alex Chen.
- The printer connector Shop, with the printers Shop H2S and Lab P1S.
- The kept trial parts.
- Addresses in the ranges set aside for documentation.
- A fixed clock and time zone.

The scene answers every request the pictured screens make from its own data, including who the
user is and the printers. No contract example or fake default reaches a picture.

**Each picture is checked as it is taken.** The command reads every text on the panel (its
visible text and its tooltips, labels and field values). It refuses the picture, naming the
text, on any of:
- a word the documentation never uses;
- an IPv4 address outside the documentation ranges;
- a name or serial number not in the scene.

A picture is at most 300 KB and all of them together at most 8 MB. The command refuses a
picture over the budget, and the front server's suite holds both figures exactly from the
files.

**Noticing a stale picture.** This is a finding, not a failing test. `make -C wizard
docs-pictures CHECK=1` retakes every picture into a scratch folder and lists the ones that
differ from the committed ones. It runs in the agent container with the pinned Chromium, since
another browser or machine draws every picture slightly differently. The one review of the
whole change runs it as an item of its checklist when a change touches the wizard's screens,
and the change retakes the pictures it changed. A picture cannot be compared exactly and fast
in the suite: it needs a browser and the 3D views.

## Keeping the documentation true

A hand copy of the product's sentences that must be "kept in sync" would drift. Instead:

- **Quoted sentences are checked, not trusted.**
  - A sentence the product shows is written in double quotes; a button or screen name is
    written in bold.
  - The documentation check finds each one in the product's sentence sources: the wizard's
    sentence files, the components' error sentences, the plain pages and the printer
    connector's screen lines, and the contracts. Docstrings and log text are not sentence
    sources.
  - A name or figure inside a sentence matches anything. The check fails on a quote it cannot
    find.
  - Orca's and the printer's own words are quoted after "Orca Slicer:" or "The printer says:"
    and are not checked.
- **Generated where the product holds a table.**
  - The list of every setting a user can change is made from the table of settings when the
    page is rendered.
  - The list of models and their standing is held to printer delivery's table of model
    families, as the guide page's list is today.
- **Comprehensive, held by checks.**
  - "Errors and warnings" names every code of the error report's contract that a user can see,
    every case of a printer that cannot be connected to, and every standing of a model. Codes
    are left out only where the contract's own note says they are never shown, so the contract
    stays the only list.
  - "The printer-status icon" names every state of the printer.
  - Every screen a help text covers has a section of a reference page.
  - "Limits and figures" gives each figure with the constant it comes from, and the check
    reads the constant.
  - A new code, case, state or screen with no place fails the suite.
- **One rule for anchors.** The check reads anchors and links from the rendered pages, which
  the suite already holds to their sources, so the renderer's rule for anchors is the only
  one.
- **Read in order.** The check holds the reading order:
  - the contents page lists every page once;
  - each how-to page's "Next" is the next how-to page;
  - a how-to page links only to earlier how-to pages and to reference pages;
  - the first use on a page of each enforced glossary term (the product's own multi-word
    terms, such as "Onshape group" and "printer connector") links to the glossary.

## Wording

Every writer of a documentation source gets one brief
([The writers' brief](2026-12-21-documentation-design-details.md#the-writers-brief)). It holds
the owner's writing prompt, verbatim, and the project's message rules:
- a named actor;
- one action per step, saying where;
- a list of steps ends with what the reader sees when it worked;
- the printer connector's computer placed by its network, never by its distance from the
  printer;
- "plate" not the user's word for their work;
- "Onshape group", never "group" alone;
- no contractions.

The documentation check refuses "student", "mentor", "team", "FRC" and "6238" in every
documentation source, help text and picture. It also refuses contractions and the retired
phrases that the contracts' word check already refuses.

The brief states only what is true as built, and it carries the known limits and the unproven
items. Writers describe what the product is designed to do and never claim a printer was seen
doing it. Where an unproven item touches what a user does, the page says so plainly. The
brief's list:
- Safari is refused with its own page. Chrome is the supported browser and Edge is tested.
  Firefox is not tested.
- The P2S is sliced for but not yet sent to.
- The X1, P1 and A1 families are supported on what is believed of them until a first print.
- Every built-in profile fails at the Preview step on the H2S's 0.8 mm nozzle.
- A profile an Onshape group made has not yet been printed.
- Download and Put back from a file are believed, not seen, inside Onshape's panel.
- At the printer, several things have never been seen: a print that fails by itself, a stop
  while preparing or waiting for a person, an AMS beyond its first slot, the cases of a printer
  that cannot be connected to, and the forms of a last print's ending.

## Security and privacy

The documentation site is public. Nothing in a page, a help text or a picture identifies a
person, a real document, a machine or a network:
- every name in the pictures' scene is made up;
- every IP address is in a documentation range (192.0.2.0/24, 198.51.100.0/24,
  203.0.113.0/24);
- each picture's text is checked as it is taken.

A documentation page's answer is locked down:
- its content security policy allows only its own stylesheet and pictures, and no script, form
  or frame (`frame-ancestors 'none'`);
- it carries `nosniff` and `Referrer-Policy: no-referrer`;
- it reads no cookie and sets none.

The help overlay draws its text through the same text-only builders as the rest of the panel,
never as markup. Its only link goes to a `/docs` address, which is checked when the help texts
are rendered and again when drawn. Nothing changes in the wizard's content security policy. The
new log lines hold no user's work and no address. The only names they carry are the help id and
the page.

`/docs` is a second public surface beside the one `/guides` was, and it replaces it.

## Verification

Each guarantee is tested once, at the lowest level that shows it. None waits on real time or
reaches the network.

| Guarantee | Test |
|---|---|
| Every documentation page served without signing in, with its headers, caching and ETag. An asset of another hash answers `404`. A missing page answers `404` and writes its line. Each old `/guides/` address redirects with no fragment in `Location` but the one its row names. The folder is read once per process | front `tests/test_docs.py` |
| Each rendered page and the help texts' module equal their sources and inputs | front `tests/test_docs.py`; wizard `tests/screen-help-texts.test.js` |
| Picture sizes within budget; every picture used exists and every picture is used | front `tests/test_docs.py` |
| The words, quoted sentences, bold names, coverage marks, figures, enforced glossary terms, reading order, links and anchors (pages, help texts, the wizard's link module, every address ever published), and the help texts' length | `contracts/scripts/check_docs.py`, with `--self-test` on its own fixture tree, run by the front server's fast suite |
| The renderer's outputs, its refusals and the export | `docs/user` `tests/`, run by `make -C docs/user test` |
| Every screen the wizard registers has a help text, and the chosen help text follows the state | wizard `tests/screen-help-choice.test.js` |
| The help overlay draws text as text, links only to `/docs`, and keeps the help lines in their own budget and family: a failure report is still sent after the help lines, and a refused help line leaves the printer lines sendable | wizard `tests/screen-help-overlay.test.js`, `tests/reports.test.js` |
| The help lines are accepted with exactly their fields and counted apart from the reports | front `tests/test_reports.py` |
| Every text on each picture passes the words, address and scene rules | the pictures command itself refuses the picture (not a test; it runs whenever pictures are taken) |
| In Chromium: the help icon's place on all three surfaces at 320, 480 and 640 px, with the header's height unchanged and no sideways scroll; opening and every way of closing; focus in and back; Tab kept inside; the dialog's width at each width | wizard `tests_browser/test_screen_help.py`, one page load per width, moving between surfaces. Focus and the modal dialog's behaviour exist only in a browser |
| The wizard's help link opens the real front server's page in a new tab, with its stylesheet and pictures allowed by the page's policy, and the `docs_page` line is written | the one joined test, `together/tests/test_browser_docs.py`: only a real browser against the real front server shows the content security policy at work |

**Two reviews of the finished content** are required steps of the build. Each is done once, on
the finished whole, not page by page, beside the one review of the whole change the project
already requires. No other review of the content is added.

1. **Voice and audience.** A reviewer reads every documentation page and every help text. They
   check it against the owner's writing prompt: active voice, specific, simple sentences, not
   sounding like AI, no hype or filler. They check it against the audience: has 3D printed,
   knows Onshape, is learning PenguinSlicer and how it handles problems. They also check the
   words never used, and the brief's list of what is unproven.
2. **Cold reader.** The export of the rendered documentation is copied into a scratch folder
   outside the checkout. The export holds every page as a plain HTML file with its pictures and
   links between the files, and a file giving the reading order. A reviewer who knows nothing
   of PenguinSlicer gets only that folder's path and the audience sentence, with an instruction
   to read nothing else: no code, specs or repository. They read the how-to pages in order, then
   the reference pages, and confirm:
   - every term is explained before it is used;
   - the whole makes sense read in order, and each page follows from the one before;
   - the reader always knows why they are being told something and what comes next;
   - nothing depends on a later page;
   - the how-to pages together tell one story, from a first print to recovering from a problem.

   They return numbered findings, each with its page and paragraph. After the fixes, one second
   pass reads the changed pages only.

**What cannot be proven here.** No agent reaches real Onshape. The help overlay and the new tab
from inside Onshape's right panel are therefore believed until first used there. The log will
show it: a `screen_help_opened` line with `in_onshape` true, then `screen_help_link_followed`
for that help id, then a `docs_page` line for its page marked as coming from help. A shared
link that carries the help mark also counts as coming from help, which is good enough for this
purpose. Firefox is not tested, as for the rest of the wizard.

## New entities and identifiers

- **Routes of the front server:** `GET /docs`, `GET /docs/<page>`,
  `GET /docs/assets/<name>.<hash>.<ext>`. The four `GET /guides/<guide>` answers become
  redirects. The redirects have no end date, since they are public addresses.
- **Page ids:** the last part of each of the 25 addresses above (`index` for the contents page,
  which is served only at `/docs`), plus `not-found`.
- **Help ids:** `step-parts`, `step-settings`, `step-layout`, `step-preview`, `step-send`,
  `advanced-settings`, `config-printers`, `config-printer`, `config-connector`, `config-pair`,
  `config-add-printer`, `config-add-download`, `config-filament`, `config-add-filament`,
  `config-profile`, `config-add-profile`, `config-profile-advanced`, `config-history`.
- **Page lines:** `screen_help_opened` (`help`, `in_onshape`) and `screen_help_link_followed`
  (`help`, `docs_page`). Both are notes and send nothing to Sentry.
- **Front server lines:** `docs_page` (`page`, `from`), `docs_not_found` (`asked`) and
  `docs_lines_dropped` (`count`). None of them sends anything to Sentry.
- **The rule for renaming:** a published page id or linked anchor is never removed. It gets a
  redirect row, held by `docs/user/published.json`.
- **Code names:** everything new in the wizard is prefixed `screen-help` (files, ids, classes)
  or `SCREEN_HELP_` (sentences), never `help` alone, so it is never confused with the view tips'
  `help-btn`, `help-pop` and `HELP`.
- **Files and commands:** `docs/user/` (sources, renderer, export), `make -C docs/user render`,
  `make -C docs/user export OUT=<folder>`, `contracts/scripts/check_docs.py` and
  `make -C wizard docs-pictures`. The details list every file
  ([Files](2026-12-21-documentation-design-details.md#files)).

## Differences from the code as built

The details' [Files](2026-12-21-documentation-design-details.md#files) table is the full list.
In short:

- **The old guide pages go.**
  - `front/src/penguin_front/guides.py` becomes four redirects.
  - `guide_pages/` and `front/scripts/render_guide.py` are removed.
  - `tests/test_guides.py` and `tests/test_guide_models.py` become parts of
    `tests/test_docs.py`.
- **The served guides move.**
  - Four documents move into `docs/user/` and are rewritten: `printer-connector.md`,
    `bambu-lab-printer-ready.md`, `first-prints-on-a-new-model.md` and `petg-profiles.md`.
  - `how-to-pair-a-printer.md` becomes a short pointer, since pages of before link to it on
    GitHub. The words test that reads it is changed with it.
  - The project guides that stay in `docs/guides/` are not user documentation.
- **The wizard's links move to one module.**
  - The links in `outage-model.js`, `printer-model.js`, `send-choice.js`, `sending.js` and
    `config/printers/section.js` move to `src/docs-links.js`, as relative addresses.
  - The wizard tests that pin guide addresses change with them.
- **The wizard's page changes.**
  - `wizard/src/index.html` gains the three help icons and the dialog.
  - `tests/page.test.js` lists the eight new ids among those not in the mockup.
  - The style goes in `src/css/screen-help.css`. `panel.css` is untouched.
- **The wizard's code changes.**
  - The store gains `configScreen`; advanced settings is read from the existing `advanced`.
  - The printers section exports its screen names.
  - Reloading for a new version waits while the help overlay is open.
  - `reports.js` gains the help lines' own budget and family.
- **The front server changes.**
  - The rules' tests, the sign-in exceptions' test, the slow-request prefixes and Sentry's
    route prefixes gain `/docs`.
  - Sentry's table gains the three new lines as sending nothing.
  - `reports.py` gains the help lines and their own limit.
- **The contracts change.**
  - [The wizard and the front server](../../contracts/wizard-front-server.md) gains the routes,
    the redirects and the two page lines, and its table of the guide page that the steps link
    to names the new page.
  - [The error report](../../contracts/error-report.md) gains a "Never shown" note on the two
    pairing codes, so its notes are the only list of codes never shown.
- **The project documents change.**
  - `CLAUDE.md`'s paragraphs on guide pages, on a guide for a person and on the front
    server's row change to the documentation site, and its table gains `docs/user`.
  - `docs/architecture.md`'s two links to the moved guides change.
- **The documentation check shares, not copies.** It imports its lists of retired phrases, the
  connector's placing words and its JavaScript string scanner from the contracts' word check.
- **The pictures' scene** answers who the user is, the configuration and the printers from its
  own made-up data, not from the contract examples the fakes use elsewhere.

## The owner's choices

Each is built as recommended, so nothing waits. Changing either later is small.

### The look of the documentation pages

The guide pages today use the owner's dark house style for documents. The documentation pages
show pictures of the wizard, which is light, and are read by people outside the project.

- **Light, like the wizard (recommended).** The pictures sit on the same colours as the panel
  they show, and a user moving from the panel to the page sees one product. It costs a
  stylesheet of its own, made from the wizard's palette and type.
- **Dark, the house style.** It matches the documents the owner reads. But light pictures on a
  dark page look like windows cut into it, and the page looks like a project document rather
  than part of the product.

Not known: how the pages look to the people who will read them. Nobody outside the project has
read one yet.

### Search engines

`/robots.txt` asks every crawler to stay out of the whole site. If search engines could read
the documentation, people outside the project could discover PenguinSlicer and find an answer
without knowing the address.

- **Keep it closed (recommended for now).** Nothing changes. The documentation is reached from
  the panel and from links people share, while PenguinSlicer is still being proven with its
  first Onshape groups.
- **Let crawlers read `/docs`.** One line in `/robots.txt`. The documentation becomes findable,
  and with it the product.

Not known: whether the owner wants PenguinSlicer found by strangers yet.

## Adversarial review (folded in)

[The review](../orchestration/documentation/reviews/spec-review.md) of Mon 2026-12-21 had 5
must-fix findings, 19 should-fix and 14 notes. Each was checked against the code before it was
taken. One line per finding:

- **M1** Help lines took the failure reports' budget of four a minute (`reports.js`). Taken: the
  help lines have their own budget on the page and on the front server ("The log").
- **M2** A refused help line ended the printer lines' family (`groupOf`). Taken: the help lines
  are a family of their own, and the changeover is covered both ways ("The log", Verification).
- **M3** The fakes and examples carry "6238", "FRC 1678", a private address and real-looking
  names. Taken: the scene answers every request from its own data, and each picture's text is
  checked as it is taken ("Pictures").
- **M4** A mismatched `?v=` could be cached for a year. Taken: assets are addressed by hash, and
  any other hash answers `404` ("How the pages are made and served").
- **M5** The brief said Safari was untested and left out known limits. Taken: the brief carries
  the true browser support, the 0.8 mm nozzle and every unproven item ("Wording"). The 0.8 mm
  nozzle is on three pages (details).
- **S1** Reading 8 MB per application build would slow the front suite. Taken: the folder is
  read once per process, with the suite's time measured before and after (details, Serving).
- **S2** A 32 px icon makes the header taller. Taken: a 20 px glyph with a larger invisible
  target, and a test that the header's height is unchanged.
- **S3** "Help" already names the view's "?" boxes. Taken: those are the view tips, and the new
  code is prefixed `screen-help` (Terms, New entities).
- **S4** "Guide" names three things. Taken: the two kinds are how-to pages and reference pages
  (Terms).
- **S5** `advancedOpen` duplicated the store's `advanced`. Taken: the existing one is read, and
  screen names are imported, not written as literals (details).
- **S6** A Node test cannot read the Python navigation lists. Taken: each help text names its
  screens, and the test reads the screens the code registers (details).
- **S7** The check would copy the renderer's anchor rule. Taken: anchors and links are read from
  the rendered pages ("Keeping the documentation true").
- **S8** The list of codes never shown would copy the contract. Taken: it is derived from the
  contract's notes, with one note added for the pairing codes.
- **S9** Quotes would match docstrings and log text. Taken: the patterns come from the named
  sentence sources only (details, rule 2).
- **S10** The check had no time figure and planted faults in a copy of the repository. Taken: a
  fixture tree, one extraction per run, a target of about two seconds printed by its test, and
  the word check's JavaScript scanner reused.
- **S11** The glossary rule would fire on ordinary words. Taken: only the enforced multi-word
  terms are checked, listed apart (details).
- **S12** The cleanup list was incomplete. Taken: every named file is in the details' Files
  table and in Differences.
- **S13** A renamed page had no redirect story. Taken, in a simpler form: `published.json` keeps
  every address ever linked, and the check fails when one stops resolving. This needs no copy of
  the previous release.
- **S14** Some pictures relied on look targets known to be broken. Taken: the pictures reach
  their screens through the passing walks, or through new reaches of their own (details).
- **S15** Nothing kept the cold reader from the repository. Taken: a scratch copy outside the
  checkout, a brief that forbids other reads, numbered findings and one second pass
  (Verification).
- **S16** The renderer depended on a file outside the repository, and the front server's script
  wrote the wizard's module. Taken: `docs/user/` is its own project with its Markdown library
  pinned.
- **S17** The PETG guide rests on FRC sources. Taken: the evidence is described as reports from
  people who print PETG, link targets are outside the word rule, and only anchors that some link
  uses must survive (none today) (details).
- **S18** "A section of a reference page for every screen" had no check. Taken: the coverage
  kind `screens`.
- **S19** The browser and joined tests were unbounded. Taken: one page load per width, one wiring
  case of the chosen text, and the redirect moved to a fast test of `Location`. The joined test
  keeps only the policy and the new tab.
- **N1** The new ids are eight. Taken.
- **N2** `/docs/index` would be a second address. Taken: it answers `404`.
- **N3** The redirect for first prints drops an old link's fragment. Accepted as it is: no link
  uses those anchors, and the section is right (details).
- **N4** The chained assignment `MAX_FILAMENTS = MAX_PROFILES = 20` needs its own pattern. Taken
  (details, rule 6).
- **N5** Where the standings and the states of before are read. Taken: `STANDINGS` and
  `OF_BEFORE` are named.
- **N6** Alex Chen was the signed-in user in the examples. Moot: the scene answers who the user
  is, as Sam Rivera.
- **N7** "Riverside Makers" may be a real group. Taken: the Onshape group is Quillmont Makers.
- **N8** CHECK compares bytes across machines. Taken: it runs in the agent container with the
  pinned Chromium, as an item of the whole-change review's checklist.
- **N9** The stylesheet copied the palette. Taken: the renderer reads `panel.css`'s custom
  properties.
- **N10** Whether container queries apply in the top layer. Taken: the browser test checks the
  dialog's width.
- **N11** The printer details and Onshape group menu have no help text. Intended, now said.
- **N12** A shared link with the help mark counts as from help. Accepted, now said.
- **N13** The repository's and the image's growth from pictures. Accepted at the stated budget.
  Only changed pictures are written.
- **N14** 180 words is more than one screenful at 320 px. Taken: at most 140 words.

No finding was declined outright. N3, N12 and N13 are accepted as they stand, each with its
reason.
