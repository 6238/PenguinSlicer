# User documentation: design

PenguinSlicer gets documentation for the people who use it, in two places: a help icon on
every screen of the wizard that opens about one screenful of help for that screen, and a set
of public web pages at https://penguinslicer.popcornpenguins.com/docs that anyone can read
without signing in. The owner set the scope and four decisions on Mon 2026-12-21; this design
settles the rest. Everything a builder needs beyond this page (each page's contents, every
help text, every picture, every rule of the checks, the writers' brief) is in
[the details](2026-12-21-documentation-design-details.md).

**Who it is for.** A person who has 3D printed before and knows Onshape, and is learning how
PenguinSlicer works and how it handles problems: the members of a school robotics group and
the adults who help them, and anyone else who prints from Onshape. The documentation never
names FRC and never says "student", "mentor" or "team".

**Terms.** These are used with exactly these meanings here, in the details, in the code and
in the documentation itself.

- The **documentation site** is everything served under `/docs`.
- A **documentation page** is one page of it. There are two kinds. A **guide** is built
  around something the reader wants to get done (print parts, set up a printer, recover from
  a problem); the guides are read in a fixed **reading order**. A **reference page** covers
  one screen, feature or topic completely: every control, every setting, every state, every
  error and every figure. The **contents page** at `/docs` lists both kinds. The
  **glossary** is the reference page that defines every term the documentation uses.
- A **documentation source** is the Markdown file a documentation page or a help text is
  made from.
- The **help icon** is the question-mark button at the right end of the "PenguinSlicer" line.
  It opens the **help overlay**, a dialog over the panel that shows the **help text** for the
  screen the user is on. Each help text has a **help id**.
- A **picture** is an image of a real screen of the built wizard, taken by the **pictures
  command** against the wizard's fakes, with made-up names.
- The **documentation check** is one script that holds the documentation sources to the
  product: its sentences, its screens, its codes, its figures and the wording rules.
- An **Onshape group** is the Onshape company or classroom whose users share one
  configuration and its printers. A **printer connector** is the small program an Onshape
  group runs on a computer on the same network as its printers. The **configuration area**
  is the view behind the gear where an Onshape group's printers, filaments, profiles and
  History are edited.

## What the reader gets

```mermaid
flowchart TB
    S["A screen of the wizard"] -->|"help icon"| O["Help overlay:<br/>help text for that screen"]
    O -->|"link, new tab"| R["Documentation page"]
    C["Contents page /docs"] --> G["Guides, in reading order"]
    C --> F["Reference pages"]
    G -->|"links for depth"| F
    F --> X["Glossary"]
```

A user stuck on a screen presses the help icon and reads what the screen is for, what to do
on it and the one thing that most often goes wrong there. The last line links to the
documentation page that covers the screen; it opens in a new browser tab, so the user's work
stays where it was. Someone new reads the guides in order, from "Getting started" to "When
something goes wrong", and follows their links into the reference pages when they want every
detail. Someone who meets a message looks it up on "Errors and warnings", which is organised
by where the message appears.

## The documentation pages

Seven guides, in reading order, and sixteen reference pages. The details give each page's
sections and pictures ([The pages one by one](2026-12-21-documentation-design-details.md#the-pages-one-by-one)).

| Address | Title | Kind |
|---|---|---|
| `/docs` | PenguinSlicer documentation | Contents page |
| `/docs/getting-started` | 1. Getting started | Guide |
| `/docs/set-up-a-printer` | 2. Set up a printer | Guide |
| `/docs/print-parts` | 3. Print parts from Onshape | Guide |
| `/docs/watch-a-print` | 4. Watch a print and stop it | Guide |
| `/docs/run-the-printer-connector` | 5. Keep the printer connector running | Guide |
| `/docs/filaments-and-profiles` | 6. Add a filament and make your own profile | Guide |
| `/docs/when-something-goes-wrong` | 7. When something goes wrong | Guide |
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

The order of the guides is the order an Onshape group meets things: someone sets up a printer
once, then everyone prints. "Getting started" tells a reader whose Onshape group already has a
printer that they can go straight to guide 3; skipping ahead is allowed, depending on a later
page is not.

**Navigation.** Every documentation page starts with one line, "PenguinSlicer documentation ›
Contents", and its title. A guide ends with "Next: <the next guide>" (the last one with
"Back to the contents"). The contents page lists the guides as a numbered list under
"Guides: read these in order" and the reference pages under "Reference", grouped as the
table above groups them, each with a one-line description. There is no menu column, so a page
reads the same in a narrow window.

**What each guide does and does not do.** A guide tells one story with one worked example
(Riverside Makers printing two brackets on their Shop H2S) and links into the reference for
everything else. It never repeats a reference page's lists: where a reader might want every
option, the guide says what most people choose and links. A reference page assumes nothing
about what the reader has read: each term is defined at its first use on the page or linked
to the glossary.

**"When something goes wrong"** explains how PenguinSlicer handles problems before it lists
any: the two kinds of failure (something the user can fix, said in its own words, and a fault
of PenguinSlicer's, always "Something went wrong inside PenguinSlicer."), what the wizard
retries by itself, what each message colour means, and a troubleshooting path for the printer
connector that starts from the word the printer-status icon shows and ends at the step that
fixes it. "Errors and warnings" holds every message, by where it appears: the Parts step,
the Layout step, a slice that fails, the Send step and a print, the printer-status icon's
Not connected cases, the configuration area, signing in, the printer connector's own screen,
the warnings in amber, and the service's own two sentences.

**The old guide pages move.** Each address under `/guides/` answers a permanent redirect to
its new page, and every anchor the wizard or an old link uses exists on the new page:

| Old address | New page |
|---|---|
| `/guides/printer-connector` | `/docs/run-the-printer-connector` |
| `/guides/bambu-lab-printer-ready` | `/docs/printer-models` |
| `/guides/first-prints-on-a-new-model` | `/docs/printer-models#first-prints-on-a-new-model` |
| `/guides/petg-profiles` | `/docs/built-in-profiles` |

The guide on pairing a printer, which nothing served and the wizard linked on GitHub, becomes
part of "Set up a printer". The wizard's links to guide pages and to GitHub all point to
documentation pages, from one module of the wizard's.

## How the pages are made and served

The documentation sources live in `docs/user/` beside the rest of the documents: one Markdown
file per documentation page and one per help text. One command renders them all, as the guide
pages are rendered today: the pages into the front server's source tree, committed, and the
help texts into a module of the wizard's, committed. Nothing is rendered at deploy time.

- **Served without signing in** at `/docs` and `/docs/<page>`, with no script in any page.
  The stylesheet, its fonts and the pictures are files under `/docs/assets/`, so a page is
  small and a picture is fetched once.
- **Caching.** A page is revalidated on every visit (`no-cache` with an ETag, so an unchanged
  page costs a short answer), so a deploy shows new documentation at once. Assets carry their
  content's hash in their address and are cached for a year.
- **A missing page** answers `404` with a short documentation page that links to the contents,
  and the log gets a line naming what was asked, so broken links can be found.
- **Kept true to its source.** Each rendered page records the hash of everything it was made
  from (its Markdown, the pictures it shows, and for a generated part the table it came from);
  the front server's suite fails while any of those changed and the page was not rendered
  again.
- **The look** follows the wizard: its light colours and type, a reading column of about 76
  characters at a fixed left margin, pictures shown at the panel's width with a hairline
  border. This is one of [the owner's choices](#the-owners-choices).

## The help icon and the help overlay

**Where it is.** At the right end of the "PenguinSlicer" line, left of the printer-status
icon, at every width: 320, 480 and 640 px alike, since that line does not change with width.
The configuration area and advanced settings each cover the panel and have their own
"PenguinSlicer" line, so each has its own help icon in the same place; exactly one is visible
at a time. It is the statbotics mirror's icon: a question mark in a circle, in the panel's
accent blue, a 32 px target, tooltip "Help".

**What it opens.** The help text for the screen the user is on: each of the five steps,
advanced settings on the Settings step, and each screen of the configuration area (Printers,
a printer, a printer connector, Add a printer connector, Add a printer, Add a printer type for
download, a filament's section, Add a filament, a profile, Add a profile, a profile's advanced
settings, the History). A question or a conflict shown on a screen takes its screen's help
text. The wizard chooses the text from what it already knows: whether the configuration area
is open and which section and screen it shows, else whether advanced settings is open, else
the step. Eighteen help texts cover every screen; a fast test fails when a screen has none.

**How it behaves.** The help overlay is a modal dialog laid out by the panel's width: below
480 px it covers the whole panel; from 480 px it is a sheet 420 px wide at the panel's right
edge, the panel dimmed beside it. It shows "Help" over the screen's name, the help text, and
at the bottom one link, "Read more: <the documentation page's title>". Opening puts the focus
on its close button (×); Tab stays inside it; Escape, ×, or a click on the dimmed panel closes
it, and the focus goes back to the help icon. It shows nothing that changes with the user's
work, so it needs no request and works with no connection.

**A help text** is at most about one screenful: a title, at most 180 words in short
paragraphs or one bullet list, and the link. It says what the screen is for, the few things a
user does there, and the one thing that most often goes wrong there. The help texts ship in
the wizard's build, so they arrive with the page.

**The link** opens the documentation page in a new browser tab, which is how the wizard
already opens its links to guide pages from inside Onshape's panel. A documentation page needs
no script, so it reads the same even in a tab the panel's frame limits.

**The log.** Each help text opened writes the page line `help_opened` (the help id, and
whether the page is in Onshape's panel), and each press of its link writes
`help_link_followed`; each is sent at most once per help id per page load, so help cannot use
up the page's small budget of reports. Each documentation page served writes a line `docs_page`
naming the page and whether it came from a help link. Together they show which screens people
need help with and whether the link reaches the page.

## Pictures

The documentation pages show about forty pictures of real screens. `make -C wizard
docs-pictures` builds the wizard, serves it from the fake front server with one fixed scene of
made-up data (the Onshape group Riverside Makers, the users Sam Rivera and Alex Chen, the
printer connector Shop with the printers Shop H2S and Lab P1S, the kept trial parts, addresses
in the range set aside for documentation, a fixed clock and time zone), and takes each picture
listed in one file, at 480 px unless the list says 320, at twice the pixel density. A picture
is at most 300 KB and all of them together at most 8 MB; the command refuses one over the
budget and the front server's suite holds both figures exactly.

A stale picture is noticed as a finding, not a failing test: `make -C wizard docs-pictures
CHECK=1` takes every picture into a scratch folder and lists those that differ from the
committed ones. The review of any change to the wizard's screens runs it, and the change
retakes the pictures it changed. A picture cannot be compared exactly and fast in the suite:
it needs a browser and the 3D views.

## Keeping the documentation true

A hand copy of the product's sentences that must be "kept in sync" would drift. Instead:

- **Quoted sentences are checked, not trusted.** A sentence the product shows is written in
  the documentation in double quotes; a button or screen name in bold. The documentation check
  finds each in the code that writes the product's sentences (the wizard's sentence files and
  the error sentences of every component and of the contracts), with a name or figure of the
  sentence matching anything, and fails on one it cannot find. Orca's and the printer's own
  words are quoted after "Orca Slicer:" or "The printer says:" and not checked.
- **Generated where the product holds a table.** The list of every setting a user can change
  is made from the table of settings when the page is rendered. The list of models and their
  standing is held to printer delivery's table of model families, as the guide page is today.
- **Comprehensive, held by checks.** "Errors and warnings" names every code of the error
  report's contract that a user can see, every case of a printer that cannot be connected to,
  and every standing of a model; each section says which in a mark the check reads, so a new
  code without a place fails the suite. "The printer-status icon" names every state of the
  printer. Every screen the configuration area's navigation test walks, and every step, has a
  help text and a section of a reference page. "Limits and figures" gives each figure with the
  constant it comes from, and the check reads the constant.
- **Read in order.** The check holds the reading order: the contents page lists every page
  once, each guide's "Next" is the next guide, a guide links only to earlier guides and to
  reference pages, and the first use of each glossary term on a page links to the glossary.

## Wording

Every writer of a documentation source gets one brief: the owner's writing prompt, verbatim,
and the project's message rules (a named actor; one action per step that says where; a list of
steps ends with what the reader sees when it worked; the printer connector's computer placed by
its network, never by its distance from the printer; "plate" not the user's word for their
work; "Onshape group", never "group" alone; no contractions)
([The writers' brief](2026-12-21-documentation-design-details.md#the-writers-brief)). The
documentation check refuses "student", "mentor", "team", "FRC" and "6238" in any documentation
source, help text or picture's scene, and refuses contractions and the retired phrases the
contracts' word check already refuses. A documentation page promises nothing unproven: it says
the P2S is sliced for but not yet sent to, that the X1, P1 and A1 families are supported on what
is believed of them until a first print, and what a first print on a new model helps with.

## Security and privacy

The documentation site is public. Nothing in a page, a help text or a picture identifies a
person, a real document, a machine or a network: every name in the pictures' scene is made up,
every IP address is in the documentation ranges (192.0.2.0/24, 198.51.100.0/24,
203.0.113.0/24), and the check holds the scene's strings to that. A documentation page answers
with a content security policy that allows only its own stylesheet, fonts and pictures, no
script, no form and no frame (`frame-ancestors 'none'`), with `nosniff` and
`Referrer-Policy: no-referrer`; it reads no cookie and sets none. The help overlay draws its
text through the same text-only builders as the rest of the panel, never as markup; its only
link goes to a `/docs` address, checked when the help texts are rendered and again when drawn.
Nothing changes in the wizard's content security policy. The new log lines hold no user's work,
no address and no name but the help id and the page's.

## Verification

Each guarantee is tested once, at the lowest level that shows it. None waits on real time or
reaches the network.

| Guarantee | Test |
|---|---|
| Every documentation page served without signing in, with its headers, caching, ETag; a missing page answers `404` and its line; each old `/guides/` address redirects with the anchors it needs | front `tests/test_docs.py` |
| Each rendered page and the help texts' module equal their sources and inputs | front `tests/test_docs.py`; wizard `tests/help-texts.test.js` |
| Picture sizes within budget; every picture used exists and every picture is used | front `tests/test_docs.py` |
| The words, the quoted sentences, the bold names, the coverage marks, the figures, the glossary links, the reading order, every link and anchor (pages, help texts, the wizard's link module), the help texts' length, the scene's names and addresses | `contracts/scripts/check_docs.py`, with `--self-test` planting each fault, run by the front server's fast suite |
| Every step and configuration screen has a help text; the help text chosen for each state | wizard `tests/help-choice.test.js` |
| The help overlay draws text as text, links only to `/docs`, writes each page line once per help id | wizard `tests/help-overlay.test.js`, `tests/reports.test.js` |
| The page lines are accepted with exactly their fields | front `tests/test_reports.py` |
| The help icon's place at 320, 480 and 640 px on all three surfaces with no sideways scroll; open and close by click, Enter, Escape, × and the dimmed panel; focus in and back; Tab kept inside | wizard `tests_browser/test_help.py`, in Chromium: focus and the modal dialog's behaviour exist only in a browser |
| The wizard's help link opens the real front server's page in a new tab with its stylesheet and pictures allowed by the page's policy, the `docs_page` line written; an old `/guides/` address with an anchor lands on the anchor of its new page | the one joined test, `together/tests/test_browser_docs.py`: only a real browser against the real front server shows the content security policy and a redirect keeping its anchor |

**Two reviews of the finished content** are required steps of the build, each done once on the
finished whole, not page by page, beside the one review of the whole change the project
already requires. No other review of the content is added.

1. **Voice and audience.** A reviewer reads every documentation page and every help text
   against the owner's writing prompt (active voice, specific, simple sentences, not sounding
   like AI, no hype or filler) and against the audience (has 3D printed, knows Onshape, is
   learning PenguinSlicer and how it handles problems), and against the words never used.
2. **Cold reader.** A reviewer who knows nothing of PenguinSlicer gets only the export of the
   rendered documentation (`make -C front docs-export`: every page as a plain HTML file with
   its pictures and links between the files, and a file giving the reading order), with no
   code, specs or repository. They read the guides in order and then the reference pages and
   confirm: every term is explained before it is used; the whole makes sense read in order;
   each page follows from the one before; the reader always knows why they are being told
   something and what comes next; nothing depends on a later page; and the guides together
   tell one story from a first print to recovering from a problem. Each place they were
   confused is a finding fixed before the build ships.

**What cannot be proven here.** No agent reaches real Onshape, so the help overlay and the new
tab from inside Onshape's right panel are believed until first used there. The log will show
it: a `help_opened` line with `in_onshape` true, then `help_link_followed` for that help id,
then a `docs_page` line for its page marked as from help. Firefox and Safari are not tested, as
for the rest of the wizard.

## New entities and identifiers

- Routes of the front server: `GET /docs`, `GET /docs/<page>`, `GET /docs/assets/<file>`; the
  four `GET /guides/<guide>` answers become redirects.
- Page ids: the last part of each of the 24 addresses above (`index` for the contents page),
  plus `not-found`. Help ids: `step-parts`,
  `step-settings`, `step-layout`, `step-preview`, `step-send`, `advanced-settings`,
  `config-printers`, `config-printer`, `config-connector`, `config-pair`, `config-add-printer`,
  `config-add-download`, `config-filament`, `config-add-filament`, `config-profile`,
  `config-add-profile`, `config-profile-advanced`, `config-history`.
- Page lines: `help_opened` (`help`, `in_onshape`) and `help_link_followed` (`help`,
  `docs_page`), notes, sending nothing to Sentry. Front server lines: `docs_page` (`page`,
  `from`), `docs_not_found` (`asked`), `docs_lines_dropped` (`count`).
- Files and commands: `docs/user/` (sources), `front/scripts/render_docs.py` (replacing
  `render_guide.py`), `contracts/scripts/check_docs.py`, `make -C wizard docs-pictures`,
  `make -C front docs-export OUT=<folder>`. The details list every file
  ([Files](2026-12-21-documentation-design-details.md#files)).

## Differences from the code as built

- `front/src/penguin_front/guides.py` serves pages; it becomes four redirects, and the folder
  `guide_pages/` and `front/scripts/render_guide.py` go. `tests/test_guides.py` and
  `tests/test_guide_models.py` become parts of `tests/test_docs.py`.
- `docs/guides/printer-connector.md`, `bambu-lab-printer-ready.md`,
  `first-prints-on-a-new-model.md` and `petg-profiles.md` move into `docs/user/`, rewritten;
  `how-to-pair-a-printer.md` becomes a short pointer to `/docs/set-up-a-printer`, since pages of
  before link to it on GitHub. The project guides that stay in `docs/guides/` (hosting, the
  session at the H2S, the Onshape panel setup, the review guide) are not user documentation.
- The wizard's links in `outage-model.js`, `printer-model.js`, `send-choice.js` and
  `config/printers/section.js` move to one module, `src/docs-links.js`, pointing at
  documentation pages by relative address.
- `wizard/src/index.html` gains the three help icons and the dialog, `tests/page.test.js`'s
  list of ids not in the mockup gains theirs, and the style goes in `src/css/help.css`;
  `panel.css` is untouched. Reloading for a new version waits while the help overlay is open.
- The contract [the wizard and the front server](../../contracts/wizard-front-server.md) gains
  the routes, the redirects and the two page lines; its section on the guide page the steps
  link to names the new page; CLAUDE.md's paragraph on guide pages changes to documentation
  pages.
- The contracts' word check and the documentation check share their lists of retired phrases
  and the connector's placing words, so neither keeps a copy.
- The fake front server's group name in the pictures' scene is Riverside Makers, not the
  default the fakes use elsewhere.

## The owner's choices

Each is built as recommended, so nothing waits; changing either later is small.

### The look of the documentation pages

The guide pages today use the owner's dark house style for documents. The documentation pages
show pictures of the wizard, which is light, and are read by people outside the project.

- **Light, like the wizard (recommended).** The pictures sit on the same colours as the panel
  they show; a user moving from the panel to the page sees one product. Costs a stylesheet of
  its own, taken from the wizard's palette and type.
- **Dark, the house style.** Matches the documents the owner reads. Light pictures on a dark
  page look like windows cut into it, and the page looks like a project document rather than
  part of the product.

Not known: how the pages look to the people who will read them; nobody outside the project has
read one yet.

### Search engines

`/robots.txt` asks every crawler to stay out of the whole site. Public documentation that
search engines can find lets people outside the project discover PenguinSlicer and find an
answer without knowing the address.

- **Keep it closed (recommended for now).** Nothing changes; the documentation is reached from
  the panel and from links people share. PenguinSlicer is still being proven with its first
  Onshape groups.
- **Let crawlers read `/docs`.** One line in `/robots.txt`. The documentation becomes findable,
  and with it the product.

Not known: whether the owner wants PenguinSlicer found by strangers yet.

## Adversarial review (folded in)

The independent review follows.
