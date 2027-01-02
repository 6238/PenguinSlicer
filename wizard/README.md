# The wizard

Of the wizard a user sees, the panel as a whole is built (the header with its step tabs,
the line under them that says why a step is held and that the server is slow, the plate
summary, Back and Next, the six ways the panel tells the user something and its own
tooltip, with the page retrying every request), and so are the Parts step, the Settings
step with advanced settings, the Layout step, the Preview step's slicing with every slice
failure and its result with the layer preview, a sliced plate that expires, the Send step
with Download as its one button, coming back to running work, the page reloading itself for
a new version and the wizard's reports about itself: phase 2 is built. Of phase 5, the
printer-status icon with the printer details, pairing and unpairing, the Send step with
a printer, the print card after Send with Cancel sending, a print that has gone quiet with Stop
following, the card of the last print and the last-print note, and coming back to the Send step to a print are built, with the
page's following of a print's progress underneath them, and joined with the real front server,
relay and connector against a simulated printer on one machine; none of it has met a real printer.
Of stage 1 of [the plan before other Onshape groups](../docs/plans/2026-12-17-before-other-groups-plan.md),
the page reads the configuration in its new form, built on Thu 2026-12-17, joined with the
real servers and shipped the same day: a
filament list sorted by name with no colour, and
the configuration read again whenever the user moves between steps or comes back to the page.
Of stage 2 of that plan, built the same day and joined with the real servers against two
simulated printers, shipped Sat 2026-12-19: the configuration area behind the gear, with its Printers
section, where printer connectors are paired and printers added, changed and removed; several
printers of an Onshape group, each plate laid out and sliced for its own printer or printer type
and nozzle; the Settings step's Printer and Nozzle; the Send step's printer choice; and the
printer-status icon for several printers. The Layout step's line of figures gives the plate's
sizes only, and the plate summary names the printer
([What is to be built, by phase](#what-is-to-be-built-by-phase)).
Of stage 3 of that plan, built on Sun 2026-12-20 against stand-ins for the front server and
joined with the real front server for the History, shipped Sun 2026-12-20: the configuration area's
filaments, each its own section with its profiles, Add a filament from PenguinSlicer's catalog,
a profile's screen with its own advanced settings, Add a profile, and the History with Download,
Put back and Put back from a file; advanced settings' Filament tab and Save as profile on the
Settings step; and a plate that is sliced keeping its sliced file when the configuration changes
under it, with a line and Slice again.
Of the user documentation, built on Mon 2026-12-21 and shipped that day: the help icon on every
screen and the help overlay with its nineteen help texts and its help lines, every link to a
documentation page in one place, and the command that takes the documentation's pictures
([The help icon and the help overlay](#the-help-icon-and-the-help-overlay)).
Of [the printer choice](../docs/plans/2027-01-01-printer-choice-plan.md), built against stand-ins
for the front server: the printers of all the user's configurations in one menu, with the filaments
and profiles that follow the printer chosen ([The configuration in use](#the-configuration-in-use)).
What waits for the real printer, and for later phases, is listed in
[What is to be built, by phase](#what-is-to-be-built-by-phase).
This guide is its design: what a user sees and does at
every step, what the code in the browser must do and how well, and what is still undecided.
It is written for the person who decides whether the wizard is being built correctly.
[README-details.md](README-details.md) holds what a builder needs beside it: the names in
the code and the record of where each rule came from.

The phases named below are those of [the plan](../docs/plans/penguin-slicer-plan.md):
phase 2, the wizard on one machine with parts from files; phase 3, the same hosted, with
Onshape sign-in; phase 4, inside Onshape; phase 5, the real printer.

A reader short of time starts at [Where to look first](#where-to-look-first), which
points at what nobody has seen drawn and at what is not settled. The parts of the guide, in order:

1. [What it is for](#what-it-is-for), with the terms,
   [The mockup, this guide and Orca](#the-mockup-this-guide-and-orca) and
   [Where to look first](#where-to-look-first)
2. [The panel as a whole](#the-panel-as-a-whole): width, header, how the panel says
   something, who writes a failure's sentences, units, retrying
3. [Signing in](#signing-in) and [The configuration in use](#the-configuration-in-use), then
   [The configuration area](#the-configuration-area) with the Printers section, and
   [Which printer a plate is for](#which-printer-a-plate-is-for)
4. The five steps: [Parts](#the-parts-step), [Settings](#the-settings-step),
   [Layout](#the-layout-step), [Preview](#the-preview-step), [Send](#the-send-step)
5. [The printer-status icon](#the-printer-status-icon), with pairing
6. [When a user comes back](#when-a-user-comes-back)
7. [What the browser keeps, and why it is the record](#what-the-browser-keeps-and-why-it-is-the-record)
8. [How it does the hard parts](#how-it-does-the-hard-parts)
9. [What the wizard asks of the front server](#what-the-wizard-asks-of-the-front-server)
10. [How well it must do it](#how-well-it-must-do-it)
11. [Inside Onshape's panel and outside it](#inside-onshapes-panel-and-outside-it)
12. [Accessibility](#accessibility)
13. [Security, from the browser's side](#security-from-the-browsers-side)
14. [When things go wrong](#when-things-go-wrong)
15. [How it is tested](#how-it-is-tested)
16. [Designed here and not in the mockup](#designed-here-and-not-in-the-mockup)
17. [What is to be built, by phase](#what-is-to-be-built-by-phase)
18. [What is undecided or unmeasured](#what-is-undecided-or-unmeasured)

## What it is for

The **wizard** is the code in the browser: a step-by-step user interface that takes a user
from parts to a print. The user adds parts, chooses a filament and a profile, lays the
parts out on the printer's plate, looks at the sliced result layer by layer, and sends it
to the printer or downloads it. It has five steps, in that order: the **Parts step**, the
**Settings step**, the **Layout step**, the **Preview step** and the **Send step**. It runs
in Onshape's right panel and in a browser tab of its own, from 320 px wide.

It is a component of its own because it is the only one a user touches, and because it
owns three things nothing else has.

- **The record of the user's work.** The parts, the layout and the chosen settings live in
  the browser, and nowhere on a server. Everything a server holds of a plate is a copy
  that can be made again.
- **Everything geometric a user does by hand.** Drawing a part, finding the faces it can
  lie on, choosing how it lies, arranging the plate and checking that every instance fits
  are done in the browser, with no server involved, so that dragging an instance answers
  at once.
- **Everything a user sees.** The other components report failures and progress in fixed
  shapes; the wizard decides where each appears and what stays on screen. It does not
  write the sentences of another component's failure
  ([Who writes the sentences of a failure](#who-writes-the-sentences-of-a-failure)).

What it must never hold: a secret of any kind, a sliced file of its own making, or a
decision about who the user is. It talks to one thing only, the **front server** (the
component behind the wizard's address, which signs users in, passes parts and plates to
the slice service, keeps sliced files and configurations and, from phase 5, talks to the
printer). What passes between the two is fixed by
[the contract between the wizard and the front server](../contracts/wizard-front-server.md).
From phase 4 the **Onshape integration** (the component that makes PenguinSlicer work
inside Onshape) hands the wizard the parts a user picks there; outside Onshape, parts come
from files the user uploads.

```mermaid
flowchart TB
    us["user"] --> wz["wizard, in the browser"]
    oi["Onshape integration"] -->|"picked parts"| wz
    fl["uploaded files"] -->|"parts"| wz
    wz -->|"each part, once"| fs["front server"]
    wz -->|"plate configuration"| fs
    fs -->|"progress, sliced file"| wz
    fs -->|"configuration, printer status"| wz
    wz --- st[("browser's storage")]
```

How the front server, the slice service and printer delivery fit together behind that one
address is in [the architecture](../docs/architecture.md).

### The terms this guide uses

The plan's terms hold here. The ones this guide leans on, each in a sentence:

- A **part** is one distinct solid to print. An **instance** is one placement of a part on
  the plate, labelled with its part's name and a number ("L Bracket #2"). The **plate** is
  the printer's bed and everything on it.
- The **page** is the wizard as loaded in one browser tab, or in Onshape's panel. The
  **panel** is the area the wizard draws in, whether that is Onshape's right panel or a
  browser tab.
- The **browser's storage** is the storage a browser gives a page that outlasts a refresh
  and a closed tab. It is kept for each browser and for each address the page is opened
  at, and what the wizard keeps in it belongs to the signed-in user.
- A **group** is the users who share one configuration and its printers: one Onshape company
  or classroom, or a user alone. Every sentence a user reads calls it an "Onshape group"
  ("your Onshape group"), never a group alone.
- A **configuration** is the shared settings and printers of one group: PenguinSlicer's built-in
  default with the group's own differences laid over it. A user has one for each of their Onshape
  companies and classrooms, and one of their own, **Only me**. The **configuration in use** is the one
  the chosen printer belongs to ([The configuration in use](#the-configuration-in-use)). It holds the filaments, each made
  from a filament of Orca's catalog and holding its own profiles, and whether uploaded files are
  read in inches or millimetres, and the printer types for download. A profile names no printer:
  the page works each profile out for the printer type and nozzle the plate is sliced for
  ([Which printer a plate is for](#which-printer-a-plate-is-for)). The **configuration area**
  is where it is edited, opened by the gear in the header.
- A **printer** is one printer an Onshape group has added, reached through a **printer
  connector**, the program on a computer on the same network as its printers that links them to
  PenguinSlicer; one printer connector may hold several printers. A **printer type** is a Bambu
  Lab model with one nozzle size and flow that PenguinSlicer can slice for; a **printer type for
  download** is one the Onshape group lists to slice for a printer PenguinSlicer does not send
  to. A **nozzle** is a size and a flow (standard or High Flow); the one fitted is what the
  printer reports. A plate's **target** is the printer or printer type it is laid out and sliced
  for, and its **nozzle chosen** the nozzle it is sliced for. A printer is **supported** when
  PenguinSlicer can slice for and send to its model.
- A **profile** is a filament's named way of printing, such as "Structural", under the
  group's own name: a choice of Layers (Thin, Medium or Thick), each of which names one set of
  Orca print settings for the printer in Orca's catalog, with any settings the group changed. A
  **change** is one setting set differently from the profile.
  **Advanced settings** is the view of every setting a user may change, opened from the
  Settings step, and is called so in every sentence a user reads.
- A **plate configuration** is the description of what to slice: the parts, where each
  instance sits and how it is turned, the profile and the changes. A **slice job** is one
  plate configuration being sliced by the slice service. The **sliced file** is what Orca
  writes and the printer runs.
- A **delivery job** is one sliced file on its way to one printer, from Send to the end of
  its print. The **connector** is printer delivery's half that runs on a computer that
  reaches the printer over the network, the connector's computer, which may be anywhere; the
  wizard never talks to it, and the panel calls it "the printer connector" and its computer
  "the computer running the printer connector". The **relay** is printer delivery's other half,
  which runs inside the front server, hands delivery jobs to the connector and holds the
  printer's last status.

A user never reads the word "job". What is sliced and printed is a plate, named in words
by what it holds ("16 instances"), never by a number and never by the sliced file's
generated name. So where this guide describes what a user sees, "a slice" is a slice job,
"a print" is a delivery job from the moment the printer starts, and "a sliced plate" is a
plate whose sliced file is still kept. Each browser tab works with a plate of its own, and
the Remove all parts button empties it to start afresh. No count of plates is kept or
shown, and the wizard's own sentences on the Parts step never call the user's work "a
plate": they speak of parts and of what can be printed together
([What the browser keeps](#what-the-browser-keeps-and-why-it-is-the-record)).

### The mockup, this guide and Orca

Three things say what the wizard is, and they are consulted in this order.

- **The look follows the mockup.** [The mockup](../docs/mockups/print-wizard/index.html),
  at its version 8, is a set of faked screens drawn before any of the wizard existed. The
  wizard looks the same: the same layout, elements, order, colours and wording at
  each width; its type and spacing follow the panel's one type scale, by the owner's
  request of Tue 2026-12-22. Where matching is cheap it matches, and taking over the mockup's style
  sheets is the cheap way. Small differences of pixels are acceptable where there is a
  good reason. The mockup is kept in the repository as the reference for the look. Where
  the owner ordered a different look, the order wins; those departures are listed under
  [The look's departures on the owner's order](#the-looks-departures-on-the-owners-order).
- **The behaviour follows this guide.** The mockup's scripts were faked, so what the
  wizard does is built from this guide, with real parts and real files. Where this guide
  states a decision that differs from the mockup, the guide wins, and it says so where
  the difference stands: a slice has no Cancel button ([Slicing](#slicing)); a returning
  page keeps its plate after the sliced file has expired
  ([Coming back to running work](#coming-back-to-running-work)); a switch beside the
  upload area says how STL files are read, where the mockup has a line of text and no
  control ([The Parts step](#the-parts-step)); and the screens the
  mockup never drew are listed under
  [Designed here and not in the mockup](#designed-here-and-not-in-the-mockup).
- **Orca, for the Layout and Preview steps only.** Where neither this guide nor the
  mockup says what should happen, those two steps behave as Orca Slicer does, because
  they hold complex behaviour that Orca already models: arranging, orienting, laying a
  part on a face through the patches, and inspecting a sliced file layer by layer. For
  the Parts step, the Settings step, and the Send step with the printer-status icon,
  Orca is not a reference. Where this guide differs from Orca on purpose, it says so in a
  clause where the difference stands.

An implementer may read Orca's source to understand its algorithms and methods, and never
copies its code: Orca is licensed under the AGPL and PenguinSlicer under the MIT licence,
and the licence covers the code as written, not the idea behind it.

### The look's departures on the owner's order

The owner reviewed the built panel on Wed 2026-12-02 and ordered these changes to the
mockup's look, and the last two on Thu 2026-12-03. Each is described where it stands; this
list gathers them.

- **The button that empties the plate says "Remove all parts"**, and its confirmation
  asks "Remove all parts?" with the buttons Cancel and Remove all. The word "plate" is not
  used for the user's work in the button or the confirmation, since the panel does not
  use it broadly ([The Parts step](#the-parts-step)).
- **Every message that holds the user on a step has one style and sits at the top of the
  step**, under its title: the red message, a white box with a pale red outline, a red left
  edge and a red first line. On the Parts step that is the message past 150 instances, which
  the mockup put under the list, and the message for a twenty-sixth part, which was a
  notification; they stay in sight while the list scrolls under them. On the Layout step,
  the status line above the view, the mockup's one line that sums up what holds Next, takes
  the red message's style, and the red messages with their buttons stay under the view, as
  the mockup has them, so that nothing above the view changes height and the view never
  moves on the page while the user drags or turns
  ([How the panel tells the user something](#how-the-panel-tells-the-user-something),
  [What is on the step](#what-is-on-the-step)). A red message already showing stays where
  it is while another comes or goes, so a screen reader does not read it out again.
- **The Parts step and the Settings step are one column at every width, at most 480 px
  wide, held at the left.** The mockup put the parts in two columns from 680 px, and the
  Filament and Profile menus side by side and the quick changes two to a row from 480 px.
  One figure, 480 px, serves every column of rows and fields, advanced settings' included,
  so that a value stays near its name; the 3D views and the cards that hold them keep the
  panel's full width ([The three widths](#the-three-widths)).
- **Every menu draws its own chevron**, 12 px in from its right edge (8 px for the smaller
  menus of advanced settings), with a little more room before the edge than the browser's
  own.
- **Infill offers 10, 15, 20, 30, 40, 50, 90 and 100 percent, and Walls 2, 3, 4, 5 and
  6**, where the mockup offered 15, 25, 40, 60 and 100, and 2, 3, 4 and 6
  ([The Settings step](#the-settings-step)).
- **In advanced settings every value box and menu keeps one right edge**, whatever the
  unit after it: a unit that may also be a percentage ("mm/s or %") takes two lines, the
  unit and then "or %".
- **Advanced settings' three levels are told apart**: a section's heading is a tinted band
  across its card and stays pinned in sight while its rows scroll; a setting group's heading
  is small capitals in grey, semi-bold, with no rule under it and more space above than
  below. The chevrons and the rows are as the mockup has them
  ([Advanced settings](#advanced-settings)).
- **The view of every setting is called "Advanced settings"**, where the mockup gives it
  another name, everywhere a user reads it: the button, the view's header, the changes box
  and the tooltips.
- **The slicing card shows the time taken and no time left**: no "about 0:44 left", no
  "finishing", no "taking longer than the expected"; only "no news since …", in amber, when
  nothing has been heard ([Slicing](#slicing)).
- **With no printer paired, the Send step says it shortly**: "Sliced file cannot be sent
  directly to printer." and "Follow these instructions to pair a printer with
  PenguinSlicer.", the sentence a link to the documentation page on setting up a printer
  ([Pairing a printer](#pairing-a-printer)).
- **A selected instance on the Layout step is drawn in one strong blue**, whatever its part,
  where the mockup kept the part's own colour with a faint glow; one that breaks a placement
  rule while selected is a darker red than the red of the others. The face patches, which
  lie on the selected instance, are white instead of the mockup's blue, so that they show on
  the blue ([Moving, turning and looking](#moving-turning-and-looking)).
- **No part is coloured near that blue.** Three of the mockup's part colours, a slate blue, a
  lavender and a sky blue, are replaced by a sage, a mauve and a peach, on the Parts step's
  pictures as in the 3D view.
- **The Send step is one column, with one style of message, and a print's outcome comes
  first** (the owner's testing of Sat 2026-12-05). The mockup put the card of what will be
  printed beside the printer's part from 680 pixels, drew the plate-clear line as a filled
  yellow box with a warning sign beside white messages with amber words, said how the user's
  print ended in one small green line, and showed three "not known yet" figures while a print
  had given none. The step is now one column at most 480 pixels wide, held at the left, read
  from the top; every message on it has one shape; after a print, a card of how it ended is the
  first thing on the step and sending again is below it, secondary; and while the printer gives
  no time left, the card estimates it from the slice's own print time
  ([The Send step](#the-send-step), [After Send](#after-send)).
- **The icon never reads Failed** ([the design of Mon 2026-12-07](../docs/specs/2026-12-07-last-print-and-printer-state-design.md)).
  The mockup's red "Failed" after a failed print is gone: the icon's word and dot say only
  what the printer can do now, and how the last print ended is a small badge on the printer
  glyph while it is news, with lines in the printer details and on the Send step
  ([The last print's ending](#the-last-prints-ending)).

### The configuration area and the printers against the later mockup

The configuration area with all its sections, the Settings step's Printer and Nozzle, the Send
step's printer choice and the icon for several printers follow the mockup drawn for
[the plan before other Onshape groups](../docs/plans/2026-12-17-before-other-groups-plan.md).
Beside its pictures, these small differences are left, none ordered by the owner:

- Every dropdown menu (Profile and the quick changes) keeps version 8's smaller grey arrow, 12 px
  in from its edge, where the later mockup draws a larger one 10 px in; the new menus of rows
  (Filament, Printer, Nozzle) take the larger one. Changing it touches every menu of the wizard
  and its tests, so it is left for the owner.
- The Settings step keeps the quick changes under Profile, as phase 2 built them, where the
  later mockup draws only Advanced settings.
- Add a printer connector draws its list of steps further in with its link underlined.
- On a printer's screen, Change sits right after the access code and the IP address, where the
  later mockup puts it at the box's right edge.
- The printer details for several printers, and the Layout step's "Laid out for …" line, which
  stands under the view with the step's other messages, have no picture of their own in it.
- While a change of printer is held at the Send step, the summary and the button name the
  printer chosen though the plate's target is still the one before; the later mockup draws the
  same words.
- Of stage 3's screens (the filaments, profiles and History): every menu of the area draws the
  one larger chevron the stage 2 screens took, where the later mockup's search menus draw a small
  triangle; a setting PenguinSlicer no longer has is named by Orca's own name ("pressure_advance"),
  since the table of settings no longer holds its label; and Add a filament's reason for being
  off past 20 filaments is its tooltip alone, as the mockup has it. Every text box of the area is
  white, the stage 2 screens' included.

## Where to look first

Two places hold what is most worth a second look, and they can be read without the
rest.

- **The screens designed here and not in the mockup.** These screens and states have
  never been drawn; they exist only as the words of this guide. The table under
  [Designed here and not in the mockup](#designed-here-and-not-in-the-mockup) lists them
  and links to each.
- **What is undecided or unmeasured.**
  [What is undecided or unmeasured](#what-is-undecided-or-unmeasured) holds what phase 2
  must learn by trial (whether the layer preview can be fast enough without a graphics
  card, and whether the new geometry works on real parts), what only real Onshape can
  confirm in phase 4, two things only use will show (whether the browser's storage holds
  a full plate, and whether progress reaches the page as it is sent when hosted), seven
  items of the design that are still open (what a quick change's menu shows for a value
  not on it, what the panel shows after a print is no longer followed, whether the panel
  says that a part will need supports, who writes the one-line description of a
  plate, what a save shows while the slice service cannot be reached, what choosing a printer
  type of another plate size at the Send step does to the layout, and which printer a print
  card names), and the open items of
  the other three guides that would change what the panel shows.

Everything else in the guide is stated as the design. Its targets for speed and memory
are in [How well it must do it](#how-well-it-must-do-it), each with whether anything has
been measured.

## The panel as a whole

### Width and look

The panel is fluid: it works at 320 px and lays out wider when it has more room, and
dragging Onshape's panel wider changes the layout exactly as widening a window would,
because every rule is measured on the panel and not on the window. Three widths change
the layout (480, 520 and 680 px); what changes at each is in the table at the end of this
section, [The three widths](#the-three-widths), once the things it names have been
described.

The look is the mockup's
([The mockup, this guide and Orca](#the-mockup-this-guide-and-orca)), which is
PenguinCAM's light theme, so that a user of that CNC wizard meets nothing new:
a pale grey background, white cards, a blue accent, body text at 14 px, a step title at
18 px. Two departures: amber text is darker than PenguinCAM's, which is hard to read on
white, and a step tab's hover is light. The font is PenguinCAM's, which starts with the
system's own font, so the panel looks slightly different on each system; that is
accepted. The dark house style of the project's documents does not apply to the wizard.

Type and white space follow a small number of patterns, the same on every screen, so that the
panel reads as one deliberate design rather than a collection of screens made at different
times (the owner's request of Tue 2026-12-22). There are five text sizes, each with its own
line spacing: the smallest for capital labels over a group and for counts, a small size for
field labels, hints, notes and other secondary text, the body size for everything a user reads
or presses, a larger size for a section's heading and the largest for a screen's title. There
are two weights, regular and semi-bold; semi-bold marks only headings, names and the one thing
on a line that matters most, and every button, the main one included, is regular. Capital
labels are the only spaced-out text. The space between things is likewise a short list of
steps, and the same relationship always takes the same step: a label sits close to its field,
fields and cards stand a little further apart, a section's heading has more room above it than
below. The details file's [Type and spacing](README-details.md#type-and-spacing) lists every
role and its size, and a test refuses a style sheet that writes a size of its own.

### The header

The header is the same on every step. Its first line holds "PenguinSlicer" and, at the
right, the **help icon** and the **printer-status icon**: a small pill with a printer, a
coloured dot and a word, which says at a glance whether the user's printers are free
([The printer-status icon](#the-printer-status-icon)). The help icon opens help for the screen
the user is on ([The help icon and the help overlay](#the-help-icon-and-the-help-overlay)).
Between the two icons is a gear that opens the configuration area
([The configuration area](#the-configuration-area)); its tooltip is
"Configuration". Below that are the step tabs. The header names no configuration: the printer
chosen says which one is in use ([The configuration in use](#the-configuration-in-use)).

**The step tabs.** From 480 px they are PenguinCAM's: a number, a name, and a check mark
after the name of a finished step. Below 480 px they are five small numbered circles
joined by a line, a check in each finished one, the current one filled in blue with its
name beside it, so the header stays one row and the content the user works with stays high
in the panel. Every circle is clickable, and every circle but the current one, whose name
already shows beside it, has its step's name as its tooltip ("3. Layout"). A click on a
tab goes there when every step before it allows it. When one does not, the **panel
line** says so. The panel line is one line under the tabs with two uses. It is drawn over
the top of the step, hanging from the header, so the header never changes height when it
comes or goes, however many lines its reason takes, and nothing under it moves; a press on
what it covers reaches what is under it, but for its own link and button. Its passing use
names the step that holds a click and why ("Layout first: 23 instances are closer than
12 mm with supports on."), and goes at the user's next move or after a few seconds. Its
lasting use is the message that the server is slow or cannot be reached
([When the server is slow](#when-the-server-is-slow-or-cannot-be-reached)), which stays
until a request is answered and may hold a link or a button. When both apply the lasting
use is shown and the passing one is not, since a user whose click was held can see why
from the step itself.

**The plate summary.** Three lines of
text sit under the header, the same on every step, the Parts step included, and updated at once: the parts and
instances ("1 part · 1 instance"), then the filament and the profile ("PETG ·
Structural") followed, while there are changes, by a pill that counts them ("+2 changes").
A filament or profile name too long for the line is cut with an ellipsis, never wrapped,
with the full name as its tooltip; the pill stays whole. The second line is as tall as the
pill even without it, so nothing below moves when the pill comes or goes. The summary
gives no plate area, print time or grams: the Send step states those. The pill is a button:
a click opens the **change details** joined to it, one plain line for each change
("Quality › Resolution: 0.014 mm (profile 0.012 mm)"), closed by a click elsewhere, Escape
or the pill again. The Settings step has four **quick changes**, menus for the settings
most often changed; a setting that has one is named in the quick change's words ("Others ›
Bed adhesion: Off (profile Auto)"), so the menu and the line agree. A third line names the plate's
target, the nozzle and the build plate chosen, "Shop H2S · 0.6 mm High Flow nozzle · Textured PEI", or
"… · Nozzle not known"; it names no build plate for a printer that gives no choice of one, a Prusa; it wraps
where the panel is narrow, so that the build plate is never cut off;
a printer type is named by its model ([Which printer a plate is for](#which-printer-a-plate-is-for)).

**Back and Next** sit at the bottom of every step. Next is off until the step's rules pass,
and the step says why. Back is off on the Parts step.

### The help icon and the help overlay

The **help icon** is a question mark in a circle, in the panel's accent blue, at the right end
of the "PenguinSlicer" line, left of the printer-status icon; its tooltip is "Help". That line
does not change with width, so the icon is in the same place at 320, 480 and 640 px, and the
glyph is drawn about 20 px with a larger invisible target, so the header keeps the mockup's
height (a browser test measures the header with and without it at each width). Advanced
settings and the configuration area each cover the panel with their own "PenguinSlicer" line,
so each has its own help icon in the same place; exactly one is visible at a time.

It opens the **help overlay**, a dialog over the panel that shows the **help text** for the
screen the user is on: each of the five steps, advanced settings, and each screen of the
configuration area. Eighteen help texts cover every screen, and a fast test fails when a screen
the wizard registers has none. A question or a conflict shown on a screen takes its screen's
help text; the printer details and the pages before signing in have
none of their own, and with one of them open the icon shows the step's. A help text is about
one screenful: a title, at most 140 words saying what the screen is for, the few things a user
does there and the one thing that most often goes wrong, and one link at the bottom, "Read more:"
and the title of the documentation page that covers the screen. The help texts ship in the
wizard's build, so the overlay needs no request and works with no connection.

Below 480 px the overlay covers the whole panel; from 480 px it is a sheet two thirds of the panel wide (420 px at least, 800 px at most) at the
panel's right edge, with the panel dimmed beside it. Opening puts the focus on its close button,
and Tab stays inside the dialog: Chromium does not keep it there by itself, so the overlay wraps
it. Escape, the close button or a click on the dimmed panel closes it, and the focus goes back to
the icon. The page does not reload itself for a new version while the overlay is open, as it
waits while a form of the configuration area holds changes. Its text is drawn as text, never as
markup, and its one link goes only to the documentation site.

The link opens the documentation page in a new browser tab, so the user's work stays where it
was; the page needs no script, so it reads the same in a tab that Onshape's frame limits. Every
link of the wizard's to a documentation page (the printer connector's steps, how to pair a
printer, the two modes of each family of printers, the models list) is a relative address of
one place in the code, so it reaches the same front server from a tab, from Onshape's panel and
on one machine, and the documentation check fails when one stops reaching its page and section.

The **view tips** are a different, older feature and stay as they are: the "?" buttons inside
the Layout and Preview steps' 3D views, whose small boxes say how to move the view. The help
texts of those two steps point to them.

**What it reports.** The overlay writes a help line, a note to the log, when a help text is
opened (which one, and whether the page is in Onshape's panel) and when its link is followed
(which documentation page), each at most once for each help text in a page load. The help lines
have their own budget of four a minute and their own family, apart from the failure reports: a
front server of the release before refuses them during a deploy's overlap, which stops only the
help lines and never silences a failure report or a printer line. Together with the front
server's line for each page served, they show which screens people need help with and whether
the link reaches the page. The overlay and its new tab inside real Onshape's panel are believed
until their first use there, which the help lines show.

**The pictures.** The documentation pages show pictures of the built wizard's screens, taken by
one command that serves the wizard from its fake front server with a scene of made-up names and
addresses, and refuses a picture whose text holds a word the documentation never uses, an
address outside the ranges set aside for documentation, or a name the scene does not hold. A
change to the header changes every picture, and a change to a screen its pictures: the change
retakes them ([the documentation's README](../docs/user/README.md#the-pictures)).

### How the panel tells the user something

The panel has six ways to say something, and each kind of news always uses the same one.
The screens below are written with these words.

| Way | What it is | Used for |
|---|---|---|
| **Notification** | A card at the top of a step, under the plate summary, closed with × | Something that happened and is on no row: a part that was not added, sending cancelled, work resumed. It belongs to its step and goes when the user leaves the step or as soon as it stops being true |
| **Message** | A block in the body of a step: one sentence of what happened, one of what to do, and its buttons. Red when it holds the user on the step, amber when it is a caution, grey when it only informs, green when something was done. Every red message of the Parts step sits at the top of the step, under its title, and stays in sight there while the list of parts scrolls under it. On the Layout step, what holds Next is said at the top by its status line, one red line in the same style above the view, and the red messages with their buttons sit under the view, so that the view never moves on the page; a red message already showing stays in place while another comes or goes; a red message for something that happened once (a part that was not added) closes with ×, as a notification does, and closing it with the keyboard leaves the keyboard on the step. A part's name that is one long word wraps inside the box rather than running past its edge | Too many instances or different parts, a problem on the plate, a slice that failed, a printer that cannot take a send, a sign-in that could not be made |
| **Card** | A white bordered box that holds a state for as long as it lasts | Slicing progress, the progress of the user's print, a busy printer |
| **Joined box** | A small box that opens joined to the header element or icon it belongs to. Each has its own name, and the guide uses that name | The printer details, the change details and the colour key |
| **Line** | One short sentence in a fixed place | A consequence the user cannot see; the panel line under the tabs |
| **Confirmation** | The panel asking once more before something is lost: a small box joined to the control that was pressed, holding the question in one or two sentences and two buttons, the one that goes ahead and the one that keeps things as they are. Escape or a click elsewhere keeps things as they are | Remove all parts, Reset all, Stop following, Unpair |

The word **Details**, with a capital, is kept for one thing only: the folded part of a
message, which the user opens by the word "Details" to read more.

**Tooltips** are the panel's own: a small white box in the panel's font at body size, which
appears after the pointer has rested on an element for a moment, much sooner than a
browser's own tooltip (the figure is in [How well it must do it](#how-well-it-must-do-it)),
and at once when the keyboard focuses an icon or a step circle. It sits under its
element, or above it where the panel ends, and is kept at least 6 px inside the panel's
edges, so it never leaves a 320 px panel. A tooltip says only what is not on screen: an
element whose text is fully visible has none, and one whose text is cut short shows the
whole text. Only the options inside an open menu keep the browser's tooltip, because the
browser draws an open menu. Touch shows no tooltip, so nothing a user needs is said by a
tooltip alone.

### The words it uses

**No role words.** No sentence a user sees says "student", "mentor" or "team", because
PenguinSlicer is used by people who are not FRC teams; the one exception is "the
PenguinSlicer team" of the service's words, below. A group's own name ("6238 (Popcorn
Penguins)") is shown as the group wrote it. No user of a group has rights another lacks,
so no sentence sends the user to "an administrator".

**One name for the printer connector.** A sentence about printer delivery's program that
talks to the printer calls it "the printer connector", and its computer "the computer the
printer connector runs on", which may be anywhere that reaches the printer. No sentence
calls it by an older name, such as "the PenguinSlicer program", or says that its computer
is beside the printer. The page "How to pair a printer" is held to
the same words.

**Nothing of the inside of the service.** PenguinSlicer is a hosted service, and every
sentence the wizard writes reads as one: it never speaks of disk space, working files or
folders, memory, a server that needs fixing, what crashed, stopped or started, the names of
the parts of the service, codes or the words of the web's plumbing. Those go to the log, for
whoever runs PenguinSlicer. Where the fault is the service's and not the user's, the wizard
says exactly what every component says for such a fault, "Something went wrong inside
PenguinSlicer." and "Tell PenguinSlicer developers what you were doing when it happened.", the
service's words; they name PenguinSlicer developers and give no means of reaching them, and
never offer to try again, which a button does where trying again can help. A test walks every
sentence the wizard can write and fails on any word of the inside.

**Little help text, generous errors.** No line sits under a step title and no instruction
under a control. A short line stays only where an action has a consequence the user cannot
see; each is named at its step. How to move things with the mouse is behind a "?" icon on
the two steps that have a 3D view. Errors get the opposite treatment: each says what went
wrong and what is specific to it (which part, what about it, where to look), and never
generic troubleshooting ("check that this computer is online") or anything of
PenguinSlicer's internals. Three messages carry more, folded under **Details**: two slice
failures and a failed print.

**Nothing is said about orientation.** After an instance is laid down, by the user or by
the wizard, nothing says how it lies now: the view shows it. What is said is a move the
wizard made that the user did not ask for.

### Who writes the sentences of a failure

Every failure is an error report: what happened in a sentence a user understands, where,
what to do next, the single action that fixes it when one does, and the underlying detail,
which is kept for the server's log and never shown. **The component that failed writes
the sentences.** This is a requirement on the boundary between components, and every
failure this guide describes follows it.

One thing a user reads is written by no component of PenguinSlicer. On the two slice
failures about a gap with nothing under it, the folded Details quote Orca Slicer's own
sentence, marked as Orca's, and nothing of Orca's is quoted anywhere else
([Orca's own sentence under Details](#orcas-own-sentence-under-details)). The rule still
holds for the wizard: the slice service puts the quotation among what its error report
holds for the user, and the wizard shows the error report as it is and never reads the
detail kept for the log.

| The failure is | Its sentences are written by | The wizard |
|---|---|---|
| The slice service's: a part it refuses or warns about, a plate it refuses, a slice that fails, runs too long or runs out of memory, no room to wait | The slice service | Shows them as they are |
| Printer delivery's, from phase 5: a send it refuses, a print that failed or waits for a person, a wrong pairing code | Printer delivery | Shows them as they are |
| The front server's own: a sign-in that could not be made, a group the user is not in, a sliced file that has expired | The front server | Shows them as they are |
| The Onshape integration's, from phase 4: a part Onshape cannot export | The Onshape integration | Shows them as they are |
| Something that happens in the browser: no answer from the front server, a check the page makes before sending anything (a file over the size limit, a twenty-sixth part, a plate over 150 instances, a setting's value in advanced settings that does not fit), every problem of placement on the Layout step, a file the page itself cannot read, a 3D view that is lost, storage that fails | The wizard | Writes them. A fault of the page itself or an answer of the front server it cannot read is a failure of the service and has the service's words |

Every failure is of one of two kinds. A failure the user can act on says what is wrong and
what to change. A failure of the service, something wrong inside PenguinSlicer that nothing
the user changes can mend, has the service's words, whichever component wrote it, and shows no
Details; the page offers Slice again on it only where the same plate may succeed when sent
again, and otherwise no button.

"As they are" means that the wizard neither rewords a sentence nor replaces it with one
of its own made from the report's code. What the wizard adds is its own: where the report
appears (a notification, a message, a row), its colour, the button for the single action
the report names, and its own buttons for moving about (Back to Layout, Back to Parts).
Because the wizard never rewrites, a sentence that reads badly is mended in the component
that wrote it, and in its tests. Two consequences:

- A sentence written on a server cannot know whether the page is inside Onshape, so it
  says "your CAD program" or "in CAD" and never "Onshape". Only the Onshape integration's
  sentences name Onshape.
- Where this guide quotes a sentence of another component, the quotation is that
  component's wording as its own guide gives it, or an example of the kind of sentence
  expected. Where the two differ, the other component's guide wins: the remedy for a
  slice that ran out of memory is the slice service's, for example
  ([When a slice fails](#when-a-slice-fails)).

States that are not failures are the wizard's to put into words, from the figures it is
sent: a slice waiting behind others, a busy printer, a printer not heard from, a print
that has gone quiet. The slice service's sentences fall into two kinds. A failure the user
can act on (a plate too large to slice, settings the slicer refuses together, a part resting
on an edge) says what to change, with no figure of how the service works inside, and says
"print the rest later" (or "print them later") where a remedy is to print some instances
another time, as the wizard's own do. A failure of the service, whatever its cause, shows the
same two sentences: "Something went wrong inside PenguinSlicer." and "Tell PenguinSlicer
developers what you were doing when it happened.", the one place a sentence names people to tell;
its own detail goes to the log. They call the slice service "the slicer" and the machine it
runs on "the server". Printer delivery's sentences follow the same words: none says
"student", "mentor" or "team", which a test of that component checks.

### Units

A part has **units**, inches or millimetres, and they are a label that travels with it:
the units of the Part Studio or Assembly it was picked in, or for an uploaded file the
units chosen on the switch beside the upload area
([The Parts step](#the-parts-step)). The wizard never guesses units from a part's size.

| What | Shown in |
|---|---|
| A part's own size, on every step | The part's units. Inches are decimal to three places, as a machinist reads a drawing ("2.000 × 2.000 × 0.188 in"); millimetres to 0.1 mm |
| Printer and plate figures: the plate's size, the height limit, the spacing between instances, distances between instances, a height above the plate, the layer readout | Always millimetres, as the printer's maker gives them: heights and the spacing to 1 mm, distances between instances to 0.1 mm |
| A comparison of a part's figure with a printer's | Millimetres for both, with the part's own units in brackets when they are inches ("stands 352.7 mm (13.885 in) tall; the printer prints up to 340 mm") |
| Slicing settings, and Orca's own sentence quoted under Details on a failed slice | Always millimetres, as in Orca and in the profiles |

A size is rounded once, from the exact millimetres, in the unit shown, so a part has one
size on every step. A size is never cut short: in a narrow panel it wraps.

### Sizes

Every size of a file the panel shows (the part over the limit, a sliced file downloaded, a
limit in a sentence) follows the one rule all of PenguinSlicer follows, so that the panel and
the servers give the same figure for the same file. A kilobyte is 1,024 bytes and a megabyte
1,048,576 bytes, as Windows counts them, written "kB" and "MB". A file under a kilobyte is
given in bytes. A size is rounded up to a tenth, never to the nearest, so a file over a
limit never reads as the limit itself: the limit on a part is exactly 7.5 MB and a file one
byte larger reads 7.6 MB; the limit on a sliced file is exactly 50 MB. The tenth is written
only when it is not nought ("50 MB", "7.5 MB"). A Mac's Finder counts a megabyte as a million
bytes, so a part the Finder calls 7.8 MB is still within the limit. A sentence states a limit
in megabytes, never in bytes.

### When the server is slow or cannot be reached

The project is deployed continuously, so the front server restarts at any time of day
while people are working, and a request can fall in the gap. The page therefore retries
every request it makes, and a user sees a pause, not an error.

| Time since a request first failed | What the user sees |
|---|---|
| Up to 20 seconds | Nothing, except on the thing that is waiting: a part's row says "Taking longer than usual; still trying…" after 4 seconds |
| 20 to 300 seconds | The panel line, in amber: "The server is being slow. Your browser is retrying in 28 s.", counting down to the next attempt; while the wait before that attempt is longer than 15 seconds, two links follow it, "Try now" and "Stop"; while an attempt is being made, "The server is being slow. Your browser is retrying now." |
| After 300 seconds, or after Stop | The panel line, in red: "The server could not be reached.", with one button, **Try again**, which starts the 300 seconds afresh. The last attempt is made at 300 seconds, so the countdown always runs to a real attempt |

One case shows the red line early. When the server itself asks the browser to wait past
the 300 seconds, no attempt is left to count down to, so the red line with Try again shows
from 20 seconds, in place of the amber one.

These sentences are the wizard's own, since no component answered to write one, and "the
server" in them is the front server, the only server a user's browser knows. The page
follows PenguinSlicer's one policy for retrying
([the design of Sun 2026-12-06](../docs/specs/2026-12-06-phase-4-after-first-use-design.md#retrying-one-policy)).
The waits between attempts grow: each is about 1.4 times the one before it, from one second
(1, 1.4, 2, 2.8, 4, 5.7, 8, 11, 16, 23, 32, 45 seconds), up to a ceiling of a minute, each
moved a little at random so that many pages do not retry in step; there is something to
count down and a struggling front server is not hammered. No sequence is fast for long:
whatever else happens on the page, one failing request makes at most 12 attempts in any
minute. When some other request of the page is answered, a request waiting to retry is sent
at once, but only once in its life: after that only its own waits, Try now or Try again
send it, and a request stopped at 300 seconds is not sent by another's answer at all.
"Try now" makes the attempt at once, for a user who has just mended their own network;
"Stop" ends the retries of everything waiting and shows the red line with Try again, for a
user who would rather not wait a minute between attempts. A request that costs a call to
Onshape's interface, which counts against a yearly allowance, is tried at most three times
when it fails after reaching the server, whatever the failure (the call may have been spent
before it failed), and then fails with a sentence that
says to try again later ([Inside Onshape's panel and outside it](#inside-onshapes-panel-and-outside-it)).
Each attempt has a time limit of 15
seconds (60 for adding a part) for the answer to begin, and the same limit on any silence
while the rest of the answer arrives: an answer that stops halfway, as one does when the
server restarts mid-answer, is simply tried again, while a large answer that keeps arriving,
such as a sliced file of up to 50 MB over a slow connection, is read to its end however
long it takes. Sending a part has no such allowance, because a browser does not tell the
page how much of an upload has gone: the whole part must be sent within the 60 seconds,
which for the largest part allowed, 7.5 MB, needs an upload speed of about 1 Mbit/s;
below that the largest parts cannot be added. The message is on the panel line and not a
notification because it concerns the whole panel and must stay as the user moves between
steps; it goes the moment a request is answered when that answer sends every request
still waiting again, and stays while a request waits that the answer did not send.
Throughout,
nothing of the user's work is dropped: the parts, the layout and the settings are in the
browser's storage, a part whose upload stopped keeps its row, and everything that needs
no server (laying out the plate, changing settings) goes on working. These times cover
every request a user waits on: adding a part, submitting a plate, fetching a sliced file,
sending, cancelling a send.

A dropped **progress stream** (the connection on which the page follows a slice or a
print as it happens) is treated differently at first: the page reopens it silently,
because progress streams are closed routinely, by the hosts' time limits and at every
restart of the front server. It reopens one at once only when the stream brought news;
a stream that closes having brought nothing the card does not already show is reopened
after the same growing pauses as a failed request, so that a server that closes it straight
away is not asked again dozens of times a second. A page that is only following a slice or a print has no
other request waiting, so without a rule of its own it would show a frozen card that
looks current. Two rules prevent that. A progress stream that cannot be reopened is
treated as a failed request once 20 seconds have passed since the first failure to
reopen it, with the same panel line and the same 300 seconds. And a stream that is open
but has carried nothing for 45 seconds is treated as failed in the same way: the front
server keeps a stream alive at least every fifteen seconds, so three such intervals
without a word mean a connection that hangs without closing, which is what a laptop
coming back from sleep most often produces. While a stream counts as failed, the card
that shows a slice's progress on the Preview step (the slicing card) says there is no
news, and the card that shows a print's progress on the Send step (the print card) has
its figures greyed.

One wait is not shown this way. A plate submitted while the slice service is stopping
for a deploy is answered by the front server at once, with the slice service's answer
that it is stopping, so no request has failed. The slicing card shows the slice as
waiting and says that the slicer is restarting, and the page submits again by itself
for up to 300 seconds ([Slicing](#slicing)). The message on the panel line appears only
if those 300 seconds pass without the plate being accepted.

### The three widths

Each width includes itself, and each row names things described above or in the steps
below.

| From | What changes |
|---|---|
| 480 px | The step circles become named tabs. Advanced settings, the view of every setting, shows its sections as a column of names down the left |
| 520 px | The figures of a print on the Send step (percent, layer, time left) sit in one row. The 3D views of the Layout and Preview steps become 4:3 instead of square |
| 680 px | The Send step has two columns |

At no width do the Parts step's list or the Settings step's menus go into two columns. The
two steps are one column at every width, at most 480 px wide and held at the left, as
advanced settings' setting groups are: the owner's order, so that a field never stretches
far from its name. A panel wider than about 510 px therefore leaves room to the right of
these steps. The 3D views and the cards that hold them take the panel's full width at
every width.

## Signing in

Every user signs in with Onshape; PenguinSlicer has no accounts or passwords of its own.
On one machine (phase 2) there is no sign-in at all: the front server signs in a fixed
made-up user and group, and the wizard opens straight on its first step. A page already
open whose sign-in is lost, as when the front server on that machine restarts without a
lasting key, makes the trip described below by itself at a quiet moment; on one machine the
trip signs the made-up user in again at once and the page comes back to the same step with
the plate as it was, so the user sees only a moment's navigation: no "Back where you were",
and a plate that was slicing is still shown slicing and then sliced. From phase 3:

**Signing in is not something a user manages.** Inside Onshape's panel the aim is that
being signed in to PenguinSlicer is not felt as separate from being signed in to
Onshape: the sign-in lasts as long as the user is signed in to Onshape, and the panel
has no sign-out link.

**Inside Onshape's panel, the first time in a browser, the user presses one button.**
The way is PenguinCAM's, which is known to work in Onshape's panel. The panel shows a
plain page with the header's first line and one button, **Connect**. That page is the
front server's to serve, in the wizard's look, since the wizard's code is not sent to a
browser with no sign-in; it has no printer-status icon. Pressing Connect opens a small
window in which the trip to Onshape is made, and the window closes itself when the trip
is done; the panel then shows the wizard on its first step. A page already open whose
sign-in runs out shows the same button in place of the step's content, where it sits as it
does on the Connect page: its sentence above it, the two centred in the step's area, at
every width from 320 px. After that a user who opens
the panel sees the wizard, and nothing about signing in. That one click is what the
design relies on; a trip to Onshape that the user never sees, with no button and no
window, is not tried.

The page learns how the trip ended in two ways and depends on neither alone. The small
window tells the page that opened it, when it can; and the page watches the window, and
when it sees it closed asks who is signed in. A trip through another site can cut the
window off from the page that opened it, which is why PenguinCAM's panel watches the
window too. After three minutes with the window still open the page asks once, and then
goes on watching for as long as the window stays open, since a first approval of the app
may take longer; it shows a failure only once the window has closed. The window is opened
in the press itself, before anything else, so that the browser counts it as the user's
own act. When the browser blocks it anyway, the panel says so in place: "Your browser
blocked the sign-in window." and "Allow pop-ups for Onshape in your browser and press
Connect again." The browser keeps that permission for the Onshape
tab, not for PenguinSlicer. Every step of this, from the press to the answer, is recorded
in the server's log, so that a sign-in that goes wrong in someone's Onshape can be
understood without them.

**When the sign-in is missing or has run out,** the page makes the trip to Onshape by
itself and returns to the same step, with the plate as it was; inside the panel the
trip is made by Connect and its small window, shown in place of the step's content, and
once it ends signed in the step comes back and what was refused is asked again.
The first time, Onshape asks the user to allow PenguinSlicer to read who they are,
which companies and classrooms they belong to, and their documents. PenguinSlicer never
asks for permission to write anything. After that a user who is signed in to Onshape is
asked nothing.
A page that is already open when its sign-in runs out waits for a quiet moment before it
leaves (no pointer down; no menu, joined box or confirmation open; no field being typed
in), so that nobody is taken away in the middle of dragging an instance. Nothing is lost
by the trip, because the work is in the browser's storage and the front server holds no
session to expire.

**When the trip fails,** and only then, the user reads something about signing in. The
user is signed out of Onshape and does not sign in, or refuses Onshape's request, or
Onshape does not answer. What the user then sees is a plain page that the front server
serves, since the wizard's code cannot run without a sign-in: in the
wizard's look, with the header's first line and no printer-status icon, and one message,
with the front server's sentences, of this kind: "PenguinSlicer could not sign you in with Onshape.",
then what is specific ("You did not allow PenguinSlicer to read your Onshape account. It
reads your name, the companies and classrooms you belong to, and your documents, and it
never changes anything in Onshape." or "Onshape did not answer."), then "Your parts, layout and settings are kept in this browser." One button,
**Sign in with Onshape**, takes the trip again. Inside the panel, where the trip is made
in the small window, the window reports the failure to the open panel instead, and the
wizard shows the same message in place of the step's content, with the Connect button. A
page that comes back from a trip and is still not signed in, as when the browser withholds
its cookie, does not leave again by itself, and likewise shows the message in place of the
step's content. In these two cases the wizard's own page is showing, and from phase 5 its
printer-status icon shows a grey dot and "…", since the page cannot ask.

**A different person at the same browser.** PenguinSlicer follows Onshape: when the
person signed in to Onshape is not the one PenguinSlicer's sign-in names, the sign-in is
made again for that person, by the same trip. The browser's stored work is tied to the
signed-in user, and when a different user signs in at the same browser the previous
user's stored work is cleared, so nobody is shown another person's parts. The previous
user, coming back to that browser later, starts with an empty plate.

Inside Onshape's panel the page names, with every request, the person Onshape says is
using the panel, and the front server treats a mismatch with its sign-in as no sign-in,
so Connect signs in the right person. That Onshape names that person by the same id the
sign-in reads is only believed. So the page guards against a loop: if, straight after a
trip by Connect, the person signed in is still not the one Onshape names, the page stops
naming them, records what the two ids looked like, and works as the person signed in.
It keeps that finding in the browser for thirty days, so that a later panel does not ask
for Connect again, and drops it as soon as another person signs in.

**Outside Onshape** a sign-in lasts thirty days from its last use: each use extends it,
so a user who opens PenguinSlicer at least once in thirty days is not asked to sign in
again in that browser. It can also end early for everyone at once, when the key that protects it is replaced in an emergency; the page then makes the
trip as above.

**A browser that keeps the sign-in from the panel.** Safari, Firefox and Brave do not send the
sign-in to a page inside another site, and Chrome does not when its user blocks cookies from
other sites. In a tab nothing changes. In the panel the small window ends with a Continue
button, and the panel then says "Your browser keeps this panel signed out." and asks for a
second press of Connect, at which it asks the browser for the sign-in. Where the browser gives
it, the wizard opens, and later panels need one press or none. Where it refuses, as Brave does,
the panel says "Your browser does not let PenguinSlicer sign in inside Onshape." with a link,
**Open PenguinSlicer in its own tab**. The page never tries again unasked, so it cannot load
without end.

**A browser that cannot run the wizard,** such as Internet Explorer, shows one sentence in place
of the wizard ([Browsers other than Chrome](#browsers-other-than-chrome)).

What of this section can only be confirmed inside real Onshape, and what follows if it
cannot, is under
[To be confirmed inside Onshape, in phase 4](#to-be-confirmed-inside-onshape-in-phase-4).

### Sign-out

Outside Onshape the page has a quiet **Sign out** link at its foot, under Back and Next,
on every step; inside Onshape's panel there is none. It ends the sign-in and shows a
plain page with the header's first line, one sentence, "You are signed out of
PenguinSlicer.", and one button, **Sign in with Onshape**. From that page nothing leaves
for Onshape by itself, since the trip would sign the user straight back in; nor does the
page start one while it is leaving, even if another of its requests is told meanwhile that
nobody is signed in. The stored
work is left where it is: it is shown again only to the same user, it is dropped after
12 hours without use like any stored plate, and it is cleared when a different user
signs in
([What the browser keeps](#what-the-browser-keeps-and-why-it-is-the-record)). The front
server's part, ending the sign-in, is in [its guide](../front/README.md#signing-out).

<a id="the-current-group"></a><a id="a-user-in-several-groups-outside-onshape"></a>

## The configuration in use

A user has one configuration for each Onshape company or classroom they belong to, and one of
their own, **Only me**. The page shows the printers of all of them together, in every document
and in a browser tab alike. The user chooses a printer, never a configuration: the
configuration in use is the one the chosen printer, or the chosen printer type for download,
belongs to, and the filaments and profiles on offer are that configuration's. Neither the
document open in Onshape nor the company it belongs to chooses anything. With no printer
anywhere the configuration in use is Only me, or the one that lists the first printer type for
download.

A user with one configuration never reads its name on a step. With several, the names stand as
headings: over each configuration's printers in the Printer menu and the printer details, and at
the top of the open Filament and Profile menus.

**Another printer, the same parts.** When the printer chosen belongs to another configuration, the
parts and their layout stay, and the page looks in that configuration for the filament and the
profile by the names the user had chosen. What it finds stays chosen, with the user's own changes
to settings. What it does not find is replaced, and one line on the Settings step says so until
the user's next choice: "Home P1P has no Structural profile for PETG. Standard is chosen.", or
"Home P1P has no PLA set up. PETG and Structural are chosen." While the other configuration is being
read, the Filament and Profile menus show the names chosen and do not open, and leaving the step is held,
"Settings first: the filaments and profiles of the printer are being read."

**The configuration is always one the wizard can use.** A configuration nobody has changed is
the built-in default, so a new user can slice without setting anything up. Every
profile of the built-in default slices with supports on. Saved differences that
cannot be used are never the wizard's to handle: the front server serves the built-in
default alone in their place, leaves the saved file untouched and writes an error to its log
([the front server's guide](../front/README.md#the-configuration)). The steps say
nothing of differences that could not be used; the configuration area says it at the top of
each section: "The saved configuration of 6238 (Popcorn Penguins) cannot be used." and
"PenguinSlicer uses its default until a change is saved here."

**When the configuration is read again.** The page reads the configuration again whenever
the user moves between steps, when the user comes back to the page from another tab or
window, when the Filament or Profile menu opens (at most once a second), and when the
configuration area closes or saves. So a change another user of the configuration makes reaches the
page without a reload, and the user's own save is in use at once. A read
that finds the configuration unchanged changes nothing. If the chosen filament or profile is
gone from the new configuration, another takes its place and a notification in amber says
which, in the wizard's own words: "PETG-CF is no longer in the configuration." or "Draft is
no longer offered for PETG.", then "The parts now use PETG · Structural." A filament or
profile renamed in the configuration keeps the user's choice and changes, since the page follows it by
an identifier the configuration keeps, not by its name. Every part of the configuration, the
printers, the printer types for download, the filaments with their profiles and the history, is
edited in the configuration area ([The configuration area](#the-configuration-area)).

**A plate that is sliced keeps its sliced file when the configuration changes.** A newer
configuration read while the plate has a sliced file, or while a slice of it runs, waits: the
sliced file stays on offer, and the result on the Preview step and the Send step each end with
one muted line, "The configuration changed after these parts were sliced.", with **Slice
again**. Slice again takes the newer configuration; when it changes what these parts are sliced
with, the page goes to the Preview step and slices them again, and when it changes nothing they
use (another filament added, say), the line goes and the sliced file stays, since a new slice
would make the same file. The waiting configuration is also taken when the user moves to the
Parts, Settings or Layout step, and when the slice it waited for goes away (a slice that failed,
a sliced file that expired, a change to the plate that the sliced file no longer stands for). A
plate with no sliced file takes a newer configuration at once, and so does every plate after the
user's own save in the configuration area. A filament or profile that is gone is replaced, with
its two sentences, only when the waiting configuration is taken.

**During a deploy,** when an older and a newer front server both answer for a short while,
the page ignores a configuration from a front server older than one it has already heard
from, so a filament the newer release adds never comes and goes; an answer the page cannot
read yet, from a front server older than the page, is asked again quietly.

### A configuration the user no longer has

If the front server refuses the configuration in use, because the user has left that Onshape
company, the page reads the user's configurations and printers again and goes on with the
parts as they are. The printer is gone from the list, so another is chosen by the rule for
new parts, and the page says so as it does for any printer that is gone: "Shop H2S is no longer
among your printers. The parts are now laid out for Home P1P." Nothing is cleared and the page
does not open again. A plate found in the browser's storage for such a configuration is taken up
in the same way.

### To be confirmed inside Onshape, in phase 4

Two things about signing in can only be confirmed with real Onshape. Each
is built on a belief, works in a lesser way if the belief is wrong, and is recorded in
the server's log at the first use, so that the log shows which way it went.

- **Whether Onshape tells a panel who the user is.** It is known to give the document and the
  element. Without the user, the page has
  nothing that tells it a different person is now signed in to Onshape, and PenguinSlicer
  follows that person only when the sign-in is next made.
- **Whether the trip to Onshape can be made inside the panel without the user seeing
  it.** PenguinCAM, the Popcorn Penguins' CNC wizard, does not manage it: it shows a
  "Connect" button and signs in through a small window that closes itself. That is what
  is built, one click the first time in a browser; the unseen trip is not tried.

## The configuration area

Built in stage 2 of [the plan before other Onshape groups](../docs/plans/2026-12-17-before-other-groups-plan.md)
on Thu 2026-12-17, from the approved design of
[editing an Onshape group's configuration](../docs/specs/2026-12-15-editing-a-groups-configuration-design-details.md#the-configuration-button-and-the-area);
shipped Sat 2026-12-19. Its look is the later mockup's, drawn for that plan
([its differences](#the-configuration-area-and-the-printers-against-the-later-mockup)).

The gear in the top line opens the **configuration area**, a view over the whole panel as
advanced settings is; what it covers cannot be reached until it closes, and closing it puts the
keyboard back on the gear. The gear is marked while the area is open.

**The configuration shown.** A user has a configuration of their own, Only me, and one for each
of their Onshape groups. The area opens on the configuration in use, that of the plate's
printer; for a user with no printer in any configuration it opens on Only me. The menu in the
band shows another one. Showing another changes nothing on the plate: the printers, filaments,
profiles and History of the area are then that configuration's, and a save goes to it. The area
stays on what it shows when the plate's printer changes. Any user of an Onshape group may edit
its configuration.

Six rules hold on every screen of the area, at every width:

1. One band across the top with Close at its right end: "Configuration" and the menu of the
   user's configurations, a long name cut with "…". A user with one configuration sees its
   name as plain text, "Configuration · Only me". Below 480 px of panel, Close and the menu of
   sections stand in a second row.
2. The sections listed in a column from 480 px of panel, and below 480 px in a menu opened from
   the band, which closes on a choice, a click elsewhere or Escape. Each list scrolls within its
   own place, so twenty sections never push the screen away.
3. On an item or a task, a button that names where it goes back to ("‹ Printers").
4. A line under an item's title saying what it is.
5. One form at a time, with one foot: Save, grey until something changed, with "Changes not
   saved" beside it, "Saving…" while it is sent, and Remove at the right where the item can be
   removed. A task has one button of its own.
6. A question before something is lost stands in place of the foot.

**Leaving with changes not saved.** Every way off a form (the back button, another section,
Close, another configuration) asks first, at the top of the form: "Shop H2S has
changes that are not saved." with Save, Leave without saving and Keep editing; on a task, "Leave
Add a printer? What you typed is not kept." with Leave and Keep going. The page
never reloads itself for a new version while a form has changes not saved.

**Saving.** One press of Save is one save, sent again unchanged when the network or a deploy
loses its answer, so it is never made twice. When it is made, a green line says what changed in
the words of the configuration's history ("Added Bambu Lab X1 Carbon, 0.4 mm standard nozzle
under For download."), and the page takes the new configuration at once.

**When another user saved first.** A save of the configuration (For download, the filaments
and their profiles, and the History's Put back; a printer's own changes are written as they
come, the last one standing) is refused and the area reads the configuration again, then says what happened in
amber above the foot: "Alex Chen saved a change at 4:32 pm, after you opened this screen." with
"Save again to add your change to it, or Revert to see it."; "Alex Chen changed PETG at
4:32 pm, after you opened this screen." with "Save again to replace that change with yours, or
Revert to see it."; or, when the item was removed, "Alex Chen removed Bambu Lab X1 Carbon at
4:32 pm, after you opened this screen." and "Your change is not
saved. The button at the top goes back.", with no buttons. A save made on another day gives its
day ("Tue Dec 15, 4:32 pm"), and one whose author is not known reads "Another change was
saved after you opened this screen." When the newer configuration
leaves no room for the change (another user's filaments bring the configuration to its 20, say),
there is no Save again: the message says what happened, the form's own button stays off, and
its tooltip says why. A save the server refuses as
not valid, which the screens prevent, is shown in the service's words, since it would be
PenguinSlicer's own fault.

**A slice service that cannot be reached while saving** is waited out as any request is: the
form reads "Saving…" while the page retries quietly, and after five minutes the panel line says
the server cannot be reached, with Try again. Whether the form itself should say so sooner is
open ([Saving while the slice service cannot be reached](#saving-while-the-slice-service-cannot-be-reached)).

### For download

Under the Printers section's lists of printers and of printer connectors stands **For download**: the printer types the Onshape group
slices for without PenguinSlicer sending to them, each "Bambu Lab X1 Carbon, 0.4 mm standard
nozzle". With none: "None. Add a printer type to slice for a printer PenguinSlicer does not
send to." A printer type the catalog no longer offers reads "No longer offered. It still
slices."; one PenguinSlicer can no longer slice for, "PenguinSlicer can no longer slice for this
printer type. Remove it and add another." Remove asks in its row, "Remove Bambu Lab X1 Carbon
from For download?". **Add a printer type for download** chooses a model, a nozzle size and,
where the size has both, a flow; it starts on the first model not yet listed, with its 0.4 mm
nozzle where it has one, standard before High Flow; it refuses a model already listed ("Bambu Lab X1 Carbon is already under For
download."), and is off with "For download already holds every printer type PenguinSlicer
offers." once every model PenguinSlicer offers is there, one entry for each.

### The Printers section

From [the Printers section](../docs/specs/2026-12-15-several-printers-design-details.md#the-printers-section)
of the several-printers design. It has three lists, each under its heading. "Printers" holds every
printer of the configuration shown: "Bambu Lab H2S · Free · 2 nozzles", the state
in the printer-status icon's words ("Printing 61%, Sam Rivera"), and, only when the configuration has
several printer connectors, its own ("Printer connector: Shop"); then "Add a printer to Shop", one for each
printer connector. "Printer connectors" holds each by name with its status ("Online", "Offline since
11:12 am", "Not heard from since it was paired", "Pairing"), then "Add a printer connector". The
third is [For download](#for-download). The three headings are always there, at every width. With
no printer connector, "Printers" says "No printer connector is paired yet." and "Printer connectors" says
what one is. A printer PenguinSlicer cannot
send to has its reason in amber ("PenguinSlicer cannot send to a Bambu Lab P1S yet. To slice for
it, add a Bambu Lab P1S under For download."); a printer of the X1, P1 or A1 family says
"Watch the printer's own screen during the first prints."; and two printers of one model whose serial numbers end alike on two
printer connectors are named together, with "If they are one printer, remove one of them." No
sentence puts a printer connector's name in quotation marks, and the sentences of a printer that
cannot be connected to name the printer and its printer connector by their names in place of
"the printer" and "the printer connector", as in "Shop is not connected, so these cannot be
shown." Their steps send the user to the printer's screen in this section to change the access
code or the IP address, or to remove the printer, since the printer details of a list hold no
such field. A printer whose printer connector was started before PenguinSlicer's update for
several printers reads "The printer connector Shop needs a restart to take PenguinSlicer's
update.", on the printer details and the Send step, with the one step of restarting it at its
computer and the link to the documentation page's section on getting the printer back after the
update.

- **Add a printer connector** says where the printer connector runs, "On a computer on the same
  network as the printer, run the printer connector.", with How to run it, then asks for the
  code the printer connector shows and a name for it, and Pair. When it worked: "The printer
  connector Shop is paired. Add its printers next." When the answer was lost and the page's
  repeat of it is refused for its code, because the first one paired, the page finds a printer
  connector of that name paired by this user in the list and counts the pairing made.
- **Add a printer** asks for the printer's name, its serial number (8 to 32 letters and
  digits), its IP address and its access code, with "PenguinSlicer reaches a printer only when
  LAN Only Mode and Developer Mode are both on." and links to the documentation page that
  explains both.
  What is typed stays in the tab's memory only. The printer connector then connects to the
  printer, which may take a while: the page follows the addition, and sends it again when it
  has gone missing, for up to 10 minutes after the press. Each result has its sentence: "The
  printer rejected the access code.", "Nothing answered at that IP address within 15 seconds.",
  "The printer at that IP address has another serial number.", "The printer connector Shop did
  not finish adding Bench H2S within 10 minutes." and others, each with what to do; on success,
  "Bench H2S is added. Everyone in 6238 (Popcorn Penguins) can now send to it.", with the nozzle
  it reports.
- **A printer's screen** is one form: its name (1 to 40 characters, not another printer's of
  the Onshape group); its serial number, IP address and access code; and its nozzles, at most
  eight, each a size and a flow, with Add a nozzle and Remove (off on the last, since a printer
  has at least one). The serial number, IP address and access code are asked of the printer
  connector once as the screen opens, since PenguinSlicer itself does not keep the access code:
  "Asking Shop…", then the values, or "These cannot be shown while Shop is not connected.", or
  "Shop needs a restart to take PenguinSlicer's update. Restart it on its computer, then try
  again." at once for a printer connector started before PenguinSlicer's update, or
  "Shop did not answer." with Try again, after at most 30 seconds. They stay in the page's
  memory only while the screen is open. The access code and the IP address each have Change.
  One Save writes the name and nozzles and passes a new access code or IP address on to the
  printer connector; the line under each field then follows that change as phase 5's did
  ([Changing the access code or the IP address](#changing-the-access-code-or-the-ip-address)).
  While nothing is typed, the screen follows another user's changes. Remove this printer asks
  "Remove Shop H2S? Nobody in 6238 (Popcorn Penguins) can send to it until it is added again.",
  and says that a print on it keeps printing but is no longer followed.
- **A printer connector's screen** renames it, moves it with its printers to another of the
  user's configurations (the screen says who can then send to them before it is saved: "Everyone
  in FRC 1678 can send to Shop H2S. It uses the filaments and profiles of FRC 1678."), links to
  "Moving this printer connector to another computer", and removes it with its printers: "Remove the printer connector Shop and
  its 2 printers? If it will not run again, delete it from that computer. Its files hold their
  access codes." For Prusas it says "passwords", and for both kinds "access codes and passwords".

**A Prusa** (built Tue 2026-12-29 from [its design](../docs/specs/2026-12-29-prusa-printers-design.md),
joined with the real relay and printer connector
against a simulated PrusaLink). Add a printer first asks the kind of printer, Bambu Lab or
Prusa, and for a Prusa which of eight models it is, in a second menu. No model is chosen for the user,
since a wrong one gives files for the wrong printer: Add printer stays off until one is chosen. What was
typed and the model chosen stay when the kind is changed and changed back. For a Prusa it asks for the name, the IP address, and the username and password of the
printer's PrusaLink page; nothing about LAN Only Mode is said. A password is sent exactly as typed.
When the printer connector cannot add a Prusa, one sentence stands in place of the fields and says
what to do: restart it, wait for one that can and is not out yet for that kind of computer, or
download it again. Before a model is chosen it stands there only when the printer connector can add no
Prusa at all; otherwise it waits for the model. When another printer connector of the Onshape group can, a button moves the form
to it. The fields come by themselves, with what was typed kept, as soon as the printer connector can
add one. A Prusa's screen shows its IP address, username and password, each with Change, and its
nozzles as any printer's. When the printer says that it is another model than the one chosen, a line says so. When the printer connector
was put back to a program that cannot use a Prusa, the same sentence stands there, in the printer
details and at the Send step. With a front server of before, which says nothing of kinds, Add a
printer is as it was.

A plate for a Prusa is sent, followed and stopped as any other. The print card's track has no
Preparing and the card no layer number, since a Prusa reports neither, and no camera is offered. Download gives a Prusa's plate as plain
G-code, the kind of file the printer itself reads.

### Filaments and their profiles

Built in stage 3 of [the plan before other Onshape groups](../docs/plans/2026-12-17-before-other-groups-plan.md)
on Sun 2026-12-20, from [a filament's section](../docs/specs/2026-12-15-editing-a-groups-configuration-design.md#a-filaments-section)
and [a profile's screen](../docs/specs/2026-12-15-group-profiles-design.md#a-profiles-screen-and-its-advanced-settings);
shipped Sun 2026-12-20. The list of sections, after Printers, holds one section for each of the
Onshape group's filaments, by name in alphabetical order under the heading "Filaments", then
Add a filament, then Import from Bambu Studio or Orca Slicer, then the History apart at the foot.

**A filament's section** lists the filament's profiles in the configuration's order, each row
its name with what it is for and its Layers ("Strong parts: 6 walls, 40% infill · Medium"),
then Add a profile. A profile that holds a setting PenguinSlicer no longer has, or a value it no
longer takes, says so on its row in amber. Under "This filament" stand its Name and, read-only,
the filament of PenguinSlicer's catalog it is made from, with the catalog's word on it when there
is one: "No longer offered. It still slices.", "PenguinSlicer can no longer slice with this
filament. Add another filament and remove this one." in amber, or "Standard nozzle values on a
High Flow nozzle." when the catalog has no High Flow form of it for one of the Onshape group's
High Flow nozzles. The name is the section's one form, with Save and Revert; a name is 1 to 40
characters, and one another filament already has, capitals and small letters counted alike, is
refused under the field ("Another filament is already named orange petg."). **Remove this
filament** asks in place of the foot, naming every profile it takes with it ("Remove PETG-CF and
its profiles Strong and Light? Everyone in 6238 (Popcorn Penguins) loses them."), then opens the
next filament by name. It is off for the only filament: "The configuration needs at least one
filament."

**Add a filament** searches the filaments of PenguinSlicer's catalog that it offers, "Filaments
from PenguinSlicer's catalog, for 6238 (Popcorn Penguins)". A count line ("233 filaments fit
your printers.", or "fit a Bambu Lab X1 Carbon." with the Printer menu on one model), a search box
for a name, brand or material, and the menus Brand, Material and Printer narrow the rows as the
user types; Printer starts on "Your printers", the printer types of the Onshape group's
supported printers and of For download, or the built-in default's H2S when it has neither. Each
row is a box to tick, with its lines: "In use as Generic PETG" for a catalog filament the
Onshape group already has, "Not for a Bambu Lab A1." where it does not fit, and the High Flow
line above. A box stays ticked while a search hides its row. **Add** adds every ticked filament
in one save, each with one profile, "Standard", what it is for "<filament> as Orca ships it" and
Medium layers; a second filament made from one catalog filament takes the next free number
("Generic PETG 2"). Add then opens the first new filament's section, which says in green every
filament added. Add is off past 20 filaments, counting those ticked, with "The configuration
holds at most 20 filaments." as its tooltip. Leaving with boxes ticked asks "Leave Add a
filament? What you ticked is not kept." While the catalog is read the screen says "Reading
PenguinSlicer's catalog…", and it reads the catalog again each time it opens.

**Import from Bambu Studio or Orca Slicer**, after Add a filament, brings in the filament and process
presets a user exported from either program ([its design](../docs/specs/2027-01-01-slicer-import-design.md),
built Fri 2027-01-01, not yet shipped). The page reads the files itself and sends none of them. Each
preset is a row to tick, with its name to change, what it is based on, how many changed settings are
taken, and each setting not taken with the reason. A filament preset becomes a filament; a process
preset becomes a profile under the filament chosen in its row, on the Layers nearest to its layer
height. Presets that cannot be taken stand under "Cannot be added" with the reason. **Add** is one save
of everything ticked, so the History shows one entry and Put back undoes it. The file comes from
outside, so what is read of it is bounded: 1,000 entries in an archive, 32 MB unpacked in all, and
1 MB for one preset. Bambu Studio names some filaments for one printer that PenguinSlicer's catalog holds
under Orca's name: such a preset is taken on the one catalog filament of that name for that printer, and
its row says so, since the two programs' values can differ. The log gets counts and the names of settings
PenguinSlicer itself knows, never a name or a note from the file.

**A profile's screen** is one form. Its title is the profile's name, its line "Profile of
PETG", and its back button the filament's name. It holds:

- **Name** (1 to 40 characters, not another profile's of the filament) and **What it is for**
  (1 to 120 characters), each refused under its field.
- **Layers**: Thin, Medium or Thick.
- **What it changes**, in the table of settings' words, a setting that differs by flow shown
  flow by flow; or "Nothing yet: Orca's print settings and Generic PETG's values as they are."
  A saved setting PenguinSlicer no longer has, or a value it no longer takes, stands in an amber
  box ("pressure_advance 0.02 (filament): a setting PenguinSlicer no longer has."), named by
  Orca's own name since the table no longer holds its label, with **Drop this setting**; once
  dropped, "pressure_advance is dropped when you save." with **Keep it**.
- **Edit advanced settings**, and a quiet example: "For example, on Shop H2S with a 0.6 mm High
  Flow nozzle, Strong prints with Orca's 0.24mm Balanced Quality @BBL H2S 0.6 nozzle and these
  changes." It names the first supported printer, or the built-in default's H2S.
- The catalog filament's word, as on the filament's section.
- **Remove this profile**, off for the filament's only profile ("PETG needs at least one
  profile."), asking "Remove Light from PETG? Parts set to print with it change to Structural,
  the first profile of PETG."

A built-in default profile's settings beyond the table, which PenguinSlicer ships and its slice
service checks, are listed under "Also set by" and never marked; on a profile the Onshape group
added, each such setting is marked to drop.

**A profile's advanced settings** open in the area itself, titled "Advanced settings" with the
line "Profile Strong of PETG" and the back button "‹ Strong". The tabs Print settings and
Filament each count their changes; the tabs' sections stand in the list's place from 480 px and
in the band's menu below it, each with its count. "Based on Orca's print settings for this
profile's layers on the printer and nozzle chosen." and "Based on Generic PETG." say what the
values shown are: Orca's, for the plate's printer type and nozzle, else the built-in default's
H2S with its 0.6 mm High Flow nozzle. A setting that differs by flow has a field for Standard
and one for High Flow, and emptying one takes that flow's value away. Layer height and the line
widths show Orca's value and cannot be changed, since they follow the nozzle and the Layers. A
typed value is kept even where it equals Orca's, since Orca's value differs from one printer
type to another; Reset takes it away. A figure past its bound is refused in its row ("Nozzle
temperature must be at most 350, not 2400."), and one that is not a figure says what it must
be. The back button keeps what was changed: the profile's screen then reads "Changes not saved",
and its one Save writes everything.

**Add a profile** is a task: "A new profile of PETG", Name, What it is for and **Start from**,
one of the filament's profiles, the first chosen: "The new profile starts with the layers and
changes of Structural. Change them on its screen." **Add profile** saves it in one save and
opens it.

### The History

Built in stage 3 on Sun 2026-12-20, from [the history](../docs/specs/2026-12-15-editing-a-groups-configuration-design.md#the-history);
shipped Sun 2026-12-20. The section lists every kept change, newest first, each "Alex Chen · 4:32 pm"
(the day before the time on another day; PenguinSlicer's own changes by their date alone) with
its lines as sentences: "Added the profile Strong of PETG.", "Added the printer Bench H2S to
the printer connector Shop.", "And 3 more changes.", a change the page cannot name reading
"Changed <section>."; with none, "No changes yet."

- **Download** on every entry saves the configuration as it was after that change, as a file
  named for the Onshape group and the day, then says "Saved penguinslicer-…-2026-12-15.json to
  this computer." under the entry.
- **Put back** stands on every save's entry but the newest, and never on PenguinSlicer's or a
  printer's. It asks in place, under the entry: "Put back this configuration's changes as they
  were after Alex Chen's save of Tue Dec 15, 4:32 pm? Put back undoes later changes. The History
  keeps them.", with "PenguinSlicer's own changes since then stay." when PenguinSlicer's own
  configuration has moved since. When another user saved meanwhile, the question comes again
  under "Alex Chen saved a change at 4:32 pm, after you opened the History."
- **Put back from a file**, at the top, opens the browser's file chooser. A file is read only up
  to 300 kB. One that is not a PenguinSlicer configuration is refused before anything is sent
  ("penguinslicer-backup.json is not a PenguinSlicer configuration, so nothing was put back."),
  and one the browser cannot read says "PenguinSlicer could not read <file>, so nothing was put
  back." with "Choose the file again. If it still cannot be read, open PenguinSlicer in a browser
  tab and put the file back from there." A file that can be read is checked by the front server
  first, then asked about: "penguinslicer-…json holds the configuration of 6238 (Popcorn
  Penguins) after Alex Chen's change of Tue Dec 15, 4:32 pm: the filaments PETG and PLA, with 5
  profiles." with Put back, or, for a file of another Onshape group, "Replace the filaments and
  profiles of 6238 (Popcorn Penguins) with those in this file? Printers stay as they are. The
  History keeps what is replaced." with Replace. A file holding a value PenguinSlicer does not
  accept says so, naming the file.

Every Put back is a save: a green line in the History's words, the page taking the configuration
at once, and the area basing the next save in any section on it. Whether the file chooser opens
inside Onshape's panel cannot be tried here; each press writes one line to the server's log
saying how it ended (a file, a chooser closed with none, or no answer before the user left),
the file's size and whether it could be read, never its name or contents, so the first use
inside the panel shows it. A user whose chooser does not open there puts the file back from
PenguinSlicer in a browser tab.

### Claude

Built on Sat 2027-01-02 from [the design of Claude printing](../docs/specs/2027-01-01-claude-prints-design.md),
against stand-ins, and not yet shipped. The last item of the configuration area, under a thin line, is there only
for a user who has been let in. It is the user's own, whichever configuration the bar names, so its requests
name none.

- **Add to Claude** opens Claude's own page for adding PenguinSlicer in a new tab, with the name and the address
  filled in.
- **The address for Claude** with Copy, and a link to the documentation page that says how to connect.
- **Show a connection code** shows the code with the time it is good until, and a Copy that takes the whole
  sentence the user gives Claude. While it is good the screen asks every two
  seconds whether Claude has connected; then the code goes and a green line says so. When its time is over the screen
  says that instead of leaving a code that no longer works. A code shown before the screen was opened cannot
  be shown again, since only its hash is kept; the screen says until when it is good.
- **The Claude connections,** each with whether it is Claude or Claude Code, when it was made, and about when it
  was last used. End asks in the row, as removing does elsewhere. One that PenguinSlicer ended by itself says when,
  why and what to do.

**"with Claude" beside a name.** Wherever the wizard says who sent or stopped a print, answered a printer's
warning, a thing done through Claude has "with Claude" after the user's name: in the
printer details, the printer menus and lists, the questions before a stop or a removal, and how a print
ended. The question before a stop names it too, since a user may not remember a print they did not press
Send for.

### The same code on the server

The wizard's decisions also run without a browser, in the **plate engine** beside the front server, when Claude
works on a plate. It opens the plate as the page does, calls the same functions, and gives Claude the page's own
sentences. So a file that decides something must not touch the page's elements: what was mixed has been moved
apart, and a test loads every such file without a browser. A change to a rule or a sentence here reaches Claude
in the same release. Claude alone can give one part settings of its own; the wizard's screens have no place for
them yet.

## Which printer a plate is for

From [which printer a plate starts on](../docs/specs/2026-12-15-several-printers-design-details.md#which-printer-a-plate-starts-on-the-wizard).
Each plate is laid out and sliced for its own **target**, a printer or a printer type, and its
**nozzle chosen**; the configuration's profiles are worked out for that printer type and
nozzle, and the plate's size is that printer type's. Only supported printers are offered. A new
plate starts on the first of these that holds:

1. the **last printer**, the one the user last sent to, while it is still listed. The front server
   keeps it for the user, so it is the same in every document, browser and computer;
2. the first printer that is connected, in the order of the user's configurations and then by name;
3. the first printer, in the same order;
4. the first printer type for download PenguinSlicer still offers, in the same order of
   configurations and then in the configuration's own;
5. the built-in default's printer type, the H2S with its 0.6 mm High Flow nozzle, in Only me.

The configuration in use is that of the target chosen so. When the list of printers is slow to come or
refused, the page goes on without it, so that laying out, slicing and downloading still work.

The nozzle chosen starts as the printer's fitted nozzle when PenguinSlicer slices for it, else
the first of its listed nozzles that PenguinSlicer slices for, else the first nozzle
PenguinSlicer slices for on that printer type. A nozzle chosen this way is only a preselection:
until the user picks a nozzle on the Settings step, it follows the printer. When the printer
first reports its nozzle, or reports another after a swap, the plate takes the nozzle the
printer reports, just as if the report had come before the plate was set up. This matters
when a user opens the page and moves to Settings before the printer has reported: without it,
the plate would keep the smallest nozzle and never be sendable. A nozzle the user picked is never
changed by a report. Choosing another printer on the Settings step preselects again;
choosing another printer on the Send step keeps the nozzle chosen, as below, and from then on
it no longer follows a report. If the parts were already sliced when the preselection moves,
the plate is handled as after any other change of the nozzle chosen: the sliced file made for
the old nozzle is no longer offered for the plate, and the parts are sliced again for the new
one. A plate kept in the
browser from before this rule keeps its nozzle as it is. A plate's target holds while its
printer is listed and supported, or while its printer type is offered and either listed under
For download or the user has no supported printer; so a printer type chosen before
the user had a printer gives way to the first printer once one is added, saying nothing. When
the target was removed, the plate moves to the rule's next and says who removed it. A plate
whose filament does not fit its new printer type moves to the first filament that fits, but
never on the Send step: "PETG-CF cannot be printed on a Bambu Lab A1." and "The parts now use
PETG · Structural." The page never slices a plate with a configuration worked out for the
printer type before: a slice asked for while the new one is being worked out waits for it.

**The build plate** ([the design](../docs/specs/2027-01-01-build-plate-design.md), built Fri 2027-01-01).
Each plate is also for one of the printer's build plates, chosen on the Settings step under Nozzle. It starts on
Textured PEI, or on the one the user last picked for that printer in this browser. The menu lists only those the
printer takes and the filament supports, and a Prusa has no menu. When the one chosen is no longer among
them, Textured PEI is chosen, or the first in the menu, and a message under Profile says which went, why, and what is
chosen, until the next choice. Choosing another makes the sliced plate out of date, as another nozzle does. On
the Send step the build plate the parts were sliced for stays when another printer is chosen; where it
does not fit there, the step says so and offers Change settings. A plate kept from before the menu stays Textured PEI.

## The Parts step

The wizard opens here. The step is the list of parts to print, each with a quantity.

**Adding a part inside Onshape** (phase 4). A prompt above the list says "Click a part in
Onshape.", in a Part Studio and an Assembly alike, since telling the two apart before the
first click would cost a call to Onshape each time the panel opens; it never changes, and
there is no upload area. A click on a part in Onshape adds it with quantity 1; a click on
a part already in the list raises its quantity by one and flashes its row, so a user who
wants four clicks four times. In an Assembly a click on an instance, in Onshape's list or
in its graphics area, adds that instance's part. There is no button that adds every part
of an assembly.

**A repeat click costs nothing.** The page remembers, for each part on the plate that came
from Onshape, what the click that brought it said: the document, the workspace or version,
the element, the configuration, the part, the instance it was clicked in, and the
workspace's state at that moment. A later click that says exactly the same raises that
part's quantity and flashes its row at once, with no request to the front server and no
call to Onshape. Any difference, a change to the part in Onshape included, is a new click,
and the part is fetched again. The memory is kept with the plate in the browser's storage,
so it outlives a reload; a plate kept before the page had the memory still opens, and its
parts are fetched again at their next click. That the workspace's state changes whenever
the part changes is believed, not seen: if it were wrong, a changed part would keep its
old shape on a repeat click, and removing it and clicking it again mends that.

The moment a click is heard the list shows a row, "Arriving from Onshape…", with no name
and no picture yet, while the part's file is fetched from Onshape; then the row becomes
the part's, or merges into the row of the part already listed. Clicks are fetched one at
a time, in the order made. That arriving row is kept in the page only, never in the
browser's storage, since nothing yet identifies the part; a reload while it arrives loses
only that row. It counts among the parts still arriving, so the Preview step waits for
it as it waits for an upload. A click that cannot become a part removes its row and says
why in a notification, in the Onshape integration's words: what was clicked and what to
do, such as "Only a solid part can be printed. Click a solid part in Onshape." When
Onshape does not answer, the page asks again by itself, as
it does for any request, and the arriving row says "Taking longer than usual; still
trying…" from the first failure, as a part being uploaded does; but since each try costs
calls to Onshape, a click is tried at most three times. When the three tries are spent the
row goes and a notification, in the Onshape integration's words, names the part when its
name is known and says that Onshape did not answer and to click the part again later
("Onshape did not answer about Shooter Hood Rib, so it was not added." with "Click the
part again later."). When Onshape asks PenguinSlicer to wait, the page waits as long as
Onshape says and then asks again by itself. The panel line says so from the start, counting
down a wait of up to a minute ("Onshape asked PenguinSlicer to wait. PenguinSlicer asks again in
12 s.") and naming the time of a longer one ("PenguinSlicer asks again by itself at 3:45 pm.").
When Onshape takes too long for one part, the page says so and does
not ask again by itself.

**The sign-in is checked when the panel opens.** The page asks Onshape's page for a click
only once its first question, who the user is, has been answered; that question has the
front server renew the user's sign-in with Onshape when its hour is ending. When the
sign-in cannot be renewed, the page shows Connect at once, in place of the step, and asks
Onshape for nothing until Connect has been used, so that no click is lost to a sign-in
that no longer works.

A panel opened without a document, which Onshape is not believed to do, still opens, and
the Parts step says "PenguinSlicer was opened without a document." with "Close this panel
and open it from a Part Studio or an Assembly in Onshape."

**Adding a part outside Onshape** (phase 2). An upload area takes STL files, dropped or
chosen, and binary STL only: an STL file can be written as text or as binary, and no
other kind of file, a text STL and a 3MF included, is taken. An STL file carries no
units, so a switch beside the upload area says how the next files are read: "Read STL
files in: inches / millimetres". It starts at the configuration's value, which is
millimetres in the built-in default, since most STL files are written in millimetres, and
the user's choice is kept in the browser's storage: a user who once chose keeps that
choice, and a part already added keeps the units it was read in. The switch stays: no
screen of the configuration area sets the units, so the switch is where a user says them. A
file read in the wrong units arrives
25.4 times too large or too small. The slice service checks each part with its units
when it is added: a file in millimetres read as inches is usually refused as too large on
this step, and one that passes fails the height or plate checks on the Layout step; a
file in inches read as millimetres arrives small, and when every side is under 5 mm the
slice service warns that it may be a file in inches. A row has no switch of its own: a part read in the wrong units is removed
and added again.

**Remove all parts.** A **Remove all parts** button on this step, under the list while the
plate holds parts, empties the plate: the parts, the layout and the slice go, and the
filament, the profile and the changes stay, since the next plate is usually printed the
same way. It asks first, in a confirmation in the same words: "Remove all parts?", with
**Cancel**, first and focused, and **Remove all**. Neither the button nor the confirmation
says "plate", a word the panel does not use broadly for the user's work. A
plate that is printing goes on printing; it is then shown as a print, in the
printer-status icon and the printer details, and no longer as this tab's plate. No count
of plates is kept or shown.

**A row** shows the part's picture, name, size in its own units, quantity and a remove
button. There is no refresh button on a row: a part changed in Onshape is removed and
clicked again. While a part is arriving its row shows a thin progress bar and "Arriving
from Onshape…" (or "Uploading…"). The bar shows that something is happening and promises
no duration: how long Onshape takes to export a part is unknown until phase 4. A part
still arriving never holds Next. If it arrives
after the user has moved on, it joins the plate on the Layout step, at once if the user is
there and otherwise the next time that step is shown, and a notification on the Settings or
Send step says so ("Gusset Plate arrived after you left the Parts step. It joins the
plate when you go back to the Layout step."). The Preview step never slices a plate whose
parts are still arriving: it waits for them, its slicing card saying "Waiting for your parts
to arrive", and they join the plate there at once, so that the sliced file holds every part
the user added.

Under the list one line counts what the plate holds, and how many parts are still
arriving. The step is one column at every width: the upload area, the list of parts and
the line under it are at most 480 px wide and held at the left, so on a wide panel a row
stays short and its quantity stays near its name.

**What holds the user on this step** is said at its top, under the title "Parts", in red
messages of one style: too many instances, and a part not added because the plate already
uses 25 different parts ([The limits on a plate](#the-limits-on-a-plate)). They are not
under the list, where a long list would push them out of sight.

**What the layout remembers when the parts change.** Removing a part forgets, at once and
whatever step the user is on, everything the Layout step held about its instances: where
each stood, how it was laid down and how it was turned. The same part added again arrives
as a part never seen before, lying its best way. Emptying the plate does the same for every
part. Changing a quantity keeps the existing instances where they are and as they lie, the
new ones joining beside them; adding a different part keeps every instance already on the
plate where it is and as it lies.

### A part that cannot be used

Each part is checked by the slice service the moment it is added, before anything is laid
out, so a part that cannot be sliced is found on this step and not after a layout has been
made around it. A part that cannot be used is a notification that names it, and it is not
added; the list never holds a broken row. The notification's sentences are those of the
component that refused the part
([Who writes the sentences of a failure](#who-writes-the-sentences-of-a-failure)); the
wizard adds "Your other parts are fine." only while the list holds other parts. A second
failure of the same part replaces its notification.

| What happened | Whose sentences | The notification says | Then |
|---|---|---|---|
| Onshape cannot export the part (phase 4) | The Onshape integration's | That Onshape could not export the part, so it was not added ("Onshape could not export Shooter Hood Rib, so it was not added."), and what to check in Onshape: that it is one closed solid, not a surface and not several bodies, and that the Part Studio rebuilds with no red features | Next stays as it was. There is no Try again: the part is broken until it is mended in Onshape |
| The file cannot be read as a part: it is empty, cut off or padded, or is not an STL at all (a picture, a zip or a 3MF saved under that name) | The slice service's | That the file could not be read as a part, naming it, and to export it again | The same |
| The file is a text STL | The slice service's | That a binary STL is needed, naming the file: an STL file can be written as text or as binary, and the slice service reads only the binary kind, whose length it can check exactly. The remedy is to export the part again as a binary STL | The same |
| The slice service's check refuses the part: too small or flat, nothing to print, or too large for the printer | The slice service's | Which part and what is wrong with it. For an uploaded file read in inches and refused as too large, the notification is followed by the wizard's own reminder of how the file was read ("STL files are being read in inches."), since a file in millimetres read as inches is the likeliest cause, and the switch is beside the upload area. A file read in millimetres and refused as too large has no reminder: a file in inches read as millimetres is too small, never too large | The same |
| The part is over the size limit | The wizard's, since the page checks before sending | See [The limits on a plate](#the-limits-on-a-plate) | The same |
| The browser cannot read the chosen file at all: it was moved, deleted or locked after it was chosen | The wizard's, since nothing was sent | That the file could not be read, naming it as it was chosen, so it was not added, and to check that the file is still there and add it again. The other files dropped or chosen with it are added as usual | The same |

A part the slice service copes with but warns about is added, and the warning stays on its
row, in amber, without holding Next. The warning's sentences are the slice service's. The
commonest is a part that is not watertight, for which the slice service writes, for
example: "Gusset Plate has holes in its surface (14 open edges, 2 separate pieces); if the
slice fails or looks wrong, repair it in CAD." Another is a part with every side under 5 mm,
which the slice service warns may be a file in inches read as millimetres.

The page also reads each file itself, to draw it. A file the page cannot read is, in
almost every case, one the slice service refuses, and the slice service's notification is
the one shown. If the slice service accepts a part that the page cannot draw, that is a
defect in the wizard. The part is not added, the wizard's own notification says "PenguinSlicer
could not read this part's shape and did not add it.", with the remedy "Export the part again
as a binary STL and add it again.", and the failure reaches the server's log
([What the wizard reports about itself](#what-the-wizard-reports-about-itself)).

A part whose upload gets no answer is not refused. Its row stays, because the part is
already in the browser's storage, and the page retries as
[When the server is slow](#when-the-server-is-slow-or-cannot-be-reached) describes: the row
says "Taking longer than usual; still trying…" after 4 seconds, and if the retries stop
after 300 seconds the row keeps the part and shares the panel line's Try again.

### The limits on a plate

Three limits bound a plate, and the Parts step is where a user meets each. All three are
the slice service's limits. The page checks each one itself before sending anything, so
these sentences are the wizard's; should the slice service refuse all the same, its own
sentence is shown.

| Limit | What it protects | What the user sees |
|---|---|---|
| A part is at most 7.5 MB, and at most 157,284 triangles, the most a binary STL holds in 7.5 MB | The slice service's memory and time for one part, and the size of one upload | A notification, and the part is not added: "bracket.stl is 9.1 MB. PenguinSlicer takes parts up to 7.5 MB, so it was not added. Export it again from your CAD program at a coarser resolution." The page checks the file's size before it even reads the file, so nothing is read or sent. A megabyte here, as everywhere on the panel, is 1,048,576 bytes ([Sizes](#sizes)) |
| A plate uses at most 25 different parts | The slice service's disk, which no one plate may fill | The twenty-sixth is not added, and a red message at the top of the step says "Up to 25 different parts can be printed together, so Gusset Plate was not added. Remove a part to make room, or print it later." It closes with ×, and goes by itself when a part is removed, when all parts are removed or when the user leaves the step. Raising the quantity of a part already in the list still works |
| A plate holds at most 150 instances | The slice service's limit on placements | One part's quantity cannot be typed or clicked past 150. When the parts together pass it, those still arriving counted, a red message at the top of the step says "163 instances are too many to print together. Up to 150 can be printed together. Lower some quantities and print the rest later.", and Next is off. It has no ×: it goes when the quantities come back within the limit |

The two sentences speak of what can be printed together, not of "a plate" or "a new plate":
the panel does not use "plate" broadly for the user's work, though a few sentences still
say it, such as the count under the list ("8 parts, 16 instances on one plate.") and "This
plate is too large to slice." A click on a later step's tab past the
limit is held, and the panel line says "Parts first: up to 150 instances can be printed
together."

For a part picked in Onshape that comes out over 7.5 MB, the notification names the part
and says it is too detailed to slice here. Whether the Onshape integration then exports it
again more coarsely by itself is for phase 4's design.

## The Settings step

The step is for the common case, which must stay short: most prints use one filament and
one of a few profiles. It has Printer, Nozzle, Build plate, Filament and Profile, four quick changes and one
button.

**Filament and Profile.** The Filament menu offers the configuration's filaments by name,
in alphabetical order with capitals and small letters counted alike, as every list of
filaments is; a filament has no colour, so two filaments of one material are told apart by
their names. The Profile menu offers the chosen filament's own profiles,
under the group's own names (the built-in default's PETG offers "Structural", "Pulley",
"Mount" and "Draft");
Orca's own profile names are not names a group would choose and say nothing of what a
profile is for. A profile's purpose is its option's tooltip, not a line under the menu.
Picking another filament picks that filament's first profile. A new plate starts on PETG ·
Structural while the configuration offers it, whatever its place in the list: listing the
filaments by name puts G-Flex PETG first, and the start did not move with it. If PETG or its
Structural profile is gone, or cannot be printed on the printer, the start is PETG's first
profile that can, or else the first filament by name that can.

**Printer, Nozzle, Build plate and Filament.** The five fields come in the order Printer, Nozzle, Build plate,
Filament, Profile, since the filaments and profiles on offer follow the printer.
All but Profile are menus of rows, each row with a line under its name; Profile
stays a plain dropdown menu.

<a id="the-printer-menu"></a>

- **Printer** lists every supported printer of the user's, by name, each with its state and the
  nozzle it reports: "Free · 0.6 mm High Flow nozzle", "Printing, 42% · 0.4 mm standard nozzle", "Not
  connected". A user with several configurations sees each one's name as a heading over its
  printers; with one there is no such heading. The printer types for download follow: with one
  configuration under the heading "For download", with several under the heading of the
  configuration that lists them, after its printers, each with the line "For download". With one printer and
  nothing for download the field is a plain line. With no
  supported printer the field is called **Printer type** and lists every printer type
  PenguinSlicer slices for, under "For a download. You have no printer yet." or
  "For a download. PenguinSlicer cannot send to your printers yet." No printer
  is greyed for the filament chosen, since the filament follows the printer. Choosing one sets the
  plate's target and its usual nozzle ([Which printer a plate is for](#which-printer-a-plate-is-for)),
  and with them the configuration in use ([The configuration in use](#the-configuration-in-use)).
- **Nozzle** lists the printer's nozzles, the fitted one marked "on Shop H2S now" (green) or
  "last reported by Shop H2S" (grey, not connected), with "Shop H2S has not reported its nozzle
  yet." when it has not; for a printer type, the sizes and flows PenguinSlicer slices for.
- **Filament** greys a filament that cannot be printed on the printer type and nozzle, "Not for
  this printer", and one the catalog has lost, "Can no longer be sliced". If none fits, "None
  of the filaments in this configuration fits Shop H2S. Add one with Add a filament in the
  configuration." and Next is off.
- **A quiet grey line under Profile** names the Orca print settings taken, "Print settings:
  Orca's 0.24mm Balanced Quality @BBL H2S 0.6 nozzle, with Structural's changes.", and says when Orca has
  nothing thinner or thicker for the nozzle's size ("Orca has nothing thinner for a 0.2 mm
  nozzle. Thin prints as Medium here.").
- **A profile the printer type cannot take.** While the step shows, the page asks the slice
  service to check the profile's changes for the printer type and nozzle chosen; a value past
  the printer's limit is one amber line, "Structural sets Outer wall acceleration to 20000
  mm/s². A Bambu Lab A1 takes at most 12000 mm/s². Choose another nozzle or profile.", and Next
  is off until another printer, nozzle or profile is chosen; a click on a later tab is held
  with "Settings first: …". If the check cannot be made, Next stays on, since the slice's own
  check still stands behind it.
- The page writes a line to the log when the catalog has lost a filament or printer type the
  configuration names, and when a supported printer's fitted nozzle is one PenguinSlicer cannot
  slice for, each once.

**One column.** The step's fields are one column at every width, each below the one before:
Filament, Printer, Nozzle, Profile, then the quick changes. The column is at most 480 px wide and held at
the left, so on a wide panel a menu never stretches far from its name. Each menu draws its
own chevron, 12 px in from its right edge, with room between the chevron and the edge; the menus
of rows draw the later mockup's larger one ([the differences](#the-configuration-area-and-the-printers-against-the-later-mockup)). In
a high-contrast mode, where the page is drawn in the system's colours, each menu shows the
browser's own chevron instead, drawn in those colours.

**The quick changes** are four menus for the settings most often changed for one print:
Infill, Walls, Supports and Bed adhesion. A quick change is a change like any other: it and
advanced settings edit one shared set of changes. Infill offers 10, 15, 20, 30, 40, 50, 90
and 100 percent, and Walls 2, 3, 4, 5 and 6: the owner's lists, which add the common 20 and
50 percent and five walls. Orca offers no list for either, any percentage or any number of
walls being typed, and its own profiles for the printer use 15 percent and 2 or 4 walls.
Supports offers Off, and On, which is tree supports placed automatically; Bed adhesion Auto,
Brim, Raft and Off. Every profile of the built-in default has supports on, so with it the
Supports menu starts at On, and Off is a change. Each menu shows the value the plate will be sliced with: the
user's change when there is one, and otherwise the profile's own value, which is not marked
as a default. A menu set to the profile's own value is no change. When the profile's value,
or a change made in advanced settings, is not one of a menu's values, the menu shows that
value as one more entry at its top, in advanced settings' words ("35 %", "Mouse ear"),
chosen; the profile's entry stays while it is the profile's value. That is the
recommendation of an item the owner has still to confirm
([A quick change whose value is not on its menu](#a-quick-change-whose-value-is-not-on-its-menu)).
A quick change's tooltip names its setting in advanced settings ("Sparse infill density in
advanced settings").

**Bed adhesion** is what is printed on the plate round or under a part to hold it. Auto, the
built-in default's, lets Orca decide whether a part gets a **brim**, a flat rim round its first
layer; Brim always draws one; Raft puts a **raft**, a few printed layers, under every instance;
Off draws neither. A plate never has both, because Orca draws no brim beside a raft. Raft writes
three layers, the gap between the raft and the part that the profile has between a support and
the part, and, for the 0.8 mm nozzles, the support tip Orca needs before it accepts a raft; each
is a change like any other, listed and undone like any other. The gap and the tip follow the
nozzle, the profile and the other settings for as long as Raft is chosen, in a plate opened again
too, so what is sliced always fits the nozzle. A value of these that the user or the profile has
set stays theirs, and leaving Raft takes back only what Raft set. A profile that carries a raft
shows Raft, and another entry then takes the raft away. A raft lifts the part, so the Layout step
lets a part stand that much less tall, and asks for 8 mm between instances where 5 mm would do
without it; with supports on, 12 mm holds as before
([the design](../docs/specs/2026-12-23-bed-adhesion-design.md)).

**Changing the filament or the profile clears every change,** because a change is a
departure from one profile and means nothing against another. From the first change until
they are cleared, one line under the Profile menu warns of it: "⚠ Changing the filament or
the profile clears your 2 changes." Nothing is said after they are cleared.

**The Advanced settings button** stands alone under the quick changes while nothing is
changed. Once a setting is changed, the **changes box** takes its place: a yellow box
headed "2 settings changed from Structural", one line for each change, and the Advanced
settings button. Each line is a link that opens advanced settings at that setting, with its
section and setting group open, the setting scrolled into sight and flashed; its tooltip
says so ("Open advanced settings at Brim type"). The box has no "Reset all"; that lives in
advanced settings.

<a id="advanced-mode"></a>

### Advanced settings

Advanced settings is the view that keeps every slicing setting a user may change
reachable. It fills the panel. It offers every setting of Orca's that is a parameter with a
value (a choice from a list or a number): 334 of the pinned Orca's 355 process settings,
all but the programmatic ones, those Orca itself does not offer, and those PenguinSlicer
does not offer. Settings that run a program, name a file on the slice service's machine or
hold custom G-code are not shown, and the slice service refuses them, since they would let
a user run something on that machine. Four settings that hold a piece of text are not
offered either, and nothing is shown for them: the profile's notes, extra solid infill
layers (Orca's label is "Insert solid layers") and the two infill rotation templates. Each holds text in a form of Orca's own (a list of
layers, a template of angles) that no check here can read, and no profile of the catalog
gives them a value; the owner left them out on Wed 2026-12-02. The slice service refuses a
plate that sets one of them, as it refuses the others not offered.

Advanced settings shows Orca's own labels, groups and explanations for its settings, so that
a user who knows Orca finds each setting where Orca has it and anything written about
Orca's settings applies here. The table of settings (each one's label, group,
explanation, kind, range and choices) is taken from Orca's source each time an Orca
version is integrated, never written by hand. The slice service supplies it, since the
slice service alone holds Orca's profiles and settings for the Orca version it runs,
and the front server passes it to the wizard, which asks for it when the page opens,
since the Layout step takes the plate's size and height from it
([the front server's guide](../front/README.md#the-list-of-settings-and-the-profile-catalogs-names)).
A profile's own values, which the plate summary, the changes box and advanced settings show
beside a change, are the settings the profile sets itself, and for every other setting those
of the Orca print settings its Layers name for the printer, which the slice service gives the
page from Orca's catalog when the page works the profiles out for that printer.
So the table changes with the Orca version, and the wizard draws each setting from its
kind and not from a design made by hand for each setting. Which settings count as
programmatic is the slice service's list, and the wizard shows exactly what the slice
service accepts.

**Its header** repeats "PenguinSlicer" with the printer-status icon, then says "Advanced
settings", the profile and how many settings are changed ("Structural, 2 changed"), and
**Reset all**, which asks in a confirmation before putting every setting back. **Back to
Settings** at the bottom is the only way out; Escape does not close advanced settings, so a
stray key cannot throw the user out of a long list.

**The settings are in Orca's sections,** in Orca's order: at the pinned Orca six of them
(Quality, Strength, Speed, Support, Multimaterial, Others) with 39 setting groups between
them; the sections come from the table of settings, so a new Orca version may change them.
Each section's settings are in collapsible **setting groups** such as
Precision. There is no search box, no switch between common and all settings and no
"changed only" filter: the changes box, the change details and the changed counts already
find a changed setting.

| Width | How the sections are shown |
|---|---|
| Below 480 px | An accordion of cards: each section is a bordered card whose heading has a chevron and its changed count ("Strength · 1 changed"); its setting groups are rows inside the card. Each card opens and closes by itself |
| From 480 px | A rail of section names down the left, a changed count on each, with the chosen section's setting groups beside it |

The setting groups are always one column, at most 480 px wide, so a value stays near its
name. One icon button, a double chevron, expands or collapses every setting group of a
section.

**Three levels, told apart at a glance.** The section, the setting group and the setting
look different in kind, not only in size:

- *A section's heading* is a tinted grey band across the full width of its card, in bold
  black with its chevron, so that it reads as the card's title bar. While the user scrolls
  through a long section, its heading stays pinned at the top of the list, so the user
  always sees which section the rows belong to. From 480 px the rail already names the
  chosen section, and the section's name at the top of its column stays pinned in the same
  way. A setting reached with the keyboard is always scrolled clear of the pinned heading,
  never hidden under it.
- *A setting group's heading* is small capitals in the muted grey, semi-bold, with its
  changed count beside it when it has changes ("Precision · 1 changed") and no count of its
  settings. It has no rule under it, and more space above it than below, so that it
  belongs to the rows under it and the gap separates one group from the next. Its chevron
  keeps the mockup's size and colour: a lighter one is harder to read.
- *A setting* is a row: its name, its control and its unit. The rows are not indented
  further under their group, since horizontal room is short, above all at 320 px.

**Everything starts open,** every section and every setting group, the first time advanced
settings is shown, and advanced settings remembers what the user closes for as long as the
page is loaded: across steps, across closing and reopening advanced settings, and as the
panel is dragged across 480 px either way. A reload forgets it, and everything is open
again.

**Each setting's control** comes from its kind: a menu of Orca's choices (a setting that is
on or off is a menu of "Off" and "On", not a box to tick), a number field with Orca's unit
after it, or a text field. A setting that takes either a length or a percentage of one
("0.62" or "110%") is typed as text, since a number field cannot hold the sign. Orca's
explanation of a setting is its name's tooltip. Every value box and menu keeps one right
edge, at every width and whatever its unit, so the controls line up in one column: the unit
after a control has one width, and a unit that may also be a percentage ("mm or %", "mm/s
or %") takes two lines, the unit and then "or %".

**A changed setting** has a tinted background, a bar on its left and a dot after its name.
The line under it gives the profile's value and a link that puts it back: "Profile 0.012
mm · Reset". A value that does not fit its setting, outside its allowed range or not of its
form (a fraction for a whole number, letters for a number, a text too long), is refused
where it is typed, in red under it, with what the setting must be and the value it keeps
("Layer height must be between 0.08 and 0.42 mm. Kept 0.3 mm."): the page's own check of
what the slice service would refuse, so nothing is sent. The refusal stays only while the
value it names is still the setting's value: once Reset all puts the setting at another
value, the refusal goes and the field shows the new value. A change stored
in an earlier load that the table of settings no longer holds, or whose value no longer fits
it, is dropped when the page opens, since the slice service would refuse the plate; one that
fits but is written another way (a percentage without its sign) is written the way the page
writes it.

**By keyboard,** opening advanced settings puts focus on the first section's heading, or on
the setting when a line of the changes box opened it; what advanced settings covers cannot
be reached; and closing it returns focus to the line or button that opened it.

Changes are part of the user's work: they are kept in the browser's storage, in the order
they were made, and come back after a refresh, as does advanced settings itself when it was
open.

**The filament's settings** (built in stage 3 of
[the plan before other Onshape groups](../docs/plans/2026-12-17-before-other-groups-plan.md),
Sun 2026-12-20, from [the profiles design](../docs/specs/2026-12-15-group-profiles-design-details.md#what-a-user-sees-the-wizard)).
Advanced settings has two tabs, **Print settings** and **Filament**, each with its count of
changes ("Filament · 1 changed") and the line of what its values are based on ("Based on 0.24mm
Balanced Quality @BBL H2S 0.6 nozzle", "Based on Generic PETG"); each tab keeps its own open and
closed sections. The Filament tab asks the slice service for the catalog filament's values for
the printer type and nozzle when it first opens, saying "Reading the filament settings…" until
they come; when they cannot be read, the tab alone says so in the service's words and shows no
row, and it asks again at its next opening. A filament setting that a profile or the printer
may set for itself offers that as a choice ("Printer's value", "Its own value") before its
field. Under a nozzle temperature a note says when the value is outside what the filament's
maker recommends ("280 °C is outside the 230 to 260 °C that Generic PETG recommends."), and a
figure past the setting's greatest value is refused as typed ("Nozzle temperature must be at most
350, not 2400."). After the last section, "Also set by Structural" lists what the profile sets
beyond the table. In the changes box a filament setting's line ends with " (filament)" and opens
the Filament tab. Under Profile on the Settings step, a grey line says when the profile sets a
filament setting for one flow only: "Warm sets the nozzle temperature for a High Flow nozzle
only. On a 0.6 mm standard nozzle it prints Generic PETG's." A filament change reaches the slice
as a change of the filament's own settings, sent only when there is one.

**Save as profile**, beside Reset all and off while nothing is changed, opens a dialog above the
tabs: a new profile for the filament, or **Replace** one of its profiles, with Name (40
characters) and What it is for (120), and the lines "It takes Structural's layers, Medium, and
serves every printer and nozzle.", "Filament settings are saved for a High Flow nozzle." when one
of the changes differs by flow, and "Layer height and line widths are not saved. They follow the
nozzle and the layers." when one of them was changed. A name the filament already has is refused
as it is typed. The dialog reads the configuration when it opens; once saved ("Saved Strong for
PETG. Everyone in 6238 (Popcorn Penguins) can now choose it."), the plate moves to the saved
profile with no changes left, and every page of the Onshape group can choose it. When another
user saved meanwhile, the dialog shows the area's conflict sentence with Save again and Leave
without saving; when the filament itself was removed meanwhile, "PETG is no longer in the
configuration, so the profile cannot be saved." and "Your changes stay in advanced settings."

**A profile holding a setting PenguinSlicer no longer has.** Before a plate is sent, a profile
the Onshape group added that holds a setting the table of settings no longer has, or a value its
setting no longer takes, stops the slice at the Preview step, with Back to Settings: "Low fan
holds pressure_advance, a setting PenguinSlicer no longer has." (named by Orca's own name, since
the table holds no label for it) or "Low fan sets Sparse infill pattern to lightning, a value
PenguinSlicer no longer takes.", then "Choose another profile, or drop the setting on Low fan's
screen in the configuration." A built-in default profile is never refused this way: PenguinSlicer
ships it, and the slice service checks it.

## The Layout step

The step is for placing every instance on the plate, lying the way it should print. It is
a 3D view of the plate that the user works in directly: there are no modes and no tools to
pick up. The view fills the panel's width and grows as the panel is widened, square at
narrow widths and 4:3 from 520 px, with no cap on its height. It is drawn at the screen's
own sharpness, and stays so when the browser is zoomed or the window moves to a screen of
another density; the layer preview does the same.

The step does not change the list of parts. There is no duplicate, delete, undo or redo
here, and their usual keys do nothing; how many of a part there are is the Parts step's
business. It has no scale, cut or mirror tools and no settings for one part alone.

### What is on the step

From top to bottom:

- **A toolbar** with two buttons, **Arrange** and **Auto-orient**, and at its right a "?"
  icon that opens the list of gestures in a small panel.
- **The status line,** under the toolbar and above the view: one line whose height never
  changes. Green when every instance fits ("✓ All 16 instances fit the plate.", or the line
  for an empty plate). While anything holds Next it is red, in the style of the Parts step's
  red messages (a red edge at its left, a pale red ground, its words bold and red), and names
  the first thing that holds Next, with "+1 more ↓" when there are others; a click on it
  brings the messages under the view into sight. This is how the Layout step meets the rule
  that what holds the user on a step is said at the top of the step. A sentence longer than
  the line is cut with "…", which happens at the narrowest panel, 320 px, for most problems
  ("3 instances are closer than 5 mm with s…  Fix ↓"); the whole sentence is the line's
  tooltip and the red message under the view, and the line never wraps, so that the view
  never moves.
- **The view,** with view buttons in a corner (Zoom to instances, Whole plate, Top) and,
  at its bottom left, the **pointer line**: one line at 11 px, the one text in the panel
  below the body size, that says what is under the pointer (an instance's name, "Lay it on
  this face: 0.250 in tall", "Drag to turn · Shift: 45° steps").
- **The selection line** under the view: with nothing selected, "90 instances on the
  plate, 10 beside it." An instance the user has dragged wholly off the plate is counted
  in neither, since it is on the plate no longer and the wizard did not put it beside the
  plate; its own message names it. Wholly off means the rectangle around its footprint
  ([The placement rules](#the-placement-rules-and-what-each-problem-says) defines it) is
  clear of the plate, so an instance turned at a slant that sits just past a corner, its
  rectangle still over the plate's corner, is still counted on the plate. With one
  instance selected, its name, the size of its footprint and its height in its part's
  units; with several,
  "5 instances move and turn together". Beside it, one link at
  most: "Lay it the best way" when the selection does not lie its best way, "Put back as
  modelled" when it has been laid down differently from the model, and nothing when it
  lies as modelled and that is its best way.
- **The messages,** under the selection line, as the mockup has them: first, under "Fix
  these 2 before Next:", one red message for each problem, each with the button that fixes
  it, in the same style as the Parts step's red messages; then anything the wizard moved. An
  instance waiting beside the plate that no problem names, such as one laid down on a face
  when no free spot was left for it, holds Next as well and has its own red message ("1
  instance does not fit on the plate."), so a red message always says why Next is held, and
  a click on it selects the instances beside the plate. A message about a move the wizard
  made, and Arrange's "Arranged 16 instances.", goes at the user's first move or turn of an
  instance, and otherwise when the user leaves the Layout step; a problem stays until it is
  fixed. Every sentence on this step is the wizard's own, since everything here happens in
  the browser.
- **One line of plate figures, the sizes only:** "340 × 320 mm, up to 340 mm tall, 12 mm
  apart". It is kept because nothing else on the panel gives the plate's size, the height
  limit or the spacing. The size and height are those of the plate's printer type and nozzle
  in Orca's catalog, the same the slice service slices for. The line names no printer: the
  plate summary's third line names the plate's target.
- **When the plate's printer type changes**, on the Settings step or at the Send step, the
  plate takes the new printer type's size, and every instance moves by the difference
  between the two plates' centres, so the layout keeps its place around the centre; going
  back puts every instance not moved since exactly where it was. If the plate's printer was
  removed before a slice, a grey line under the view says so and names what the parts are now
  laid out for: "Alex Chen removed Shop H2S. The parts are now laid out for Bench H2S."
- **After "Lay out for" at the Send step**, a line under the view says "Laid out for Bench
  X1, chosen on the Send step." with **Go back to Shop H2S**; it stays until the plate is
  sliced, so a slice that fails still offers the way back.

While the user drags or turns, the status line, the colour of the instances and the messages
all change together at every movement, so the words always agree with what the view shows.
The view never moves on the page by itself: nothing above it changes height (the panel line,
when a tab is held or the server is slow, is drawn over the top of the step), and the step
never grows shorter while the user is on it (what the messages give back is kept as empty
room at the end of the step until the user next comes to it), so the browser never pulls the
page down when messages go. The one exception is a change of the panel's width, which changes
the view's own height: then the step takes its new height at once, so a panel made narrower
after being wide (a window brought out of full screen) leaves no empty room where the wide view
was. A part stays where the pointer left it at the end of a drag or a
turn, at any width of the panel.

### Moving, turning and looking

The mouse works as it does in Onshape, and not as in Orca, since Onshape is where the
user's hand has just been: drag an instance to move it; right-drag to look around; Shift-drag, middle-drag or Ctrl
with a right-drag to slide the view; scroll to zoom. A left-drag on empty plate also looks
around. Shift-click or Ctrl-click adds an instance to the selection, and dragging one of a
selection moves them all. F zooms to the instances, Ctrl+1 looks from above, Ctrl+A
selects every instance and Escape clears the selection. Those four keys are the
mockup's, and no keyboard support is designed for this step beyond them: an instance is
moved, turned and laid down with a pointer ([Accessibility](#accessibility)).

**Looking around turns the view about what the user looks at,** in this view and in the
Preview step's layer preview alike, as Onshape does. When a drag that looks around begins
over a part, the sliced model or the plate, the view turns about that very point, and the
point stays still on the screen through the whole drag; nothing jumps when the drag begins.
A drag that begins over nothing turns about the surface at the centre of the view, or, when
there is none there either, about the centre of what is on the plate. The point is chosen
once, when the drag begins, so the frame rate while turning is not affected. Zooming and
sliding the view are unaffected, and since every turn chooses its point afresh, no mix of
zooms, slides and turns can leave the view turning about a point floating in empty space.
In the layer preview the sliced model is found by the box round each part, cut at the layer
shown, rather than by its many thousands of toolpaths, which keeps the choice instant on the
largest plates; the point may then lie a little in front of a part that is not box-shaped.

**The rotation handle** is a round handle beside the selection that turns it about the
vertical. The user turns the part itself, never a box drawn round it. The handle is
attached to the part: it sits just outside the part's own outline, at a spot fixed to the
part, and turns with it, so after a turn it is exactly where the pointer left it. The part
turns about a steady point of its own, the centre of the smallest box that holds it as it
lies, which no turn moves, so
several small turns end exactly as one large turn would. The part turns through the angle
the pointer sweeps round that point, a whole degree at a time. With several instances
selected, the group has one centre, the middle of their own centres, and they turn round it
together like one rigid piece.

**The selection's colour.** Every selected instance is drawn in one strong blue, the blue of
the rotation handle, whatever its part, so that it stands out at a glance among the others,
which keep their parts' own pale colours, with one instance selected or many. It is lit and
shaded like the rest, so its shape still reads. No part is given a colour near that blue. An
instance that breaks a placement rule is red; one that breaks a rule while it is selected is
a darker red, so that it reads as both, and its outline and handle say that it is selected.
Colour is never the only sign: the selection is also marked by a dashed line along each
selected instance's outline, which turns with it and never reshapes itself when the pointer
is let go, and by the handle. When the selection is cleared every instance takes its part's
colour again. The colours are the same on a heavy plate whose parts are drawn as coarse
copies, and without a graphics card.

Nothing moves by itself. A new selection puts the handle at the back of the selection; once
the face patches described next have appeared, the handle takes, once, a spot that covers
none of them, unless the user has already taken the handle, and after that it moves only
when the selection turns or moves, never while it is being dragged or while the pointer is
on it. Pressing on the view never scrolls the
panel, so the plate never slides out from under the pointer. A small readout beside the
handle shows the instance's orientation on the plate while dragging ("↺ 37°"). Holding
Shift snaps that orientation to multiples of 45°, as CAD programs do, so an instance left
at an odd angle can be squared again. The handle is drawn over everything.

### Laying an instance on a face

Selecting one instance is all it takes: translucent white rounded patches appear on the
faces it could lie on, over the selection's blue, and a click on a patch lays the instance
down on that face. A double-click on a flat face does the same. There is no button for it
and no mode. With two or more instances selected no patches show.

**Every instance of a part lies on the same face.** Parts are usually printed with the same
layer lines in every copy, so that each is as strong as the others, so a click on a patch
lays every instance of that part on that face, not only the one clicked; instances of other
parts are untouched. Holding Alt (Option on a Mac keyboard) while clicking lays only the
instance clicked. Alt counts as held if it is down when the mouse button is let go: let go of
Alt before the button and every instance changes. The pointer line says so over a patch of a part with several instances:
"Lay all 4 on this face: 0.250 in tall · Alt-click: only this one" ("Lay both" for two), and
the list of gestures behind "?" says it too. The wizard names its keys the same way on every
computer. A double-click on a flat face follows the same rule, and so does the selection
line's link ("Put back as modelled", "Lay it the best way"), whose tooltip says "Every
instance of this part. Alt-click: only the selected ones." when the part has instances
outside the selection.

Each other instance of the part is laid down where it stands: about its own centre, keeping
its own turn about the vertical, exactly as the instance clicked is laid. Nothing else
happens to it. It is not moved, and nothing is arranged: if it is then too close to another
instance, across the plate's edge or too tall, it turns red with the usual message and its
button, such as Arrange, as any instance breaking a rule does. The placement check runs once
the whole change is made, and the change is one change: the browser keeps the plate once
with every new lay, and a plate already sliced counts as changed, its sliced file out of
date, exactly as after laying one instance. An instance of the part waiting beside the plate
is laid the new way and waits there still, turned to fit the plate if it is now too long for
it as it was turned, so that the next Arrange places it lying the new way; it is never put
on the plate by itself. The instance clicked follows the rule below.

New instances of the part, added later by raising its quantity on the Parts step, arrive with
the same face down as the instances of that part already on the plate, when those all have the
same face down; where they stand and their turn about the vertical are those of any arriving
instance. When the part's instances lie on different faces (one was laid alone with Alt), the
new ones lie the part's best way
([Parts arrive lying their best way](#parts-arrive-lying-their-best-way)), and a click on a patch
of any of them lays them all alike again. A part removed on the Parts step and added again has
no instance left, and arrives lying its best way, as a part never seen before.

Two kinds of patch are offered. **Hull patches** lie on the flat faces of the part's
convex hull, the shape a rubber skin stretched over the part would take, because those
are the only faces a rigid part can rest on; they are Orca's, less those on which the part
would touch the plate only along edges and could be given no first layer. **Bounding-box patches**
lie on a side of the part's bounding box where no hull patch points that way, which is
what lets a pulley be stood on its rim; Orca has none, and they are PenguinSlicer's own. How both are found is in
[Finding the faces a part can lie on](#finding-the-faces-a-part-can-lie-on). Only the
patches in sight are drawn and can be clicked; the face the instance already lies on has
none; a patch brightens under the pointer, and the pointer line says what laying it there
would give ("Lay it on this side: 1.732 in tall").

**Laying an instance down never moves another instance.** If the instance no longer fits
where it stood, it moves to the nearest free spot, turned if need be, and a green message
says so: "L Bracket #1 no longer fitted where it stood, so it was moved to the nearest
free spot." If there is no free spot it waits beside the plate, marked as off the plate,
and an amber message says "L Bracket #1 no longer fits on the plate and waits beside it.
No spot on the plate is free for it lying this way. The other instances stay where you put
them; press Arrange to make room." It waits there already turned to fit the plate if it
is too long for the plate as it lay, so that Arrange, which never turns an instance, can
place it.

### Parts arrive lying their best way

A new part's instances are laid down automatically the way the wizard judges best for
printing, and nothing is said about it. Most parts are modelled the way they sit on a
robot, which is rarely the way they print, so "as modelled" would make nearly every user
lay nearly every part down by hand. **Auto-orient** does the same on request: for every
instance when none is selected, and otherwise for the selected instances and every other
instance of their parts, each part's instances lying that part's best way, so that a part's
instances keep one face down. With Alt held while pressing it, by the pointer or the keyboard,
only the selected instances change; its tooltip says so. Auto-orient arranges the plate in
exactly two cases: with nothing selected, or with Alt held, when the plate then breaks a rule
other than the height; the wizard then says "Arranged the plate again to make room." With a
selection and no Alt it arranges nothing, whether or not other instances of the selected parts
changed: every instance stays where it stands, as after a click on a patch, and any instance
then breaking a rule is red with its message and its button. The Auto-orient button of a
message about an instance too tall works the same way.

### Arrange

**Arrange** places every instance on the plate, in a compact pile about the plate's
middle, at the spacing the settings ask for, and says "Arranged 16 instances." It never
turns an instance, where Orca's arranging may: each keeps the orientation it was given, by lay on face, by the
rotation handle or by the wizard. A user who has turned an instance to 37° on purpose
finds it still at 37° after Arrange.

Arrange and Auto-orient stay two buttons, since one moves and the other turns. But when
Arrange cannot fit everything and laying instances their best way would fit more, its
message offers that as one button: "Arrange placed 12 of 16 instances; 4 instances do not
fit and wait beside the plate. Arrange keeps how each instance lies. With 5 instances laid
the best way, everything would fit. Or lower some quantities and print the rest later.",
with **Lay them the best way: all fit**.

The wizard turns an instance about the vertical only when it has just laid it down itself
and it is then too long for the plate. It is turned a quarter, an eighth or three eighths
of a turn, the first that fits. There are four such moments:

- a part that arrives too long for the plate as it lies, before it is first arranged;
- an instance that Auto-orient lays down and that is then too long;
- an instance that a lay-down leaves beside the plate, which waits turned so that Arrange
  can place it;
- an instance moved to the nearest free spot after a lay-down, which may be turned to fit
  that spot.

A 353 mm rib on a 340 × 320 mm plate fits only on the diagonal, and a user should not
have to discover that.

### The placement rules, and what each problem says

The Layout step applies the slice service's own placement rules, so that a plate the
wizard passes is a plate the slice service accepts. Every instance must sit at least 3 mm
inside the plate's edge, stand no taller than the printer prints, and keep its distance
from every other instance: 12 mm with supports on, 8 mm with supports off and a raft, and 5 mm
with neither. A raft's own height comes off what the printer prints. Every profile of
the built-in default has supports on, so with it the 12 mm applies until the user turns
supports off. Next is off while any rule is broken.

Five Bambu Lab printers, the P1P, P1S, X1, X1 Carbon and X1E, keep the front left corner of
their plate clear, 18 mm wide and 28 mm deep, and Orca refuses a plate with a part there. On
them every instance must also stay 3 mm from that corner, and Arrange leaves it empty.

Two shapes of an instance seen from above, as it lies and is turned, carry these rules. Its
**shadow** is the shape the whole part would cast on the plate in light from straight
overhead, the part's true shape seen from above: every height of it counted, its hollows and
holes kept open. Its **footprint** is the shadow with its hollows filled in: the shape a
rubber band stretched round it would take. A shadow always lies inside its footprint.

The distance is measured between the instances' shadows. So parts can be nested by hand: a
row of L-shaped brackets each tucked into the hollow of the last, or a small part standing in
the hole of a ring, passes as long as what is printed of each stays the spacing from the
others. A shelf that overhangs counts as far as it reaches, though nothing of it touches the
plate, because supports stand under it with supports on, and the figures were measured that
way with the real Orca. The 3 mm margin is measured on the footprint, which reaches the
plate's straight edges exactly where the shadow does.

| Problem | The message | Its button |
|---|---|---|
| Two instances too close | "L Bracket #1 and Gusset Plate #2 are 6.2 mm apart; instances need 12 mm between them with supports on. Drag one away, or press Arrange." | Arrange |
| Many instances too close | One message for all of them: "23 instances are closer than 12 mm with supports on. Press Arrange, or drag them apart." Each stays marked in the view | Arrange |
| An instance across the plate's edge | "Gusset Plate #3 is not fully on the plate: it crosses the left edge. Drag it inward, or press Arrange." | Arrange |
| An instance longer or wider than the plate takes, as it is turned (the user squared it with the rotation handle, say) | "Shooter Hood Rib #1 is 352.7 mm (13.885 in) from left to right as it is turned; the plate takes 334 mm. Press Turn it to fit to turn it and arrange the plate again." Where such an instance still stands on the plate, the message opens with "not fully on the plate" and goes on with the same sentences | **Turn it to fit**, in place of Arrange, since Arrange never turns. It turns the instance as on arrival and arranges again |
| An instance too near the corner the printer keeps clear | "Gusset Plate #3 is too close to the plate's front left corner, which must stay empty on this printer. Drag it away, or press Arrange." | Arrange |
| An instance that reaches that corner wherever it lies, as it is turned | "Gusset Plate #3 does not fit as it is turned: the plate's front left corner must stay empty on this printer. Press Turn it to fit to turn it and arrange the plate again." | Turn it to fit |
| A part that fits the plate at no turn | The same first sentence, then "Lay it down another way." | None |
| An instance too tall | "Shooter Hood Rib #1 stands 352.7 mm (13.885 in) tall; the printer prints up to 340 mm. Lay it down another way, or press Auto-orient." | Auto-orient |

The rules are checked live, while an instance is dragged or turned, not only when it is let
go. The instances a problem names turn red in the view at the very moment the status line at
the top of the step turns red and names it and its message appears under the view, and go
back to their own colour at the moment the rule holds again, still during the drag: the
colour and the words always agree.

An instance that Arrange left beside the plate gets no message of its own; Arrange's
message already counts it. An instance the user drags off the plate is across the plate's
edge, the third row above, even when it ends wholly beside the plate where the wizard puts
those it finds no spot for: only an instance the wizard put there, and the user has not moved
since, waits beside the plate. Turning an instance where it stands with the rotation handle
does not move it. Arrange's message, and a lay-down's, count only the instances still
waiting: when the user drags one of three away, the message counts two, and it goes once
none waits. The exception is an instance too long or too wide for the plate
as it is turned: it has its own message, the row above, and Arrange's message does not
count it. An instance beside the plate that no message accounts for, such as one of a part
that joins a plate with no free spot left, has its own message: "Gusset Plate #3 waits
beside the plate: no spot on the plate is free for it.", with Arrange.

**A page opened again cannot tell who put an instance beside the plate.** The stored plate
keeps where each instance is, not who put it there, so on a page opened again every instance
found wholly to the right of the plate is taken to be waiting beside it, the one the user
dragged there included, and has the message above until the user moves it. A click on a
message selects the instances it names.

**A page opened again checks the stored plate before it says anything fits.** After a refresh,
a sign-in or the page's own reload, the placement check runs on the stored plate as soon as its
parts are read, whichever step the page opens on. Until that check answers, which takes from
under a tenth of a second to about 0.7 s with eight real parts on a machine without a graphics
card, the Layout step says only "Checking the layout…", in grey, with no count of instances and
no message, and Next and the tabs past the step are held, the panel line saying the layout is
being checked. Meanwhile the view draws each stored instance where it was, lying and turned as
it was, as soon as its part is read. Then a plate that broke a rule before the refresh breaks it
after: the same instances red, the same messages, the status line red, and Next and the tabs
past the step still held. So a plate that breaks a rule cannot reach the Preview step by a
refresh. The wait always ends: a plate with no instance is never waited for; a part that can no
longer be read leaves the plate with its instances, and the rest are checked; and if the
geometry cannot answer at all, the step says so in its failure's words, which keep Next held. A
part still being uploaded joins the plate when it arrives, and the others are checked and drawn
meanwhile.

**What holds Next is always the plate as it is now.** A check answered about a plate that has
since changed under it (a part removed, or every part by Remove all parts) is never shown: the
plate is checked again, and a plate left with no instance holds nothing.

**Turning supports on after arranging moves nothing.** The spacing follows the Settings
step, so instances that were 5 mm apart are now too close, and they get the usual message
until the user presses Arrange or drags them. The wizard does not rearrange a plate behind
the user's back.

## The Preview step

The step is for looking at what will actually be printed. Entering it slices the plate;
when the slice is done it shows the result, which the user inspects layer by layer before
sending anything to a printer.

### Slicing

Entering the Preview step submits the plate. While it slices, the step shows the **slicing
card**: a ring gauge with the percentage, the stage in words, the time taken, a bar, the
list of stages with the current one marked, and one line: "Slicing goes on if you step
back; change the plate and it starts again." The stages and the percentage are Orca's own,
passed through; nothing is invented. The card shows no time left and never says a slice is
taking longer than expected: the slice service's estimate of a slice's time is right only to
within about a factor of two on the plates it was fitted to, and five times over on a plate of
100 spacers, so it would call slices late that are running normally, and the user could do
nothing about it anyway. The slice service still sends the estimate and the log keeps it, so
that a better one can be fitted later.

**A slice cannot be cancelled by hand.** The slicing card has no Cancel button, there is
no state of a slice "cancelled by the user", and the front server offers no request to
cancel one. A user who no longer wants the slice steps back and changes the plate, or
simply leaves it to finish. This departs from the mockup, whose slicing card has a Cancel
slice button; it is looked at again only if slices on the hosted service turn out to take
minutes.

**A slice goes on without its page.** Leaving the step, refreshing, losing the network or
closing a laptop lid leaves the slice running in the slice service, and coming back with the same
plate finds it still going or finished. A changed plate (a part moved, a quantity or a
setting changed) starts a new slice, which replaces that plate's own earlier unfinished slice. Coming back
to a plate that is already sliced shows the result without slicing again. Leaving does
not stop the slice because the commonest reason to leave is to look at something and come
back, and a slice thrown away is a wait repeated.

**A sliced file is only ever offered beside the plate it was made from.** Whatever the user
changes on the Parts step, the Settings step or the Layout step (a part added, removed or read
again in other units, a quantity, Remove all parts, the filament, the profile, a quick change, any
advanced setting, Reset all, an instance moved, turned or laid on another face, Auto-orient,
Arrange, Turn it to fit), and whatever the configuration changes when it is read again, the
sliced file of the plate as it was is no longer shown as the result, drawn in the layer
preview, counted on the Send step, downloaded or sent to a printer, and the Send step is held,
until the plate is sliced again. The wizard decides this at each use, by comparing the plate
it would submit now with the plate it submitted, so no path round the steps can reach an old
sliced file: a slice that finishes after the user changed the plate while it ran is not the
plate's, and a change put back makes the old sliced file the plate's again, since its inputs
are once more the user's. When the configuration read again on the Preview step changes the
plate, the step slices it again by itself; on the Send step the page goes back to the Preview
step, which does the same. Every input and every way it changes, each with the test that shows
it, is listed in
[the review of this rule](../docs/orchestration/phase-2-feedback/records/invalidation-review.md).

So a slice ends without a result, other than by failing, for only two reasons a page can
meet: the same plate's later slice replaced it, in which case the page is already
following the later one; or the slice service was asked to stop, in which case the page
submits the plate again by itself.

**While the slice service is stopping,** as at a deploy, it takes no new slice, and the
front server passes that answer to the page at once and keeps nothing back. The slicing
card shows the slice as waiting, with a stage line that says the slicer is restarting,
and the page submits the plate again by itself until the replacement accepts it, for up
to 300 seconds. This is not the message that the server is being slow, since the front
server answered; only past the 300 seconds does the panel line say that the server
could not be reached
([When the server is slow](#when-the-server-is-slow-or-cannot-be-reached)).

| State of the slicing card | What the user sees |
|---|---|
| Waiting behind other slices | The ring is empty and the stage line reads "Waiting for the slicer: 2 slices ahead of yours." (or "1 slice ahead of yours."), updated as the number falls. The time waited counts up |
| Waiting for parts still arriving | The ring is empty and the stage line reads "Waiting for your parts to arrive". The time waited counts up. Nothing is submitted until every part the user added has arrived |
| Waiting while the slice service is stopping | The ring is empty and the stage line says that the slicer is restarting. The time waited counts up. The page submits the plate again by itself, for up to 300 seconds |
| Slicing | The ring, the percentage, the stage and the time taken, as above |
| The front server cannot be reached | The figures stop, and beside the time taken, in amber, "no news since 0:41". For a page that is only following progress this state begins when its progress stream counts as failed ([When the server is slow](#when-the-server-is-slow-or-cannot-be-reached)) |
| Reconnected | One line on the card: "Reconnected at 1:05. The slice kept running; the progress below is up to date." |
| The slice service restarted | The ring and the stages go back to the start, and one line on the card says "This slice began again from the start.", which says nothing of what happened inside the service. The page has sent the parts and the plate again by itself; the user did nothing. The same holds for a slice that was still waiting when the slice service was asked to stop for a deploy: the slice service ends it, saying why, and the page submits it again by itself. That plate had never begun, so its card says only that it waits for the slicer, without the line that it began again; nor does a page that was closed and opened again and comes back to a slice the front server no longer knows say it, since it cannot tell whether that slice had begun. Each page submits again on its own, so the new slice service takes the plates in the order they come back, not the order they were first accepted: a slice that was running may then wait behind one that was waiting, and its card says so as for any wait |

**Everyone shares the slice service's places.** The slice service runs one slice at a
time and lets four more wait; both figures are the slice service's, fixed as built and
settings of the slice service from phase 3. There is no
limit on slices for each user: a user with several tabs, each with its own plate, may
have a slice of each running or waiting, and one tab's slice never stops another's. What
the wizard relies on is that the slice service replaces an unfinished slice only by a
later slice of the same plate, for which the page marks each plate's submissions as that
plate's ([the slice service's guide](../slice/README.md#run-one-slice-at-a-time-and-let-a-few-wait)).

**A plate submitted twice starts one slice.** The page retries a submission whose answer
it did not receive, and the repeat must not replace the slice its own first attempt
started. So the page makes a value for each submission and sends it again with a
repeat; a repeat that carries the same value is answered with the first attempt's slice
([the front server's guide](../front/README.md#a-plate-configuration-submitted-twice)).

**No room to wait.** When a sixth slice arrives it is refused, and the step shows an
amber message in place of the slicing card, with the slice service's sentence ("The slicer is busy with other
plates."), the wizard's own line "Your plate is unchanged.", and **Slice again**. The
page does not try again by itself, since a silent queue outside the slice service's own
would hide how busy it is from the person waiting. The message is amber and not red
because nothing is wrong with the plate.

### When a slice fails

A failed slice is a red message in place of the slicing card: one sentence of what
happened and one of what to do, with its buttons. The failure is the slice service's, so
both sentences are the slice service's and the wizard shows them as they are
([Who writes the sentences of a failure](#who-writes-the-sentences-of-a-failure)). The
wizard's part is the buttons: the one for the single action the error report names, when
it names one; **Slice again** when the report says the same plate may succeed unchanged;
and its own Back to Layout or Back to Parts, whichever step holds the remedy. A failure of
the service reads "Something went wrong inside PenguinSlicer." and "Tell PenguinSlicer
developers what you were doing when it happened.", with **Slice again** when the same plate may
succeed sent again and no button otherwise, and no Details. Two
failures carry folded Details, the two about a gap with nothing under it: a part with
empty layers while supports are off, and the same finding with supports already on, which
is a fault in the part's mesh
([Orca's own sentence under Details](#orcas-own-sentence-under-details)).

| Failure | What the slice service's sentences say | The wizard's buttons |
|---|---|---|
| The plate is not acceptable to the slice service, although the Layout step passed it | Which instance is off the plate or too tall, or which two instances are closer than the spacing. This is a disagreement between the wizard's placement check and the slice service's, and so a defect in one of them | Back to Layout |
| A part has a gap with nothing under it (empty layers) | Which instance, and between which heights above the plate nothing would be printed; with supports off, to turn supports on, which is the single action; with supports already on, that the part itself must be repaired in CAD and added again. An example of the kind: "Gusset Plate #2 has empty layers at about 12.4 mm above the plate." Details, in both cases: where to look on the part, and Orca's own sentence with the heights | With supports off: **Turn on Supports and slice again**; Back to Layout. With supports on: Back to Parts |
| A profile or setting is not accepted by the slice service | To choose from the lists. The page offers only what the configuration and the list of settings hold, so this is a configuration that names a profile the slice service does not have, or a disagreement between the wizard's list of settings and the slice service's | Back to Settings |
| A plate the slice service cannot read as sent, or profiles it cannot read | The service's words: the page made the plate, so nothing the user changes mends it | **Slice again** when the same plate may succeed, otherwise none |
| Two instances' paths would meet | Which two, and that supports are the likely cause when they are on; to spread them out, turn supports off, or remove some and print them later | Back to Layout |
| An instance touches the plate only along an edge or at a point, so it has no first layer | Which instance; to lay the part on one of its own flat faces, or to turn Supports on and set Bed adhesion to Raft. This page leaves out the hull faces that fail this way with the default first layer (see [Finding the faces a part can lie on](#finding-the-faces-a-part-can-lie-on)), so the failure comes from a part laid on a bounding-box patch, which is not tested this way; from a first layer set wider or lower than the default's; from a face on the very edge of the rule, where the page's measure and the slice service's differ by a few hundredths of a millimetre; or from a plate laid out by another version of the page | Back to Layout |
| Nothing printable was found | That no layers were found, or that the print is empty, naming the part when the plate has one; to repair the part in CAD or check its size | Back to Parts |
| Too slow: the slice passed the slice service's time limit, 240 seconds | "The slicer took too long on this plate.", and the remedies: try again, or slice fewer instances at once | **Slice again**, since the slice service may only have been busy; Back to Parts |
| The sliced file would be larger than 50 MB, the most that is kept for one plate | The slice service's own sentence: that the sliced file would be too large, and the remedy, to remove some instances and print them later. The slice service ends the slice | Back to Parts. Slice again is not offered, because the same plate would give the same file |
| Too large: the slice passed the most the slice service allows one plate | "This plate is too large to slice.", with no figure of the service's. The remedy is the slice service's: remove some instances or the largest part and print them later; for a single instance, to split or simplify the part | Back to Parts. Slice again is not offered, because the same plate would fail the same way |
| Orca failed with only a general reason | "The slicer could not slice this plate.", with nothing of Orca's own words, which go to the log | **Slice again**; Back to Layout |
| Something went wrong inside the slice service: Orca crashed, was stopped or could not start, its sliced file is missing or damaged or could not be saved | The service's words, "Something went wrong inside PenguinSlicer." and "Tell PenguinSlicer developers what you were doing when it happened."; what went wrong goes to the log only | **Slice again** when the same plate may succeed sent again (Orca stopped from outside, a sliced file missing or damaged); otherwise no button |
| A code the wizard does not know | Whatever the report says | **Slice again**; Back to Layout |

The full list of the slice service's failures and their sentences is in
[the slice service's guide](../slice/README.md#when-things-go-wrong); the wizard treats
one it does not know like the last row. There is no "plate too large" refusal before
slicing: nothing caps a plate's volume, and a plate too heavy to slice ends as too large
or too slow.

**Turn on Supports and slice again** checks the plate first, because supports need 12 mm
between instances where the plate may have been arranged at 5 mm. A plate that passes is
sliced. One that does not is not sliced: the wizard goes to the Layout step, which says
"Not sliced: with Supports on, instances need 12 mm between them." with the usual
messages. Nothing moves by itself.

Entering the Preview step waits for the Layout step's check of the plate as it stands. A
step tab is held by what the check last said, and a change on the Settings step that widens
the spacing (Supports turned on) is checked a moment after it is made, so a click on the
Preview tab at once can come first. A plate the check then holds is not sent to be sliced:
the wizard goes to the Layout step, which says "Not sliced: the layout needs a change
first." with the usual messages.

### Orca's own sentence under Details

On the two failures about a gap with nothing under it, and nowhere else, the folded
Details hold two things: the slice service's sentence of where to look on the part, and
Orca Slicer's own sentence about the failure, quoted and marked as Orca's ("Orca Slicer:
Object can't be printed for empty layer between 9.9 and 11.34"). The quotation is in
English, in millimetres and in Orca's terms. It is there for the user who knows Orca or
who searches for the failure, and it costs little: the slice service already reads that
sentence to write its own, and its check against the real Orca pins the wording, so a new
Orca version that changes it is noticed before any user sees the change. The slice
service puts the quotation among what its error report holds for the user
([the slice service's guide](../slice/README.md#orcas-own-sentence-in-an-error-report));
the wizard shows it as text and adds nothing. Nothing else of Orca's output is shown, on
these failures or on any other.

### The result

When the slice is done the step shows:

- **Print time and filament,** the two numbers a user plans around, large ("3 h 12 min",
  "84 g PETG"). They are Orca's own figures from the sliced file's summary.
- **One quiet line:** the instances, the layers and how long the slice took.
- **Warnings** the slice service reported with the sliced file, if any, in amber. Orca
  often warns once for each instance, so the first three show and the rest are folded
  under a line that counts them ("8 more warnings"), which keeps the layer preview near
  the top of the panel.
- **The layer preview:** a 3D view of the sliced plate with a layer bar at its right. The
  bar chooses the top layer shown; its readout under the view gives the layer and its
  height above the plate ("134 / 134 · 40.2 mm", one line even at 320 px). The bar moves
  with the arrow keys and reports its layer to a screen reader, and two small buttons step
  one layer down or up. **Reset view** puts the camera back, and a "?" icon beside it says
  how to move: "Drag to turn, right-drag to pan, scroll to zoom; drag the bar on the right
  to go through the layers."

The right mouse button therefore means different things in the two 3D views: on the
Layout step a right-drag looks around, as in Onshape, because a left-drag there moves an
instance; on the Preview step nothing can be moved, so a left-drag turns the view and a
right-drag slides it. Both are as the mockup has them, and the difference is kept. In both,
a turn of the view pivots about the point under the pointer when the drag begins
([Moving, turning and looking](#moving-turning-and-looking)).

Next goes to the Send step once the plate is sliced.

**What the layer preview must look like.** It shows the toolpaths of the sliced file
itself, so what the user inspects is what the printer will run.

- **Four fixed colours,** one for each group of line types, whatever the filament. They
  are not Orca's colours, which a user of PenguinSlicer will not know, and not the
  filament's, which would make a black filament unreadable.

  | Group | Line types | Colour |
  |---|---|---|
  | Walls | Outer and inner walls | Blue `#2b5c9e` |
  | Infill | Sparse and internal solid infill | Orange `#e0912f` |
  | Top and bottom surfaces | Top and bottom surfaces | Green `#2f9e7a` |
  | Supports, brim and raft | Supports, their interface, the brim and the raft | Violet-grey `#9a8fb8` |

  The four were chosen to stay apart from each other and from the view's background for
  the three common kinds of colour blindness, which was checked by simulation. The walls
  have the darkest colour because they outline every part and are what the eye reads
  first; supports, brim and raft have the least saturated, because they are not the part and
  should recede.
- **A colour key** opens from a small icon at the view's top left: four rows, a stripe and
  a name each. It is closed until asked for and always has all four rows. No line type can
  be hidden.
- **Lines have their real width.** Each line is drawn as wide as the settings' line width
  at its distance from the camera, and never thinner than one pixel, so a solid surface
  reads as one colour when zoomed in and lines stay visible when zoomed out.
- **Walls are shaded by the way they face,** by darkening only (from the walls' blue
  facing the light to a darker blue facing away), so a stack of walls reads as a surface
  and never drifts toward another group's colour.
- **The current layer stands out:** it is drawn over the layers below, unshaded and at
  least two pixels wide.
- **What is still to print is a ghost:** above the current layer each instance is a faint
  grey, mostly transparent shape cut at that layer; it goes when every layer is shown.
- **No combs and no show-through, at any viewing angle.** Walls, hole edges and supports
  read as solid surfaces, and a solid surface shows only its own colour, including seen
  edge-on and zoomed in. While the view is moving a simpler look is allowed, with the
  four colours kept; these rules hold for the view at rest.

How fast it must be, and how that is to be proved, is in
[The layer preview, as a requirement](#the-layer-preview-as-a-requirement).

**When the configuration changes after the slice,** the result keeps its sliced file and ends,
after its figures, with "The configuration changed after these parts were sliced." and Slice
again, as the Send step does
([The configuration in use](#the-configuration-in-use), "A plate that is sliced keeps its sliced file").

### A sliced plate that expires

A sliced plate is kept by the front server until two hours after its slice ended, or two
hours after its last print ended, whichever is later; past that the front server refuses
it and deletes it. The two hours run whether or not the page is open, so a user can be
looking at a result when it expires. The front server tells the page the moment of
expiry, as the front server reckons it, with the sliced file's summary and again when a
print of the plate ends; the page does not work it out from its own clock, which may be
wrong ([the front server's guide](../front/README.md#telling-the-page-when-a-sliced-file-expires)).
At that moment the page shows a grey message in place of the result on the Preview step,
and in place of Send on the Send step: "This plate's slice has expired. A sliced plate is
kept for two hours after it is sliced or after its last print ends. Slice it again to
print it; your parts, layout and settings are unchanged.", with **Slice again**, which
goes to the Preview step and slices. The sentence is the wizard's, since nothing was
refused. If the user presses Send or Download first and the front server refuses the
sliced file as expired, the front server's own sentence is shown in the same place with
the same button. A notification that says the sliced plate "is still here" goes at the
same moment, since it has stopped being true. The page does not slice again by itself: a
slice takes a place others may be waiting for, and only the user knows whether the plate
is still wanted. It is a message and not an error because nothing went wrong.

The message appears only on the Preview and Send steps. A user who is on another step
when the sliced plate expires sees nothing, and entering the Preview step afterwards
slices, as for any plate not yet sliced.

A page that is next opened after the expiry is treated the same way: it keeps the plate
and shows this message ([Coming back to running work](#coming-back-to-running-work)).

## The Send step

The step is for one decision: send this sliced plate to the printer now, or download it.

**One column, read from the top, at every width.** The step is one column at most 480 pixels
wide, held at the left, as the Parts and Settings steps are, so that a user reads it in the
same order in a narrow panel and a wide one and nothing stands alone beside it. From the top:
the card of how the user's last print ended, when there is one (below); the print card of a
print under way ([After Send](#after-send)); the card of what will be printed; then the
step's messages, the plate-clear line last, right above the button. The footer's Back and
Send keep to the same column, so that the button is never the widest thing on a wide panel.
This departs from the mockup, which put the card beside the printer's part in a wide panel,
on the owner's word after his testing.

**One style of message.** Every message on the step, the plate-clear line, a spool's
warning, a refused send, the printer being offline, the printer's own sentence on the print
card, has one shape: a white box with a thin grey edge and a coloured bar down its left side,
its words in black, the first sentence in bold. The bar's colour alone says what kind it is:
amber for a caution, red for a failure, blue for a fact, such as "Send comes back when the
printer is free; nothing queues." A send refused for a reason of the user's own, such as too
many sends, is the red message right under the card, before the other messages.

**What will be printed** is a card, the one card of the step before a send: the printer by
name, the instances by part ("16 on one plate", then "8 × Gusset Plate", "4 × L Bracket"…),
the print time, the grams of filament and, when the printer reports its filament sources,
Print from as its last row. The printer's state is not repeated here; the printer-status icon
and the messages under the card say it.

**The plate-clear line** is the last message above the button, because Send has a
consequence the user cannot see from the panel: "Check that the plate is clear and PETG is
loaded." in bold, then "Send starts the print at once." The printer can report that a print
ended but not that a person has taken it off the plate, so the check is the user's.

**Print from** is the card's last row when the printer reports its filament
sources: one line for each, the external spool and each slot of the AMS, with the spool's
colour, its material and its name, and "empty" for a slot that holds no spool. One is chosen
already, the one printer delivery preselects: the spool in the nozzle if it is the plate's
material, else the first slot of the AMS that is, else the external spool if it is; when none
is, Send waits for the user to choose. Choosing a spool the printer reports as another
material, or with no material, shows printer delivery's warning, saying what the plate was
sliced for and what the printer reports, then what to do, a message under the card above the
plate-clear line, and Send stays on. A spool whose material a person set on the printer's
screen counts as known, as one read from a tag does, so a spool without a tag of the plate's
material shows no warning. Such a spool is marked, though: under its line a quiet grey note,
"Not read from the spool", and on pointing at it the fuller sentence "The printer could not
read this spool. Its material and colour are what was set on the printer's screen, or the
printer's own default." The page cannot tell which: the printer fills a spool without a tag
as PLA by itself before anyone sets it, and at the first AMS four untagged spools were all
reported as PETG of colours they were not. A spool read from its tag carries no note. Where
PenguinSlicer knows the name of the filament profile the printer reports for a spool, the
line shows that name in the material's place ("AMS 1, slot 2 PolyLite PETG"); otherwise the
material. The profile never warns: a spool of the plate's material is a match whatever its
profile, and the default choice prefers a spool of the plate's own profile, then any of its
material. No warning ever turns Send off: the user may know a slot's label or colour is wrong
and print from it anyway. An empty slot cannot be chosen, nor can a spool in a unit the
printer connector cannot start a print from; such a line says why. The plate-clear line then
leaves the filament out: "Check that the plate is clear. Send starts the print at once." When
the printer reports no filament sources, the step is as above, and the print is from the
external spool. A choice stays across the printer's status answers; when its spool goes, the
preselected one is chosen instead.

**A plate sliced for another nozzle** than the one the printer reports turns Send off, with
printer delivery's sentence naming both ("This plate was sliced for a 0.6 mm high-flow nozzle;
the printer reports a 0.6 mm standard nozzle.") and what to do. Whatever of the nozzle the
printer does not report is not checked. Download stays in the caret's menu. The wizard decides
none of this: it asks the printer's status for the plate on the step and shows the verdict.

**The Send button** is the wizard's final action, a wide blue button labelled with the
printer's name ("Send to Shop H2S") with a caret. The caret's menu offers **Download the
sliced file** instead. Choosing from the menu changes what the button does; it does not
act. When the printer's name is too long for the button to say it whole, as "Send to Bambu Lab
printer" is at 320 pixels, the button says **Send** alone rather than a name cut short; the card
above it names the printer, the caret's menu keeps the whole label, and a screen reader hears it.
Pressing Send sends at once, with no confirmation, since the plate-clear line is the
confirmation. While the send waits for its answer the button is off and the line stays, since
nothing has been accepted yet and a refusal leaves the step as it was. Once the send is
accepted the line goes and the button says "Sending…" until
the printer's status next answers; the line and Send come back only if that answer shows the
printer free to take a plate again. Download saves the sliced file to the user's computer, for printing from
Orca or Bambu Studio, and leaves a notification naming the plate and the file's true
size.

**With no printer paired, nothing on the step names a printer.** The card of what will be
printed has no printer's name, the plate-clear line is absent, and the button is Download
the sliced file with no caret, beside the message described under
[When Send is not offered](#when-send-is-not-offered).

**The Send step exists from phase 2,** when there is no printer at all, as the same
screen with less on it. The card holds the instances by part, the print time and the
grams of filament, and no printer's name. The plate-clear line and the caret are absent,
and the one button is **Download the sliced file**. There is no printer-status icon and
no message about pairing, since nothing can be paired yet. The step and its tab have the
name Send from phase 2, so that the five steps do not change their names or their order
when the printer arrives. Phase 5 adds sending to the printer, the print card, the
printer-status icon and everything below.

### Choosing the printer at the Send step

Built in stage 2 of [the plan before other Onshape groups](../docs/plans/2026-12-17-before-other-groups-plan.md)
on Thu 2026-12-17, from
[the printer choice at the Send step](../docs/specs/2026-12-15-several-printers-design-details.md#the-printer-choice-at-the-send-step),
and joined with the real servers against two simulated printers: a second printer added from
the page and sent to while the first prints.

The card's Printer row is a menu of rows, the same menu as the Settings step's Printer, with the
printers of every configuration; with one printer it is plain text. Under it stand "Nozzle chosen: 0.6 mm
High Flow" and, for a connected printer, "On Shop H2S now: …" (amber when it differs) or, for one
not connected, "Last reported by Shop H2S: …"; then "Build plate chosen: Textured PEI", but for a Prusa. The chosen printer is the plate's target, and
everything on the step describes it: the print card, the last print's ending, a printer that
cannot be connected to, and Print from.

**Choosing another printer** keeps the nozzle and the build plate chosen and works out once what the change means:

- the same printer type and nozzle as the sliced plate: the sliced plate goes to it as it is,
  whichever configuration the printer is of;
- a printer type without the nozzle chosen: "A Bambu Lab A1 has no High Flow nozzle. Choose a
  nozzle for Bench A1 on the Settings step." with **Change settings** and **Go back to Shop
  H2S**; nothing is sliced, and the plate keeps its target until Change settings is pressed;
- a profile that printer type cannot take: the Settings step's amber line, with **Change
  settings**;
- a printer whose configuration does not have the filament or the profile chosen, when the parts must
  be sliced again: "Home P1P has no Structural profile for PETG. Choose a profile on the Settings
  step.", or "Home P1P has no PLA set up. Choose a filament on the Settings step.", with **Change
  settings** and Go back;
- instances that do not fit the other plate as laid out: "1 of 1 instances do not fit on Bambu
  Lab X1 Carbon (256 × 256 mm) as they are laid out." with **Lay out for Bench X1**, which opens
  the Layout step ([What is on the step](#what-is-on-the-step));
- otherwise: "Bench X1 is a Bambu Lab X1 Carbon. The parts are sliced again for it." with
  **Slice for Bench X1**, which opens the Preview step.

**Go back** to the printer before stands while a change asks for work. A printer type of another
plate size moves the instances at once, before Slice for or Lay out for is pressed, so the
sliced plate no longer stands and the page may slice again by itself; that departs from the
design and is open ([Choosing a printer type of another plate size at the Send step](#choosing-a-printer-type-of-another-plate-size-at-the-send-step)).

**The nozzle's line,** once the parts are sliced for the chosen printer type and nozzle, has
three cases: "PenguinSlicer cannot check the nozzle until Shop H2S reports it." and
"Send turns on when it does. You can download the file now." (Send off); "Shop H2S has a 0.4 mm
standard nozzle. Fit the 0.6 mm High Flow nozzle." (Send off, and on at the first status that
reports the nozzle chosen), with **Slice for the 0.4 mm standard nozzle instead** where
PenguinSlicer slices for the fitted one; and "Shop H2S does not report its nozzle flow. Check
that it has a 0.6 mm High Flow nozzle." (grey, Send on).

**A printer that is printing,** chosen: "Shop H2S can take a new print once this one ends.
PenguinSlicer does not queue prints." When another supported printer, of any configuration, is free
and takes the plate as it is: "Bench H2S is free and can print these parts as they are laid out." with
**Choose Bench H2S**. A user's print on one printer keeps Send off on that printer only: the
same user may send another plate to another printer at once.

**The order of the step's lines** is fixed: the nozzle's line, a refusal of the plate, the
chosen printer's state, the change line, the free-printer line, the warning that a printer may
not take commands from PenguinSlicer (amber, with How to check, linking the documentation page's
section for its model; Send stays on), the plate-clear line, then the nozzle's grey line. With more than
one printer connector, the plate-clear line names the printer connector after the printer.

**With no supported printer**, under "Sliced file cannot be sent directly to printer.", the step
says "You have no printer yet." and "To add one, press No printer at the top of
the panel.", or "PenguinSlicer cannot send to your printers yet." and "Each
printer's line in the configuration says why."; Download stays.

**When the plate's printer was removed** after it was sliced: "Alex Chen removed Shop H2S. Bench
H2S is chosen in its place."

A send names the printer and its configuration; once accepted, that printer is the
user's last printer, where the next new plate starts, in any document and on any computer. A print
being followed goes on being followed when another printer is chosen, and its card names the
printer it runs on. The page writes a
line to the log for each change of printer and what it led to. Sliced plates for several
printer types are held only while the page is open, and a return to a printer type sliced
before slices again.

### After Send

The step shows the **print card** at its top: the plate in words ("16 instances, on Shop
H2S"), its stage on a track (Sending, Starting, Preparing, Printing, Done), and its
figures: percent, layer of total, time left, expected finish and when it was sent.

**A figure the printer has not given is left out**, never shown as a placeholder: a card
five minutes into a print never shows a row of "not known yet". While the printer gives no
time left, the card estimates it from the sliced plate's own print time, counted from the
moment the plate was sent, and marks it so: "about 1 h 40 min", time left, estimated, and
"about 10:53 pm", expected finish, estimated. Once that moment is less than a minute away the
estimate goes, since a print running past its slice's time says nothing about when it will
end, and the time left reads "not known yet", once. The printer's own time left replaces the estimate as soon as it comes. While
the printer waits for a person there is no estimate, since nobody knows how long the wait
will last. With no estimate either (another user's print, whose plate the page did not
slice), the time left reads "not known yet", once. The
button is off and follows the stage ("Sending…", "Preparing…", "Printing…", "Waiting for a
person…"). Under the track the card gives the stage in the words of printer delivery's
progress report, whose ten stages are in
[printer delivery's guide](../delivery/README.md#the-stages-what-a-user-sees-and-what-can-be-cancelled),
and, while the printer is preparing or printing, the printer's own step after it
("Preparing: Homing").
The three waits (for the connector, for the printer, for an earlier print), the fetch and
the upload stand under Sending, and starting and "start not shown yet" under Starting.
Preparing is lit from the moment the start goes through until the printer says it prints
its layers: through every step of its preparation, homing, changing filament, calibrating,
cleaning the nozzle, levelling the bed, in whatever order the print brings them. The mockup
named this step Heating; it is Preparing because the printer does much more than heat
before the first layer, and the H2S reports no heating step at all. While the printer
prepares, the card shows the layer, the time left and the expected finish as the printer
gives them (0 of 74 layers at first), but no percent: the printer's percent then is the
slicer's estimate of the time behind it, preparation included, and reads 27 percent before
the first layer. A front server of before that change calls the whole print printing; its
heating steps stand under Preparing, any other under Printing, and until the printer's own
first report the card stands under Starting. After a restart of the front
server, its first news of a print under way carries none of the printer's own word either, until
the connector next reports, some ten to twenty seconds later; a card that has
already shown Preparing or Printing stays where it was and keeps its last figures (the percent, the
layer, the time left, and the expected finish as of when those figures arrived) until a report
brings new ones, and never goes back to Starting. It keeps only the figures: the printer's words
of what it was doing then, such as a pause, are not shown again as if they were new. A page
opened in those seconds has shown nothing yet, so its card stands under Starting, with no
figures, until that next report.

The upload ends at 100%, and the connector may then wait a few seconds for a
fresh report from the printer before it starts the print. During that wait the bar stays full at
100% and the line under the track reads "The file is on the printer. Waiting for the printer to
answer", so that the card never seems to go back to the wait before the upload, which reads the
same words over an empty bar.

| State | What the user sees and can do |
|---|---|
| On its way, until printer delivery allows the print to start | **Cancel sending** is offered. Cancelling leaves a notification: "Sending cancelled. Nothing reached Shop H2S and nothing will print. Your sliced plate is still here." It goes when the plate is sent again. From the moment the relay has allowed the start, a cancel is refused and Cancel sending is no longer offered. A cancel that arrives just after that moment is answered with printer delivery's sentence, shown on the card: that the start command may already have been sent, or has been sent, so the plate can no longer be cancelled from here. Neither says that the print started; the card goes on following the plate |
| From the moment printer delivery allows the print to start until it ends | The figures, and **Stop print** in Cancel sending's place, so that the card offers exactly one of the two at any moment. Stop print asks first: "Stop your print of 8 instances of Gusset Plate? This cannot be undone.", with Stop print and Keep printing, which changes nothing. While the stop is on its way the button reads "Stopping…" and cannot be pressed again, also after the front server restarts. If the printer connector could not pass the stop on within a minute, the printer refused it, or the printer still prints thirty seconds after it was told, the card says so in amber in printer delivery's words ("The print could not be stopped from here. Stop it on the printer's screen."; for a refusal, at once, "The printer refused to stop the print. The print can be stopped on the printer's screen.") and Stop print comes back. A printer connector too old to stop a print offers no Stop print. Pausing and resuming are done at the printer's screen |
| Waiting for a person | The card's head says "Waiting for a person", and an amber message quotes what the printer says, marked as the printer's, with the fault's code: The printer says: "No print plate detected. Please make sure it is placed correctly." (0500-8061), or, when the printer's table holds no sentence for it or an empty one, the code with the page's own words that the printer gives no description of it, never a blank line; under the printer's sentence, on a line of its own in grey and marked "PenguinSlicer's note:", a hint of PenguinSlicer's own when printer delivery has one for that code (for the H2S's dirty toolhead camera: that this can also mean something is still on the plate); then what to do at the printer. No expected finish is shown while it waits, and the line under the stages says the printer is waiting without naming a stage. It is a stage, never an end. Whatever the reason, **Take a picture** stands on the card when PenguinSlicer can read the printer's camera, for whoever is not next to the printer ([on the print card](#on-the-print-card)) |
| Waiting on a warning that may be answered here | **Try again** and **Ignore and continue** under the printer's sentence. For a warning about the printer's camera, Ignore asks first and names the risk. For one about the build plate, both ask first whether the build plate is in place and clear, and name the risk. For a print the printer takes for failing, only **Ignore and continue** stands there, and asks first as for a camera warning. **Take a picture** stands beside them; no button waits for it. Once one is pressed, the card names who pressed what and waits; then the print goes on, or the card shows the next warning, or says that the printer did not take the answer and sends the user to the printer's screen ([the design](../docs/specs/2026-12-22-printer-warnings-design.md)) |
| Ended, other than finished | The print card goes, and the **card of the last print** takes the top of the step, with no red box: a mark and a head saying how it ended, "Print failed", "Print ended while the printer waited", "Stopped at the printer", "Stopped by Alex Chen" or "Stopped by you", or for a send that failed before the print "Print not started" with printer delivery's own sentences under it; what was printed; when it ended, in the browser's time, how long it took from the send (not for a print that never started), the layer reached and when it was sent; the printer's own sentence for its fault, in amber, as while it waited; folded under Details, the stages the printer was seen in and the fault's code. A print that was stopped never says "Sending cancelled" |
| Finished | The card of the last print, with a green tick, "Print finished", a full green bar, when it finished, how long it took and when it was sent ([The user's last print](#the-users-last-print)) |

**After a print, its outcome comes first.** A user coming back to the Send step after a print
is mostly looking for whether it succeeded, when, and how it went; printing the same plate
again is the less likely next act. So the card of the last print is the first thing under the
step's title, and everything for sending again stands below it under a small heading, "Print
it again" when the plate on the step is the one printed ("Send it again" when its print never
started) and "Next print" otherwise, with the
footer's Send drawn as a secondary button, white with blue words, still one press away. This
holds for every way a print ends, and across a reload of the page.

What a printer really reports while it waits and when it fails is unknown until the
session at the H2S has recorded it: printer delivery's sentences are written from Bambu's
published tables and the simulated printer's invented sequences, so the two quoted
sentences are examples and not printer delivery's wording.

After a print that finished or failed, Send is enabled again for the same sliced plate,
under the plate-clear line, for as long as the sliced file is kept. So a user whose long
print failed at the last layer can send it again at once, and printing the same plate a
second time needs no second slice. Nothing on the panel says "late" or "behind its
estimate".

### When Send is not offered

| The printer | What the step shows |
|---|---|
| Busy with another user's plate | The **print card** of that print, as its sender sees it: what it is and who sent it ("8 instances of Gusset Plate, sent by Alex Chen"), its stage on the track, how far, the layer, the time left and the expected finish (a figure the printer has not given for this print left out, and the time left "not known yet", once, since the page has no slice of that plate to estimate from), a wait in the printer's own words, **Cancel sending** while it is on its way, since every user of the group may cancel a send, and **Stop print** after, asking "Stop Alex Chen's print of 8 instances of Gusset Plate? This cannot be undone.". The card follows the printer's status, every ten seconds. Under it one line: "Send comes back when the printer is free; nothing queues." Send is off and the sliced plate stays ready. When the print ends the card goes and Send comes back; only the sender sees a line saying how it ended |
| Busy with the user's own other plate, sent from another tab or browser | The same print card, "…, sent by you", and the same line. Send is off and this sliced plate stays ready. A print the page cannot yet tell apart from its own plate's (a send of its own just accepted, or the front server not yet asked which plate the user's print is, at the opening or after a change of group) is never shown as another plate: Send stays off and follows the print's stage instead, until the front server says which plate it is; when the front server refused to say, the page asks again with the printer's next status, so the card comes back within about ten seconds |
| Busy with a print nobody sent from PenguinSlicer | The same print card with no name: "Started at the printer, not from PenguinSlicer." in place of what it is and who sent it, with what the printer itself reports, no Cancel sending, and Stop print once the printer connector is watching that print, asking "Stop the print that was started at the printer? This cannot be undone.". The same line about nothing queuing |
| Not connected: the printer connector offline, or the printer out of its reach | An amber message of four lines, the same in each of the nine cases of [A printer that cannot be connected to](#a-printer-that-cannot-be-connected-to): the case's first sentence ("PenguinSlicer cannot connect to the printer."); "Send is off until the printer is connected." ("…until the printer connector is online again." when the printer connector is offline); "Open the printer details to see what to do.", which opens them; and "Your sliced plate is kept until 4:15 pm. You can download the file now.", with Download. What to do is in the printer details alone, so that the step stays short |
| A state not understood | An amber message: "PenguinSlicer does not recognise the status Shop H2S is reporting, so you cannot send yet. Look at the printer's screen; your sliced plate stays ready. Or download the file.", with Download |
| Not heard from yet | Send is off, with one line: "Waiting to hear from Shop H2S." This lasts a few seconds after the front server restarts and a few seconds after pairing |
| No printer paired | An amber message with a link that opens the printer details, where the pairing form is ([Pairing a printer](#pairing-a-printer)), and Download. The step has no pairing form of its own, and nothing on it names a printer |

These are states and not failures, so their sentences are the wizard's, made from the
printer's status. A send that printer delivery refuses all the same, because the printer
became busy in the moment between the page's last news and the press, is shown with
printer delivery's sentence in the same place.

**Nothing queues.** A printer takes one plate at a time, and a send to a busy printer is
refused rather than held, because a queued plate would start by itself on a plate nobody
has cleared.

### A print that has gone quiet

During a print the connector reports every ten seconds. If nothing has arrived for 40 seconds
the print has **gone quiet** (printer delivery's guide calls such a progress report
stale): the print card keeps its last figures, greyed, and an amber
line on it says "No news from Shop H2S since 11:02 am. The print may still be running;
these figures are from then." It clears by itself when the next report arrives. A print
also goes quiet at once, with the same line, when the printer cannot be reached, or when
the printer answers but no longer shows the print it was showing (as when it comes back
idle after losing its power mid-print): the figures are from the last report that showed
the print, and the time in the line is that report's. If the printer goes on not showing
the print for two minutes, printer delivery takes the print as ended and the card turns to
the failed print card. After two
minutes without news the printer-status icon turns to Not connected. "Gone quiet" is about a
print, from 40 seconds; "Not connected" is about the printer, from two minutes. When both hold,
which is whenever a followed print's connector has been silent for more than two minutes,
the print's rows win: the icon says Not connected, and the Send step and the printer details go
on showing the print card with its greyed figures, not the text of a printer that cannot be
connected to, which says nothing of the print.

A print that has gone quiet holds the printer for everyone, since nobody can know that it
ended. So once a print that had started has gone quiet, a link appears for every user of
the group, on the print card and in the printer details: **Stop
following**. It asks in a confirmation: "Stop following this print? PenguinSlicer will no
longer show its progress and cannot say how it ended. The print itself goes on." with
**Stop following** and Keep following. After
it, the card goes, a notification says "Stopped following your print on Shop H2S. How it
ended is not known.", and Send comes back once the connector answers again and the printer
is free. If the printer starts reporting the print again before the user confirms,
stopping is refused and the card simply shows the fresh figures. There are no permissions
inside a group, so any user of the group may stop following any of its prints; that the
request comes from the group is checked by printer delivery
([its guide](../delivery/README.md#stop-following)). If nobody acts, the print
holds the printer until the connector reports again or until the relay gives the print up
by its own rule, after a day without word. A plate that the relay had not yet allowed to
start needs none of this: Cancel sending is still offered.

After Stop following, or after the relay gives a print up, the printer details carry one
line until the next print, saying that how the print ended is not known, and never that it
failed: here nothing is known to have failed. That is the recommendation of an item still
open to the owner, and what is built
([After a print is no longer followed](#after-a-print-is-no-longer-followed)).

## The printer-status icon

The icon is on every step, at the right of the header, from phase 5: a printer, a dot and
a word. It is the first thing a user sees of anyone else's work, which is why it is in the
header and not on the Send step alone.

| The icon says | When |
|---|---|
| Free (green) | Nothing is printing, whatever the last print did. A printer is Free as soon as a print ends: there is no "Finished", because the printer cannot tell whether the plate has been cleared, and no "Failed", because a printer whose last print failed or was stopped takes the next one |
| Sending 40% (blue, pulsing) | A plate is on its way to the printer |
| Preparing, or Printing 61% (blue, pulsing) | A print is going on, whoever started it: Preparing while the printer prepares it, Printing once it prints its layers |
| Waiting (amber) | The print waits for a person at the printer |
| Not connected (grey) | The connector has not been heard from for two minutes; or the connector answers but cannot connect to the printer. The word was "Offline" until the design of a printer that cannot be connected to, which found it false in three of its nine cases (a printer that rejected the access code, accepted a login or answers pings is not offline). It is longer than the mockup's word and fits the header at the narrowest width, 320 pixels. A screen reader hears "PenguinSlicer is not connected to Bambu Lab H2S." and the case's first sentence |
| A grey dot and "?" | PenguinSlicer does not recognise the status the printer is reporting, so nobody can tell whether it is free |
| No printer (grey) | The user has no printer in any configuration |
| A grey dot and "…" | A printer is paired and nothing has been heard from it yet: for a few seconds after the front server restarts, for a few seconds after pairing, and while the wizard's own page shows that a sign-in could not be made ([Signing in](#signing-in)) |

The word and the dot say only what the printer can do now. How the printer's last print
ended is told apart from them, by a **badge**: a small sign on the printer glyph, never on
the word, while the ending is news to this user ([The last print's ending](#the-last-prints-ending)).
It is a red "!" for a print that failed, a green tick for one that finished and a grey
square for one that was stopped. It sits on the glyph so that red is never read as the
printer's state, and it adds no width to the header, so it fits beside every word at the
narrowest width, 320 pixels, "Not connected" included. A screen reader hears the ending
after the icon's sentence: "Shop H2S is free. Alex Chen's print failed at 3:12 pm."

A printer not yet heard from shows the grey dot and "…", with "Waiting to hear from Shop
H2S." on the Send step, so that a user sees a state and not a hole; a print card that
was showing keeps its last figures for those seconds. A page first opened during those
seconds shows the same grey dot and "…", and the Send step's line, until the connector's
next report.

The printer's name ("Shop H2S") is the one a user gave it in Add a printer, and can change
on its screen in the configuration area ([The Printers section](#the-printers-section)).
Against a front server of before stage 2 it is the one the printer itself reports, sent by
the connector when the printer was paired
([printer delivery's guide](../delivery/README.md#how-a-group-and-a-connector-are-paired)).

**The printer details** are a joined box that opens from the icon, as a tab that grows
down from it. They open after the pointer has rested on the icon for a moment, so a
pointer passing over does not open them, stay open while the pointer is over the icon or
the details, and close a moment after it leaves both (both figures are in
[How well it must do it](#how-well-it-must-do-it)). A click opens them and pins them
until a click elsewhere, Escape, × or a second click on the icon. A tap or Enter is a
click. The icon has no tooltip; a screen reader hears one sentence ("Shop H2S is free").

They hold basic information only, under the printer's name:

| State | The details say |
|---|---|
| Free | "Nothing is printing.", then a message on the printer's screen in amber, and the last print's ending ([The last print's ending](#the-last-prints-ending)) |
| Sending | The plate's description, who sent it, the percent sent and a bar. The time left and the expected finish come once the printer reports them: nothing knows them while the file is on its way |
| Printing or preparing | Who sent it (with "(you)" for the user), percent done ("preparing" while the printer prepares), time left and expected finish. For a print started at the printer: "Started at the printer, not from PenguinSlicer.", then the same figures |
| Waiting for a person | Who sent it, percent done, and what to do at the printer, in amber |
| A print gone quiet | The last figures, and "No news since 11:02 am.", with Stop following for the sender of the print only. This row holds for as long as the print is followed, also after the icon has turned to Not connected |
| Not connected, with no print followed | What was observed, when the printer was last connected and what to do, with the two fields for a change and the grey troubleshooting details: [A printer that cannot be connected to](#a-printer-that-cannot-be-connected-to); then the last print's ending |
| A state not understood | "PenguinSlicer does not recognise the status Shop H2S is reporting, so you cannot send yet. Look at the printer's screen." |
| Not heard from yet | "Waiting to hear from Shop H2S." Just after a code was typed: "Pairing is not finished. The printer connector has not connected yet. Check that it is still running." |
| No printer paired | "PenguinSlicer needs to be paired with a printer.", and the pairing form |

Two lines may stand under any row. After a print that is no longer followed, until the next
print: "PenguinSlicer stopped following Alex Chen's print at 11:40 am. PenguinSlicer does not
know how it ended.", or, when printer delivery gave the print up after a day without news,
"PenguinSlicer stopped following Alex Chen's print after 24 hours without news. PenguinSlicer
does not know how it ended." (with "your" for the user's own), which is the recommendation of
[After a print is no longer followed](#after-a-print-is-no-longer-followed) and what is
built until the owner rules. And when the connector cannot do something PenguinSlicer can
(it was started before PenguinSlicer was last updated): "The
printer connector for Shop H2S is out of date.",
with the link "How to update it" to the documentation page's section on bringing the printer
connector up to date
([its source](../docs/user/pages/run-the-printer-connector.md#bringing-the-printer-connector-up-to-date)), as printer
delivery's guide recommends ([Connector versions](../delivery/README.md#connector-versions)).

Users of one group see each other's names and a one-line description of the plate that is
printing. Nobody outside the group sees either.

Under the printer's name, in every state but no printer paired, a second line tells this
printer from another: "Serial number ending in 4F2A · IP address 192.168.1.40", each part
left out when it is not known.

### Several printers

Built in stage 2 of [the plan before other Onshape groups](../docs/plans/2026-12-17-before-other-groups-plan.md)
on Thu 2026-12-17, from
[the printer-status icon](../docs/specs/2026-12-15-several-printers-design-details.md#the-printer-status-icon)
of the several-printers design. The icon counts the supported printers of all the user's
configurations. A
supported printer whose nozzle is not known reads "Nozzle not known", grey, and is never counted
free, since a plate cannot be checked against it.

- **No supported printer:** No printer. **One:** that printer's icon, as above.
- **Several**, the first that holds: a print of the user's own going on any of them shows its
  word and dot (the one waiting for a person first, else the one sent last); "2 of 3 free",
  green; "None free", blue, or amber when a connected printer waits for a person; "Not
  connected", grey, when none is connected. The badge is that of the first printer whose last
  ending is news to this user. A screen reader hears "2 of 3 printers are free.", one sentence
  for each printer that is not free, then the badge's news.
- **The printer details** are titled "Printers", one row a supported printer by name, under a
  heading for each configuration when the user has several, with its dot, its word, one line (who sent the print going and the time left, else "Printer connector:
  Shop") and its badge. A row opens that printer's details as above, with "‹ Printers" to go
  back, under a second line "Bambu Lab H2S with a 0.6 mm High Flow nozzle · Printer connector:
  Shop · Serial number ending 7Q2X", which shows no IP address. They hold no pairing form, no
  Unpair, no Stop following and no fields to change the access code or the IP address: those are
  in the configuration area.
- **With no supported printer**, "How to pair a printer" opens Add a printer connector in the
  configuration area, under "PenguinSlicer cannot send to your printers yet."
  when the user has printers PenguinSlicer cannot send to.
- **While the configuration area is open**, the icon and its details sit in its band, as they
  do over advanced settings.

The printer details for several printers were never drawn in a mockup; they are designed in
the spec and drawn from it.

### The camera

Built Wed 2026-12-23 from [the camera's design](../docs/specs/2026-12-22-printer-camera-design.md),
against the simulated printer, and used in Onshape with the H2S the same day: its pictures show about the back two
thirds of the build plate ([what they show](../docs/specs/2026-12-22-printer-camera-design.md#what-the-first-pictures-from-the-page-show)).
The page shows a black picture like any other.

A printer whose camera PenguinSlicer can read has a button, Show the camera, at the end of its details
and, on the Send step, under the line that asks for a clear plate. One press takes one picture. The
button gives way to "Taking a picture…", then to the picture with when it was taken and two buttons, Take a
new picture and Close the camera. Nothing on the screen explains what a picture can show: the
[user documentation](../docs/user/pages/printer-status.md#the-camera) does.

- **It holds nothing.** Send stays as it is while a picture is on its way and when none comes.
- **A failure is said where the picture would be,** with what to do and Try again. A camera that is
  switched off still has its button, since what the page knows may be a few seconds old and the person
  at the printer may have just switched it on.
- **The browser turns the camera's video into the picture,** with the decoder it already has. A browser
  without one says so. A camera that sends another kind of video is said plainly too. Both leave a line
  in the log, so that support can see it.
- **The page keeps no picture.** Closing the camera or the printer details, or leaving the step, lets it go.
- **The picture is as wide as the space it is in,** about 250 to 480 pixels, with no larger view.
- **In a short panel** the printer details scroll inside themselves.

#### On the print card

While a print waits for a person, whatever the reason, the print card has **Take a picture**, and so has the
card of the user's last print when that print failed, until the printer begins another. The picture stands on the card
with its time, **Take a new picture** and **Close the camera** under it. It is of that print, and stays when the
warning changes, an answer goes, the print goes on or fails, and while a new one is taken. Only the user puts it away. The Send step's
Show the camera is not there while the card of a failed print has the button. What a failed picture says is as above.

### The last print's ending

Built from [the design of Mon 2026-12-07](../docs/specs/2026-12-07-last-print-and-printer-state-design.md),
which holds every sentence. The printer reports a failed or stopped print until the next
print starts, for hours (18 h 44 min after a stop on Sat 2026-12-05), and a user took the
icon's red "Failed" of before to mean the printer could not be used. So the icon now says
only what the printer can do now, and how its last print ended (the **last ending**, the same
for every user of the group, whoever started the print) is told apart from it.

**News.** An ending is news to a user while no print is going, its time is exact, it ended
less than the **news window** ago, and it finished, failed or was stopped. The news window is
12 hours, one figure for the badge, the ending at the head of the plate-clear line, the
sender's card of the last print and the last-print note: an ending in the evening still
carries the badge at breakfast, and nothing from the day before does. The browser decides
news, on its own clock, from how long ago the front server says the print ended, so a wrong
clock in the browser changes nothing.

**Honest times.** The printer reports no time for a print's end, so the time is what
PenguinSlicer saw: exact when it heard the print going at most 40 seconds before it read the
end ("at 3:12 pm"), else a span ("between Sat 6:30 pm and 9:00 am") or, when it does not
know when it last heard the print going, a bound ("before 9:00 am"). A span or a bound is
never news. Times are in the browser's time zone, in the US form the printer details already
use for a printer that cannot be connected to: "3:12 pm" for the day the user reads it,
"Sat 3:12 pm" for the six days before, "Nov 28, 3:12 pm" for anything older.

**Seen.** A user has seen an ending when its sentence is on the screen while the page is
visible and the user then does something on the page: a click, a key, a step change, or
opening the printer details. Seeing it takes the badge away and nothing else: the Send step
and the printer details keep naming the ending for the rest of the window, because there it
tells the user something about the plate. The browser keeps the endings seen, for this user
and this printer, for the news window, so the badge goes in every tab of that browser within
one ask of the printer's status. Nothing is stored on a server, so a deploy cannot bring a
badge back; the trade-off is that another computer or browser, or this one after its storage
was cleared, shows the badge until the window ends. A browser that refuses the page its
storage keeps "seen" for the tab only.

| Case | The icon | The printer details | The Send step, before a send |
|---|---|---|---|
| No last ending | Free | "Nothing is printing." | The plate-clear line |
| News, another user's print or one started on the printer's screen | Free, with the badge | "Nothing is printing.", the ending's sentence with the plate ("Alex Chen's print of 8 instances of Gusset Plate failed at 3:12 pm, at layer 51 of 74."), what failed in amber for a failure, then "Check the plate before the next print." | The plate-clear line led by the ending: "Alex Chen's print failed at 3:12 pm. Check that the plate is clear and PETG is loaded." |
| News, the user's own print | Free, with the badge | As above, "Your print…" | The card of the last print first, then the plate-clear line without the ending. When no card of that print is drawn (a print no longer followed and then seen to end, or the page's own print not read yet), the plate-clear line is led by the ending instead: "Your print failed at 3:12 pm. Check that the plate is clear and PETG is loaded." |
| In the window and seen | Free | As for news | As for news |
| Past the window, or a span or a bound | Free | One grey line: "Last print failed Sat 3:12 pm (Alex Chen).", "(you)" or "(started on the printer's screen)", with what failed under it in grey | The plate-clear line; the sender, within the window, the card of the last print with the span |
| Known only from what the printer still reports | Free | A grey line that the printer reports its last print did not finish, or was stopped, and that PenguinSlicer does not know when | The plate-clear line |
| A message on the printer's screen | Free | Its three sentences in amber, above any line of the last ending | The same in amber above the plate-clear line, and Send stays on |
| A print going | Its word, no badge | The print's rows | The print card |
| Not connected | Not connected, with the badge when news | That design's text, then the ending's lines | That design's text |
| A print no longer followed | Its word, no badge | Its line, until the next print | The plate-clear line |

**A message on the printer's screen** (a printer notice: a serious health report standing
for 30 seconds while no print is going) is a caution and nothing more: the icon stays Free
and Send stays on, since every reading of a notice is still believed and a wrong one must
not stop a group from printing. If the printer refuses the start, the print card says so in
the printer's words.

**Old and new together.** A front server of before this change sends none of the new
fields: the page shows no badge and no ending's line, reads the old "failed" as Free, and
the sender's card and note are as before. While two front servers answer during a deploy,
one of before, the page keeps the last ending it was given until two answers in a row lack
it, so the badge does not flicker. A page of before is never sent "failed" again.

**What is recorded.** The page writes one line to the front server's log when this browser
first draws an ending's badge and one when the user has seen it, each naming the ending, so
the log shows whether 12 hours fits how long users take to come back and how often one user
meets the same ending in two browsers. A front server of before refuses the lines; the page
then sends none again and shows nothing.

### A printer that cannot be connected to

When PenguinSlicer cannot connect to the paired printer, the printer details say what was
observed, when the printer was last connected and what to do, in that order. Every word a
user reads is the design's, word for word
([the design](../docs/specs/2026-12-07-printer-unreachable-design.md), "What a user reads"
and "Changing the access code or the IP address from the page"); nothing here restates or
restyles them.

**The cases.** There are nine, each a set of situations that look the same from where
PenguinSlicer stands, so each has one text: the printer connector offline; the printer
rejected the access code; the printer accepted the login but reports nothing; the computer
running the printer connector changed networks; a different device at the printer's IP
address; macOS blocking the printer connector; something answering at the IP address that
PenguinSlicer still cannot connect to; nothing answering at all; and not known, for a printer
connector or a front server too old to say. The printer connector decides the case (the
front server only passes it on), and the wizard shows the case's text. A Prusa has two more
(PrusaLink answers and its printer does not; the printer connector cannot use a Prusa), and texts of
its own wherever a case names something only a Bambu Lab printer has.

**What the details show, in order.** The heading with its second line; the case's first
sentence and the sentence of when the printer was last connected ("The printer was last
connected at 2:15 pm.", "…has not been connected since it was paired at 2:15 pm." or "…has been
disconnected since at least 2:15 pm."); for the three cases that send a user to the computer
running the printer connector, which system it runs and who paired the printer ("The printer
connector runs on a Windows computer. Alex Chen paired the printer on Dec 5."), because a user
who did not set it up does not know which computer that is; "What to do" with numbered
steps, each one action a person who has never seen this printer can do, saying where; one
line that says how the user will know it worked; the two fields for a change; and, in grey,
"Troubleshooting details", for whoever is fixing the problem: the tries, the two ports, the
ping, the device at the IP address, the computer's own address, the last search and how the
IP address is known. A sentence or a line whose value is not known is left out; a case whose
first sentence needs an IP address that is not known shows "PenguinSlicer cannot connect to
the printer." with its own steps, and a step that names the IP address is left out with it.

**Times** are in the browser's time zone, in US form: "2:15 pm" on the same day, "on Sat 2:15
pm" within the week, "on Nov 28, 2:15 pm" before that; a date alone is "Dec 5". An IP address
that is not a private one is never sent to the page; it reads "a public IP address".

**Where a step starts or restarts the printer connector,** it does not say how, which differs
from one computer to the next: it links to the documentation page "Keep the printer connector
running" ([its source](../docs/user/pages/run-the-printer-connector.md)), served by the front
server open to anyone, at its section for checking and starting it or its section for
restarting it, in a new tab. The documentation page is kept up to date when the way the printer
connector is started changes, and the steps then need no change.

**A printer whose IP address changed** is found by the printer connector and reconnected by
itself. For 24 hours after, the details say so first: "The printer's IP address changed from
192.168.1.40 to 192.168.1.57 at 2:16 pm. PenguinSlicer found the printer by its serial number
and reconnected."

**The Send step** shows four lines in every case, and no steps: the case's first sentence,
that Send is off until the printer (or the printer connector) is back, a link that opens the
printer details, and how long the sliced plate is kept, with Download
([When Send is not offered](#when-send-is-not-offered)).

**The page reports** the first time it shows each case's text in a page load, in the printer
details or on the Send step, so that the log tells which texts users met.

#### Changing the access code or the IP address

The printer details offer "Change the access code" and "Change the IP address" for every
paired printer, in any state, whenever the front server gives the printer's identifier. Each is
a quiet link that opens one field, its label ("New access code", "New IP address"), Save, and
where the value is on the printer's screen. The access code's field is open from the start when
the printer rejected the access code. One line under the field says what happened, in the
design's words, for each step of the change's life: on its way, the printer connector offline
(PenguinSlicer keeps trying for 10 minutes), not sent after 10 minutes, accepted, rejected, not
tried yet because the printer does not respond, the printer connector restarted first, the
printer connector too old, and each refusal of a value that cannot be an access code or an IP
address. A change another user made is shown as theirs: "Alex Chen entered a new access code
at 2:20 pm. The printer rejected it."

**The access code is a secret.** The field is emptied once the front server takes the change;
the page keeps the value in the tab's memory only, never in the browser's storage, and never
puts it in a line, a report or the page. It forgets it at the change's first result, or 10
minutes after Save, whichever is first. Nothing else about the change is kept but its
identifier, and the IP address the user entered, which is not a secret and which the line
under the field names.

**Across a deploy.** The front server holds a change in its memory only, which a deploy loses.
So when two answers of the printer's status in a row carry no change while the tab still holds
its value, the tab sends the change again, once, with how long ago the user pressed Save, so
that the 10 minutes still count from Save; then it forgets the value. A user with the tab open
does not notice the deploy. When an answer carries another user's change in place of this
one, that change replaced this one before it was sent: the tab forgets its value at once,
sends nothing, and says "Alex Chen entered a new access code at 2:20 pm, after yours. Yours was
not sent." While a change is on its way, the page asks the printer's status every second for
up to thirty seconds, as after pairing, so that its result shows within a second or two.

**Old and new together.** A front server of before this design sends none of these fields:
the details then show the printer connector offline from the time it was last heard, or "not
known" with no time and the steps of nothing answering, and offer no change, since there is
no printer identifier to name. While two front servers answer during a deploy, one of before,
the page keeps the last case it was given until two answers in a row lack one, so the text
does not flicker.

**What is not built.** The sister design's badge and its sentence of how the last print
ended, which the worked examples show under the troubleshooting details, belong to the design
of the last print and the printer's state, not to this one.

**With several printers** (stage 2 of the plan before other Onshape groups), the two fields are
on the printer's screen in the configuration area, saved with the printer's other changes by
one Save, and the printer details of several printers do not hold them
([The Printers section](#the-printers-section)); the line under each field and the 10 minutes
are as above. The sentences of every case name the printer and its printer connector by their
names in place of "the printer" and "the printer connector", never in quotation marks, and no
IP address shows outside a printer's own screen. A front server of before still gets the
fields in the printer details.

### Pairing a printer

**With several printers** (stage 2 of the plan before other Onshape groups, built Thu
2026-12-17), a printer connector is paired with Add a printer connector and each printer added
with Add a printer, both in the configuration area's Printers section
([The Printers section](#the-printers-section)); "How to pair a printer" opens the first. The
pairing form and Unpair in the printer details below are what a page shows against a front
server of before stage 2, which pairs one printer to an Onshape group.

A group is linked to its printer by pairing, once. Someone starts the connector on its
computer, which shows a pairing code of eight letters and digits
(such as "B6MQ-DN77"); then any signed-in user of the group types that code into
PenguinSlicer, from any computer. The code is good for fifteen minutes and for one use.

The **pairing form** is in one place only, the printer details, so that a printer can be
paired from any step and before anything is sliced. The form is one field, "Pairing
code", a **Pair** button, and a link, "How to pair a printer", to the documentation page "Set
up a printer" ([its source](../docs/user/pages/set-up-a-printer.md)), which says what a person
does at the printer, at the computer running the printer connector and in PenguinSlicer, opened
in a new tab. The field takes the code in capitals or small letters, with or without its
hyphen.

The Send step, where a user first finds that a printer is missing, has no form of its
own, and says it shortly, as the owner worded it: the heading "Sliced file cannot be sent
directly to printer." and one sentence, "Follow these instructions to pair a printer with
PenguinSlicer.", the whole sentence a link to the same documentation page, opened in a new tab,
with Download the sliced file beside it. That message is the wizard's, since no printer paired
is a state and not a failure. Pages loaded before the documentation site linked
[a page on GitHub](../docs/guides/how-to-pair-a-printer.md), which stays as a pointer to the
documentation page.

What happens when a code is typed into the form:

| What happens | What the user sees |
|---|---|
| The code is one a connector is showing | The form goes. A notification says "Paired with Shop H2S. Everyone in 6238 (Popcorn Penguins) can now send to it." The icon shows a grey dot and "…" until the connector first reports, within a few seconds (it offers its code every six), and then the printer's state. Meanwhile the page that paired asks for the printer's state every second, for half a minute at most, so the state shows within a second of the connector's report; other pages ask every ten seconds as always |
| No connector is showing that code | At once, in red under the field, printer delivery's sentence, of this kind: "No printer connector is showing that code right now. Check the code and try again in a moment." Every wrong code gets this one answer, whether it was mistyped, has run out or was already used, so that a guesser learns nothing from the answer. It is also the answer for a right code typed in the few seconds after the front server restarts, before the connector offers again, which is why it says "in a moment" |
| Too many wrong codes from this user | The field and the button are off, with printer delivery's sentence, of this kind: "Too many wrong codes. Wait a minute, then try again." The wait it names follows from printer delivery's limit, built at ten wrong codes a minute for each user |
| The group already has a printer paired | In red under the field, printer delivery's sentence, of this kind: "The configuration already has a printer paired, Shop H2S. Unpair Shop H2S in the printer details first, then type the new code." The form is offered only when no printer is paired, so a user meets this only when another page paired one a moment before |

**Unpairing.** At the bottom of the printer details, and nowhere else, whenever a printer
is paired, is a quiet link, **Unpair this printer**. It asks in a confirmation: "Unpair Shop H2S? Nobody
in 6238 (Popcorn Penguins) can send to it until it is paired again." with **Unpair** and
Keep. While a print that PenguinSlicer is following is going on the link is off, and one
line under it says why, "Shop H2S is printing; unpair it when the print has ended.", as a
line and not a tooltip, because touch shows no tooltip. The relay itself refuses an
unpairing then too, the recommendation of an item still open in
[printer delivery's guide](../delivery/README.md#unpairing-while-a-delivery-job-has-not-ended),
and a second page that asks all the same shows the relay's sentence under the link. When printer delivery refuses an unpairing because
there have been too many, the link stays off with that sentence until the wait it names has
passed, as the pairing form does.
After unpairing, the icon says No printer. Any user of the group may pair and unpair;
there are no permissions inside a group.

## When a user comes back

### Coming back to running work

A page that has lost what it had in memory (a refresh, a closed and reopened panel, a
laptop opened after lunch) loses nothing of the user's work, because the work is in
the browser's storage. A refreshed tab reads its own plate from there; a newly opened
tab or panel takes up the user's most recently used plate, of whichever configuration, if it
was used less than 12 hours ago and no other open tab holds it, and otherwise starts
with an empty plate
([What the browser keeps](#what-the-browser-keeps-and-why-it-is-the-record)). The page
then asks the front server what has become of the plate's slice, and from phase 5 of its
print, and opens where the user will want to be. The rows below are tried in order, and
the first row that applies decides.

| What the page finds | Where it opens, and what it says |
|---|---|
| The plate has a print, running, or ended and sent under the pairing that holds now (phase 5), and its sliced file is still kept | On the Send step. While it runs: "Back where you were. You had sent your plate to Shop H2S before you left; its progress is below.", which goes when the print ends. After it ended, however it ended: the card of the last print, first on the step. Send is enabled again for the same sliced plate while its sliced file is kept |
| Parts, and no slice yet | On the step the user was on (Parts, Settings or Layout), with the plate as it was. Nothing is said |
| The slice is waiting or running | On the Preview step, with its progress. A notification: "Back where you were. Your plate was still slicing when you left; see below." |
| The slice finished | On the Preview step, with the result: "Back where you were. Your plate was sliced and ready to send when you left." |
| The slice ended in an error | On the Preview step, with the failure's message, as if the page had stayed open |
| The slice is unknown to the front server and was submitted less than two hours ago: the slice service restarted | On the Preview step. The page sends the parts and the plate again by itself, and the slicing card starts from the beginning |
| The front server reports the sliced file expired, or the slice is unknown and was submitted more than two hours ago | On the step the user was on, with the parts, the layout and the settings as they were. If that step is the Preview or the Send step, the expired message stands in place of the result, with **Slice again**, and the page does not slice again by itself. From an earlier step, entering the Preview step slices, as for any plate not yet sliced ([A sliced plate that expires](#a-sliced-plate-that-expires)) |

The page tells the two "unknown" rows apart by the time it kept when it submitted, not by
anything the front server says. A print that ended belongs to the pairing it was sent
under ([The user's last print](#the-users-last-print)): when the printer has been unpaired
since, whether or not it has been paired again, printer delivery no longer reports that
print, so the first row does not apply and the page goes on down the rows as for a plate
never sent, usually to the Preview step with the result. A plate with a print is held by the first row for longer
than two hours from its slice, because a print keeps its sliced file until two hours
after the print ends. The front server's answer can take seconds when the connection is
poor; a plate the user changes while it is awaited counts as one with no slice yet, so
an answer that arrives late never shows the changed plate as sliced.

A stored plate therefore outlives its sliced file: the sliced file lasts two hours and
the plate 12 hours from its last use. The last row departs from the mockup, in which a
returning page whose sliced file has expired starts empty; here it never empties the
plate, since dropping work the user did not ask to drop is the greater surprise, and
outside Onshape the files would have to be found again.

Work does not follow a user to another computer or browser, where the wizard opens empty
([What the browser keeps](#what-the-browser-keeps-and-why-it-is-the-record)).

### The page reloading itself for a new version

Every answer from the front server says which version it is. A page that sees a newer
version than its own reloads itself, and the goal is that the page never refreshes under
a person who is looking at it or touching it. So it reloads at only two moments: when
the user moves between steps of the wizard, where the panel is redrawn anyway; or when
at least 120 seconds have passed since the user last interacted with the page (a pointer
movement, a key or a scroll). In either case it waits while a request of its own is
pending. An open progress stream does not count as a pending request, since the reloaded
page reconnects and is told the latest progress at once. Until it reloads, the older
page goes on working against the newer front server.

The page never reloads itself when the reload would lose work. A part whose bytes the
browser refused to store lives only in the page's memory, as its amber line says; when
the browser refuses its storage altogether the whole plate lives there; and when the
browser refused the last change to the plate, that change lives only there. While any of
these is so, the page stays on its version, however many moments come; so it does when it
cannot tell whether the work is stored. It reloads at the
first moment after the work is stored again, for example once the unsaved part is removed
or all parts are removed. A moment is still a move between steps or 120 seconds after the
user next interacts with the page, so a page that is left untouched once its work is
stored again waits for the user's next move before it reloads. A refresh by the user's own
hand still loses that work, as the amber line warns.

The page says nothing afterwards: no message, and no "Back where you
were", because the page notes in the tab's own storage that the reload was its own. The
reason for saying nothing is that the project is deployed many times a day, so a message
at each reload would be noise about something the user can do nothing with, and the
standing requirement is that a deploy interrupts no user. The page
reopens on the step it was on, in advanced settings if advanced settings was open, with the parts,
the layout, every change, a running slice's progress and a print's progress as they were.
One step is the exception: a page on the Send step with no sliced plate of the plate as it
stands has nothing to send, so it reopens on the Preview step, which slices it.
What starts afresh is only what lived in the page's memory: advanced settings' sections and
setting groups are all open again, the 3D views return to their starting camera, the
selection on the Layout step is cleared, the layer bar is back at the top layer, and open
joined boxes and notifications are closed. That list is the cost of a deploy to someone
working, and it is why the list of things kept only in memory must stay short.

### The user's last print

When the user's own print ends, the page says how. On the Send step it is the **card of the
last print**, the first thing on the step, above the Send of the same plate or of a new one
([After Send](#after-send)), since how the print went is what a user coming back to the step
looks for first. When the user comes back to the wizard on another step, one line says it on
whichever step opens, until the user leaves that step: "Your print finished at 11:25 am.", the
**last-print note**. Both go when the user sends another plate or when the news window, 12
hours, has passed since the print ended, whichever comes first
([The last print's ending](#the-last-prints-ending)). Both say the end in its honest form:
"at 11:25 am" when PenguinSlicer saw the end as it came, "between Sat 6:30 pm and 9:00 am"
or "before 9:00 am" when it learned of it after a silence; for a span the 12 hours are
counted from its start. They also go when the page sees the
printer unpaired: a print belongs to the pairing it was made under, so after a new pairing
neither the card, the note nor the printer details describe a print of the earlier one. The page that
saw the unpairing drops them at once; for a page opened only after a new pairing, printer
delivery leaves the earlier pairing's print out of what it reports, and does so with no printer
paired too. A print that ended in any other way, failed, stopped, or ended while the printer
waited, is the same card, or the same one line, saying how it ended, as [After Send](#after-send) shows,
with the same twelve hours; the returning page opens on the Send step for it while the pairing it
was sent under holds. The printer details tell every user of the group the same ending, as
[The last print's ending](#the-last-prints-ending) says.

## What the browser keeps, and why it is the record

The browser's storage is the record of a user's parts and plate; nothing on a server is.
This is the choice the rest of the design leans on. It means neither server needs a
database or a table of sessions, a restart of either server touches no user's work, and a
user's models rest outside their own browser only as short-lived copies.

**A plate for each tab.** A user may have several tabs open, in a browser or in Onshape,
and each works with its own plate without affecting the others: a part added in one tab
never appears in another, and one tab never writes over another's work. The price is
storage, up to a full plate for each tab, and it is accepted. What a stored plate holds:

| What the page keeps for a plate | Kept until |
|---|---|
| The parts: each part's file exactly as it arrived, with its name, its units and its hash (the SHA-256 hash of its bytes, by which the slice service knows the part) | The plate is dropped, or the user removes the part |
| The layout: where each instance sits and how it is turned | The plate is dropped |
| The chosen settings: the filament, the profile and every change. The filament and the profile are kept by name and by the identifier the configuration gives each, so a filament or profile the group renames stays chosen | The same |
| Which slice is the plate's, and when the page submitted it | The same |
| The step the user is on | The same |
| The group the plate was made in, and the user it belongs to | The same |
| From stage 2, the plate's target (a printer, with its name and model, or a printer type) and the nozzle chosen, so a plate taken up again knows its size before the printers are read, with whether that nozzle is still only preselected, so that it goes on following the printer after a reload | The same |

Beside the plates the storage keeps one small choice of the user's: how STL files are
read. The last printer is kept by the front server, not here. The storage also keeps,
for the news window (12 hours), the printer's endings whose badge this browser has drawn and
those the user has seen, each for its group and printer, so that seeing an ending in one tab
takes its badge away in every tab ([The last print's ending](#the-last-prints-ending)); a
different user signing in clears them with the plates.

**Which plate a tab shows.** A tab keeps its plate through a refresh and through the
page reloading itself. A newly opened tab, or a panel opened again, shows the user's most
recently used plate, of whichever configuration, if that plate was used less than 12 hours ago
and no other open tab holds it; otherwise it starts with an empty plate. So a user who
closes the panel and opens it again finds their plate, and a user who opens a second tab
beside the first gets a new plate there. The tabs know which plates are held through a
lock that the browser itself releases when a tab closes or crashes, so a tab that died
never holds a plate for ever.

**When a plate is dropped.** A plate in the browser's storage that no tab holds and that
has not been used for 12 hours is dropped; a plate that an open tab holds is not dropped
under it. A plate is also dropped when the user presses Remove all parts in its tab, and every plate is cleared when a different user signs in at the
browser ([Signing in](#signing-in)), the plates other open tabs are showing included,
since they are the previous user's work. A stored plate the page cannot read, one that
is damaged or was written wrongly, is dropped rather than opened, unless a tab is showing
it, and the wizard reports it. The 12 hours are longer than the two hours a sliced
file lasts, so a plate can outlive its slice, and then needs only slicing again
([A sliced plate that expires](#a-sliced-plate-that-expires)).

What lives only in the page's memory starts afresh on a reload: which of advanced settings'
sections are open, the cameras, the selection, open joined boxes and notifications; and, from
stage 2, the configuration area and what is typed in it, a printer's serial number, IP address
and access code while its screen is open, and the sliced plates for printer types other than
the plate's own.

Three consequences follow, and each is deliberate.

- **A refresh keeps the work.** It has to: the page reloads itself after every deploy, so
  a refresh that dropped the plate would lose work several times a day. A refresh keeps its
  checks too: on the Layout step the stored plate is checked again before the step says it
  fits.
- **Work does not follow the user to another computer or browser.** There the wizard
  opens empty. The parts and the layout live in one browser's storage, so no other
  browser could show them, and neither server keeps a list of who has which plate. The
  same holds between Onshape's panel and a browser tab on one computer, whose storage is
  kept apart. That is the price of having no database, and it is accepted.
- **The slice service's copies can always be made again.** The slice service keeps each part for
  two hours after its last use, as a cache, and forgets all of them when it restarts.
  Whenever it no longer has a part a plate names, it says which, and the page sends those
  parts again from the browser's storage and submits the plate again. The user sees
  nothing of it.

**Each part is sent once, when it is added,** and from then on is named by its
hash. On the Preview step the page sends only the
plate configuration, which names each part by hash and carries no files. So slicing
again after moving a part or changing a setting uploads nothing, and a part that cannot be
sliced is found when it is added.

**The page never stores a sliced file and never sends one.** It fetches the sliced file
through the front server each time it needs it, for the preview and for the download. A
printer therefore only ever receives a file the slice service made; nothing a browser
could alter is ever printed.

The storage must hold the most a plate can use, 25 parts of up to 7.5 MB each, for each
tab's plate. When the browser refuses to store a part, because the site's allowance is
full, the part is still added and can be sliced, with an amber line on its row: "This
part could not be saved in this browser, so a refresh will lose it." The refusal is
reported to the server's log
([What the wizard reports about itself](#what-the-wizard-reports-about-itself)). When
the browser has cleared the storage, which it may do when the disk is short, the wizard
opens with an empty plate. How often either happens is unmeasured
([Whether the browser's storage reliably holds a full plate](#whether-the-browsers-storage-reliably-holds-a-full-plate)).

## How it does the hard parts

Orca Slicer has a tool for each of the three geometric jobs below, and Orca is the
reference for how they behave
([The mockup, this guide and Orca](#the-mockup-this-guide-and-orca)). None of its code
can be taken over, because of its licence, and no JavaScript version of these tools
exists under a licence PenguinSlicer could use. So all three are written fresh: an
implementer may read Orca's source to understand a method, and writes PenguinSlicer's
own code for it. This is the wizard's largest piece of new engineering and its least
proven; see [The risks to try first in phase 2](#the-risks-to-try-first-in-phase-2).

### Keeping the page answering

Nothing the wizard does holds the browser's main thread, the one thread on which a page
draws and answers the pointer, for more than 250 milliseconds: on any step, with any
plate up to the limits, judged on the machine without a graphics card named under
[How well it must do it](#how-well-it-must-do-it). A quarter of a second is about where
a pause starts to read as a frozen panel.

The design that makes this possible is a **worker**: a second thread the browser gives
a page, which computes without drawing. By design, a worker does anything that reads or
works with the internals of an STL file or of a sliced file's paths:

- reading a part for drawing;
- finding the faces a part can lie on;
- auto-orient;
- Arrange;
- the placement check on a full plate;
- preparing a sliced file for the Preview step.

The main thread keeps only drawing and the user's gestures. Hashing a part does not need
a worker, since the browser already does it off the main thread. What this costs: every
result arrives a moment after it was asked for, so each of these jobs needs a state for
"not yet" (a part's row without its picture, an instance selected before its patches
appear), and a part's geometry is handed between two threads, which the page's memory
target has to allow for.

If the worker's own code fails on a plate, which is a defect in the wizard, the
notification is a failure of the service and says the service's words, "Something went
wrong inside PenguinSlicer.", with the remedy "Tell PenguinSlicer developers what you were
doing when it happened.", and the failure reaches the server's log. Reloading the page may
mend it, and loses nothing, because the parts, the layout and the settings are in the
browser's storage
([What the browser keeps](#what-the-browser-keeps-and-why-it-is-the-record)).

### Reading a part without changing it

The browser reads a part's file to draw it, to measure it and to lay it out. It never
changes the file's bytes: what it keeps and what it uploads is the file exactly as it
arrived. The part's units travel beside the file as a label. For its own drawing and
measuring the page multiplies an inch part's coordinates by 25.4, in memory only; the
slice service alone applies the scale to what is sliced, and uses the units in its checks
when the part arrives.

The reason is that a part is named by the hash of its bytes: a browser that rewrote a
file to convert its units would hold a different part from the one the slice service
checked. The rule and its reasons are the slice service's, in
[its guide](../slice/README.md#units).

### Finding the faces a part can lie on

The approach is the one Orca's "lay on face" tool uses, described in
[the note on hull faces](../docs/research/2026-11-21-lay-on-face-hull-faces.md), with two
rules of PenguinSlicer's own for round parts.

1. **Wrap the part in its convex hull.** A rigid part can only rest on a face of its hull,
   so the hull's faces are the complete set of candidates. The hull bridges holes and
   hollows, which is right: a bracket rests on the rim of a pocket, not in it.
2. **Join the hull's triangles into flat faces,** spreading from each triangle to its
   neighbours whose direction matches the first triangle's within a fraction of a degree.
   Comparing with the first triangle, not the neighbour, stops a gently curved strip from
   creeping into one face.
3. **Drop the faces nobody would choose:** those under 5 mm², those with a sliver corner,
   and all but the 254 largest.
4. **Drop the facets of round sides.** A cylinder's side is hundreds of narrow flats, each
   of which passes step 3. A face is left out when a neighbouring hull face bends away from
   it by less than 20 degrees and is at least half its size, which is the mark of a facet
   among its like. A flat face beside a chamfer keeps its patch.
5. **Drop the faces on which the part would have no first layer.** A hull face that bridges
   a hollow can meet the part only along the hollow's edges. Laid there, the part touches the
   plate along those edges, its first layer is strips narrower than one printed line, and
   Orca refuses to slice it. A face is left out when the part's own faces on the plate add up
   to less than a hundredth of a square millimetre and no line of the first layer, 0.62 mm
   wide, fits in the part's outline 0.15 mm above the plate. These are the slice service's
   own rule and figures for saying that a part touches the plate only along an edge, so the
   wizard offers no hull face the slice service would refuse for that reason with the
   default first layer. Which side of the outline is the part is found as the slice service
   finds it, by counting the outline's crossings, not from the direction the part's file
   says each triangle faces, so a part exported inside out, which the slice service slices
   with a warning, loses the same faces. The outline is joined into closed loops as the slice
   service joins it, and a loop left open by a triangle missing from the file, or broken by
   one written twice, is no part of it for either, so a damaged file loses the same faces in
   both. The search costs in proportion to the outline, also for a part whose sides are cut
   into thousands of thin strips. The rule is not applied to the bounding-box patches of step 6, and a
   face it drops does not count as covering a side, so a side left empty gets a
   bounding-box patch, which can itself rest on edges: a bar shaped as a twelve-pointed star,
   whose every long hull face spans two sharp tips, loses those twelve faces and is offered
   four bounding-box patches across its sides that rest on tips too. A hull face
   across a hollow whose rims are rounded is kept: the part touches along lines there too,
   but is millimetres wide a little above the plate, and Orca slices it. The first layer is
   the default process's, since the faces are found once for each part whatever the
   settings.
6. **Add bounding-box patches where steps 4 and 5 left a direction empty.** For each of the six
   sides of the part's bounding box, if no kept face points within 30 degrees of that
   side, the side itself gets a patch, and a click turns the part to rest that way. Thirty
   degrees is the half-angle of a hexagon, so a hex shaft, whose flats are 60 degrees
   apart, rightly gets none and lies on a flat; half a degree more is allowed for
   rounding, so that flats exactly 30 degrees off count as covering the side. The rule
   also gives patches on the two ends of a slanted part such as the Shooter Hood Rib.
   Stood on such an end the part is too tall for the printer and gets the usual message;
   the end patches are kept all the same. The angle is a starting point to be tuned on
   real parts.

A click turns the instance by the shortest rotation that points the chosen face straight
down, keeping its turn about the vertical. The faces are found once for each part and turn
with it, so turning an instance costs nothing.

Trying the steps on the robot's real exported parts (the second trial, below) showed
three things the mockup's parts never had, and the rules handle each. A flat face of
an exported part can come out of the hull as one large piece and a few thin strips a
tenth of a degree off it, where the corners of a fillet sit a thousandth of a millimetre
above the face; anything lying within a hundredth of a millimetre of a larger face's
plane is part of that face. A round side whose facets are unequal, or have slivers
between them, is treated as one round side: a face is judged against
every face it reaches across shallow bends, not only its direct neighbours. And a part
made of a block on a slightly smaller block has, on each side, its real flat face and,
three degrees from it, a hull face of the same size bridging down to the lower block, so a
face of the part's own surface of at least 25 mm² is never dropped on account of a
neighbour that only bridges a hollow or a step.

The real Orca checks the result, in a test and never while a user works: every face the
wizard offers on each of the robot's eight real parts is written down as one pose, and the
slice service's check against the real Orca slices each one alone and requires every one to
slice. Before step 5, Orca refused one of the 60 faces then offered, a large face of Elevator
Block Bottom Inner across a pocket. Step 5 drops that face and three more on the three
elevator blocks, which Orca still slices but with a first layer narrower than one line across,
and keeps 17 other faces across the blocks' pockets that rest on rounded rims and slice. All 56
faces offered now slice. Whether the wizard offers every face a person would want is not
something Orca can tell; the second trial's pictures are for a person to judge that.

Each patch also carries the test of whether the part would tip over on it, which Orca's
tool lacks, using the test auto-orient already makes. It is not used to hide patches: a
printer's plate holds the first layer whichever way the part's weight falls, and hiding
the faces a part would tip from removed four real flat sides of one of the robot's parts.
Three cases are still not handled, and none of the robot's parts kept in the repository
has them: a round side cut into fewer than 18 facets, which bend more than 20 degrees
apart; a part modelled at an angle to its axes, whose bounding box does not meet its
rim square; and a part whose hull faces on one side all rest on edges, such as the star
above, which is offered bounding-box patches there that rest on edges too, and which the
slice service then refuses with its message that the part touches the plate only along an
edge.

What the approach costs: making the hull dominates. The hull is made by a method that
keeps, for each of its faces, the corners outside it, so the time grows little faster
than the part's detail: finding the faces of a part of 150,000 triangles, near the largest allowed,
takes about a quarter of a second in the worker, and of the robot's real parts at most a
tenth; the test for a first layer (step 5) adds a little to that, as it reads the whole part
once for each face found. Since auto-orient finds them when the part arrives, selecting an instance only
fetches patches already found, in a few milliseconds.

### Choosing how a part lies: auto-orient

Auto-orient scores every way a part can rest and takes the best. The candidates are the
faces found above, and the part as modelled. A candidate counts only if it is stable (the
part's centre of mass, dropped straight down, lands inside what touches the plate) and at
least 25 mm² touches the plate. Each is scored by a cost, lower being better: the area
that would hang over air, divided by the area touching the plate, plus a small charge for
height, and a large penalty when almost nothing touches. In words: prefer a wide footing,
little overhang, and lying low.

It is a small score of PenguinSlicer's own, and it is known to be blind in three ways.
It knows nothing of load, so a tall standoff whose strength runs along its length may be
laid on its side; it has no notion of which faces are for show; and a part that needs
supports whichever way it lies still gets the least bad answer with nothing said. That is
why laying a part down by hand must stay one click. A part with no candidate at all, such
as a sphere, stays as modelled, and so does a part that lies as modelled within 5% of the
best cost, so that a part is never turned over for a difference nobody would see (a
round hub whose two ends were cut a little differently). It runs once for each part when
the part arrives; in the worker in Chrome, on the machine without a graphics card, a part
of 150,000 triangles lies its best way about a quarter of a second after its file is
read, and each of the robot's real parts in under a fifth of a second.

### Arranging the plate

Arrange places each instance's footprint, as it lies and as it is turned, and never turns
one. It packs the footprint as Orca does, grown by the spacing. Two simple packers run and the better result is kept:

- a **shelf packer** takes the instances largest first and puts each at the first free spot
  scanning from the front-left corner, then slides the group to the plate's middle;
- a **pile packer** takes them largest first and tries every free spot on a 5 mm grid,
  scoring each by how small and square the pile stays and how near the plate's middle it
  is, then refines the best at 1 mm and centres the pile.

The result that leaves fewer instances beside the plate wins, the smaller pile breaking a
tie. Instances that fit nowhere wait beside the plate. The pile sits in the plate's middle
because that is where the bed heats most evenly. On a printer that keeps a corner of its plate
clear, no packer uses that corner, and a pile so large that the middle would bring it there
stops short of the middle.

What it costs: because it packs footprints, a curved or L-shaped part takes up its
hollow side too, so Arrange never tucks one L into another or one curved rib inside the
next. The placement check measures shadows, so a user can nest by hand what Arrange
does not, and the plate passes. Arrange packing shadows is future work in
[the plan](../docs/plans/penguin-slicer-plan.md), a much larger piece of work than packing
footprints. The two packers read a map of the plate in half-millimetre squares, each
marked where an instance's footprint and half the spacing take room, so an arranged
plate always passes the placement check, since a shadow lies inside its footprint,
with at most about a millimetre more between instances than the spacing asks. In the worker in Chrome, on the machine without a graphics card, Arrange
of 150 instances takes well under a tenth of a second: 150 small spacers all fit, and of
a mix of 150 of the robot's real parts, 104 fit and the rest wait beside the plate.

The **placement check** that colours the instances in trouble and writes the step's
messages applies the same three rules the slice service applies when a plate arrives
(3 mm inside the edge, the height limit, the spacing between shadows). It runs as
the user drags, so it must be fast enough to run on every movement with 150 instances on
the plate. The wizard's check and the slice service's must agree: a plate the wizard shows
green and the slice service then refuses is a defect in one of them. Each measures the
instances' shadows in its own code, so the two are kept in agreement by one shared set of
plates, some just passing and some just failing, among them nested corners, a part in a
ring's hole and two shelves overhanging towards each other, that both components' tests
run
([the slice service's guide](../slice/README.md#shared-plates-for-the-two-placement-checks)),
and the wizard's check gives exactly the expected answer on every one of them.

A shadow is costly to measure, with up to 157,284 triangles in a part, so the work is
split by how often it is needed. The first time an instance of a part comes within the
spacing of another instance's footprint, the worker works out that part's shadow as it
lies, once: from its triangles it keeps only the edges on the shadow's outline, from a few
dozen to a few thousand, and a quick way of asking whether a point is inside. That takes
under a tenth of a second for each of the robot's real parts and about a quarter of a
second for the largest part allowed, in the worker, never holding the page. After that, a
check compares only pairs whose footprints come within the spacing, and only the shadows'
edges near each other; two shadows are also tested for one lying wholly inside the other,
which no edge would show. On a plate
of 150 small L-shaped parts nested by hand, a hundred nested pairs measured at every
movement, each check answers in about 7 milliseconds, as on the plates of parts side by
side; the real parts' mix answers in about 40 milliseconds, most of it carrying the plate to
the worker and back.

### The layer preview, as a requirement

This guide says what the layer preview must achieve and not how. The method is found while
building, because the mockup's method is known not to be good enough and no better one has
been tried.

**What is required.** Orca makes the sliced file; the wizard shows that file's own
toolpaths, and the user inspects them layer by layer, with the appearance set out under
[The result](#the-result). Four things are required of the implementation beyond the look:

1. **A frame rate, with a graphics card and without.** In Chrome, at least 30 frames a
   second on a machine with a graphics card and at least 10 on one without, where the
   browser draws 3D in software, while the view is turned or the layer bar dragged, at
   the largest plate the wizard allows. A simpler look is allowed while the view is
   moving, provided the four colours hold; the full look returns when it comes to rest.
   The figure without a graphics card is measured in the container the project's agents
   work in, an aarch64 Linux machine with no graphics card; the figure with one is
   confirmed in Chrome on the owner's Mac.
2. **A view that draws again after the browser loses its 3D drawing context,** in every
   3D view of the wizard (the parts' pictures, the Layout view and the layer preview),
   without a reload.
3. **No combs and no show-through at any viewing angle,** as the appearance rules say,
   once the view is at rest.
4. **Proof by test renders, judged by a person.** Test renders are made of real sliced
   files (several plates, supports on and off, several layer counts, several viewing
   angles including edge-on and zoomed in). Whether the preview looks right is judged by
   a person looking at the renders one by one, when the preview is first built and
   whenever its drawing code changes; the automated tests only catch a badly broken
   preview ([How it is tested](#how-it-is-tested)).

Like the Layout view, the layer preview draws nothing while it is out of sight, on another
step: what it had left to draw waits until it is shown again. Drawing on behind a hidden view
gives the computer's graphics work for nothing.

**The sizes it must handle.** The heaviest plate the Popcorn Penguins print has about a
million lines of printer instructions, in an 8.8 MB sliced file. A plate of twelve of the
robot's largest block gives a 10.8 MB sliced file, and 14.1 MB with supports on. These
sizes are in megabytes of 1,000,000 bytes, as they were measured; in PenguinSlicer's
megabyte of 1,048,576 bytes the largest, 14,129,734 bytes, is 13.5 MB
([the rule for sizes](../contracts/README.md#sizes-a-user-reads)). The wizard allows 150
instances on a plate.

**What is known about the cost.** Drawing every toolpath as a flat strip, the one method
tried, took many seconds a frame on a machine without a graphics card and showed the
combs and show-through of requirement 3 on a machine with one. The first trial of phase 2
found a way that meets the frame rate without a graphics card on the heaviest real plates,
with the required look at rest and a coarser one while moving
([The risks to try first in phase 2](#the-risks-to-try-first-in-phase-2)); the Preview step
is built on it.

## What the wizard asks of the front server

The wizard talks to nothing else, so this is everything it needs from outside. The exact
requests are fixed in [their contract](../contracts/wizard-front-server.md), which is
written in full. In words:

- **Who the user is, their configurations by name, and their last printer,** to tie the stored
  work to its user, to head the menus and to start a new plate; a way to make the trip to Onshape and come back to the same step; outside
  Onshape, a way to sign out. The front server reads a user's groups again itself, so
  the wizard never asks for that.
- **The configuration in use,** whole and always usable: the built-in default with
  the group's differences laid over it, with the group's name and a mark that tells the page
  whether anything changed since its last read, each time the page reads it. Where the saved
  differences cannot be used the front server serves the built-in default alone in their
  place.
- **Orca's catalog for that configuration,** for the printer the page slices for: for each
  filament of the configuration, the filament profile that fits the printer, the Orca print
  settings each Layers names, and their values, so that the page can work each profile out
  for the printer. It is passed through from the slice service, and acts for no group.
- **To take one part,** check it and answer with its hash, its measurements and any
  warnings, or with the reason it cannot be used.
- **To take a plate configuration,** with the plate it belongs to, the value the page
  made for this submission and the identifiers of the configuration's filament and profile,
  which the front server writes into its log, and answer with the slice it started, or for a repeat with
  the first attempt's slice; or with the list of parts it no longer has; or that there
  is no room to wait; or that the slice service is stopping.
- **To report a slice's progress** as it happens, over a connection the page can drop and
  reopen at will, with the latest report sent at once to a page that connects late; for a
  waiting slice, how many are ahead of it; and at its end, that it finished, or the error,
  or that a later slice of the same plate replaced it, or that the slice service was
  asked to stop. There is no request to cancel a slice.
- **To answer what became of a slice** the page kept note of, for a page coming back.
- **The sliced file and its summary,** for as long as the sliced file is kept, with the
  moment at which the front server will refuse it as expired. A sliced file is at most
  50 MB.
- **The table of settings,** as the slice service supplies it, with each printer and nozzle
  of the catalog and its plate, when the page opens.
- **Its version on every answer,** so an older page knows to reload, and a page knows a
  configuration from an older front server during a deploy.
- **To take the wizard's reports about itself,** of failures in the browser and of how
  fast it draws, and write each to the log
  ([What the wizard reports about itself](#what-the-wizard-reports-about-itself)).
- **From phase 5:** the printer's state and its name, with who sent the plate that is
  printing, a one-line description of it, how the last print ended and when, and how long
  a silent printer has been silent; the user's own print, for a page coming back; and to
  send, cancel a send, stop following (accepted from the sender of the print only), pair
  and unpair.
- **From stage 2 of the plan before other Onshape groups:** a save of the configuration
  that refuses a save made on an older read, and tells who saved last and when; a check of a
  profile's changes against a printer type and nozzle; the list of the printers of all the user's configurations, and the printer types for download of each, with
  its printer connectors, the additions in hand and the printers removed, each printer with its
  model's standing, its nozzles and, for a sliced plate, whether it can take it; to pair, rename
  and remove a printer connector; to add, change and remove a printer; a printer's serial number,
  IP address and access code asked of its printer connector for its screen, never kept by the
  front server; a send naming its printer. Against a front server of before, the page reads the
  one printer it offers as a list of one.

Three rules bind every one of these. Every failure arrives in one shape, the
[error report](../contracts/error-report.md), whose sentences for the user were written
by the component that failed and are shown by the wizard as they are, and whose internal
detail the wizard never shows
([Who writes the sentences of a failure](#who-writes-the-sentences-of-a-failure)). Every
request can safely be sent twice, because the page retries: a send repeated because its
first answer was lost must not start a second print. Such a repeat is answered with the
delivery job already under way, the recommendation of an item still open to the owner in
printer delivery's guide, and what is built
([A send repeated while its delivery job is live](../delivery/README.md#a-send-repeated-while-its-delivery-job-is-live)).
And a page loaded before a deploy
must keep working against the front server deployed after it, until it reloads.

**What the other components do not provide yet,** and the wizard as designed needs. Every
ask of phase 2 is built by the component it was asked of: the moment a sliced file expires,
the requests for the wizard's reports about itself, the sign-in trip of the
development identity, the default configuration in place of one that
cannot be read, no request to cancel a slice, a slice replaced only by the same plate's
later slice, the report of a slice service asked to stop, the submission's own value, the
answer while the slice service is stopping, the slice ended over 50 MB, units for each part,
the general turn of an instance, the table of Orca's settings with every setting it accepts
as a change, Orca's own sentence under Details, the shared plates of the two placement
checks, "print the rest later" in the slice service's sentences, and a slice that runs on without its
page. What is left is in the table, each with the phase or the known future work it belongs
to.

| Needed | From | For |
|---|---|---|
| Outside Onshape, a sign-in with Onshape that lasts thirty days from its last use; inside the panel, the Connect button with its small window and a sign-in that lasts as long as Onshape's | The front server, phases 3 and 4 | [Signing in](#signing-in) |
| Signing out, outside Onshape | The front server, phase 3 | [Sign-out](#sign-out) |
| A user's groups read again from Onshape by the front server itself: at every sign-in with Onshape, and again after 30 days | The front server | [The configuration in use](#the-configuration-in-use) |
| The printer's own name, sent by the connector when the printer is paired | Printer delivery, phase 5 | [The printer-status icon](#the-printer-status-icon) |
| A request to stop following accepted only from the sender of the print | Printer delivery, phase 5 | [A print that has gone quiet](#a-print-that-has-gone-quiet) |
| Whether Onshape tells a panel the user and the company | The Onshape integration, phase 4 | [To be confirmed inside Onshape, in phase 4](#to-be-confirmed-inside-onshape-in-phase-4) |
| Who sent a print, a one-line description of the plate, when the last print ended and who sent it, the layer of a failure | Printer delivery, phase 5 | The printer details, the print card of another user's print, the last-print note |
| The signed-in user's own running print and last print | Printer delivery, phase 5 | A page coming back |
| The time a connector went silent, kept across a restart of the front server | Printer delivery, phase 5 | "No news from the printer connector for 7 minutes." |
| A print started at the printer reported as a print with no sender | Printer delivery, phase 5 | The print card of a print started at the printer |

## How well it must do it

Every figure the wizard is held to, what it protects and where it comes from. "Set here"
means the figure is this guide's own target, with what has been measured said beside it;
"someone else's" means the limit belongs to another component and the wizard only has to
respect and explain it.

Two machines are named in the table. The **machine without a graphics card** is the
container the project's agents work in, an aarch64 Linux machine on which Chrome draws
3D in software; it is the worst case that exists in practice (remote desktops, virtual
machines, blocked graphics drivers), and it is where figures are measured. The **machine
with a graphics card** is the owner's Mac, in Chrome, where the figures with a graphics
card are confirmed.

The figures measured on "the largest part allowed" were measured on a part of 150,000
triangles. The limit is 157,284 triangles, 4.9 percent more, so that a part's two limits
meet at 7.5 MB; by the owner's decision the measurements are not run again for so small a
difference, and each figure names the 150,000 it was measured at.

| Requirement | Figure | What it protects | From | Checked by |
|---|---|---|---|---|
| Narrowest panel | 320 px, with no sideways scrolling and nothing cut off | Use in Onshape's panel at its narrowest | The plan. Met by the panel as a whole on every step, at 320 px and at one pixel either side of each width where the layout changes; each step's contents at 320 px in its pictures beside the mockup's and in its browser tests, with no sideways scroll | Every screen rendered at 320 px and looked at |
| Tooltip delay | 150 ms; printer details close 300 ms after the pointer leaves | Help that arrives while the user still wants it, without flicker | Accepted in the mockup. Met for the tooltip and for the printer details, which open after the same 150 ms of rest | A test with a clock the test moves |
| Quiet retrying | 20 seconds | A deploy's gap passing unseen | The architecture. Met | The same |
| Retrying in all | 300 seconds, waits growing 1.414 times from 1 second to a ceiling of 60 | A long outage ending in a clear answer rather than a frozen panel | The architecture; the waits the policy of Sun 2026-12-06. Met | The same |
| No sequence fast for long | One failing request makes at most 12 attempts in any 60 seconds, whatever else happens on the page | A loop like the one of Sun 2026-12-06, a failing click sent again about every two seconds | The policy of Sun 2026-12-06. Met | A test with other requests answered every second and Try now and Try again pressed every second |
| A request that costs a call to Onshape | At most three tries that reached the server, whatever their failure; a try lost before the server, or refused for too many requests, does not count | The yearly allowance of calls | The policy of Sun 2026-12-06. Met | A test of each kind of failure, counted and not counted |
| One attempt of a request | 15 seconds for the answer to begin (60 for adding a part), and the same for any silence while the rest arrives; an answer that keeps arriving has no limit on its length | A stalled answer being tried again, while a sliced file of up to 50 MB still downloads on a slow connection | Set here. Met | A test with a clock the test moves, the answer arriving in parts |
| Sending a part | The whole part within 60 seconds: about 1 Mbit/s of upload speed for a part of 7.5 MB | Adding a part not hanging on a lost connection | Set here. Not met below that speed: the largest parts cannot be added, since a browser does not tell the page how much of an upload has gone | Arithmetic from the two figures; unmeasured on a real connection |
| A progress stream treated as failed | After 20 seconds of failing to reopen, or after 45 seconds open with nothing carried | A card never looking current when the server is lost | Set here; 45 seconds is three times the fifteen at which the front server keeps a stream alive | The same |
| The main thread held | Never for more than 250 milliseconds, on any step, with any plate up to the limits, on the machine without a graphics card | A panel that never reads as frozen | Set here. Measured in Chrome's engine on the machine without a graphics card: reading a part and drawing its picture, at most 12 milliseconds, the largest part allowed included; a malformed file of the largest size, under 250 milliseconds to its notification; dragging an instance on the Layout step at 150 instances, missed: 0.28 to 0.29 seconds on the robot's real parts, at the press that starts the drag, 0.21 to 0.23 on 150 small spacers and under 0.1 on 150 of the largest part, in three runs on a quiet machine; on a machine shared with other builders, in six runs on Wed 2026-12-02, 0.27 to 0.46 on the real parts, 0.22 to 0.27 on the spacers, 0.22 to 0.26 on 150 small L-shaped parts nested by hand and under 0.1 on the largest part; the layer preview of the heaviest plate, missed in two runs of five: at most 0.16 to 0.34 seconds a run, over loading the file, turning the view and dragging the layer bar | Measured by the page itself in tests and in real use ([What the wizard reports about itself](#what-the-wizard-reports-about-itself)) |
| A part's row says it is slow | After 4 seconds | Knowing the click registered | Accepted in the mockup. Met: the code that makes every request tells the part's row at that moment, and the row says so | The same |
| One part | 7.5 MB (7,864,320 bytes), 157,284 triangles | The slice service | Someone else's | A file one byte over is refused with the sentence above |
| Different parts on a plate | 25 | The slice service's disk | Someone else's | A twenty-sixth part |
| Instances on a plate | 150 | The slice service | Someone else's | A hundred-and-fifty-first instance |
| Storage in the browser | 25 parts of 7.5 MB for each tab's plate | A full plate surviving a refresh | Follows from the two limits. Met for one tab in Chrome's engine on the machine without a graphics card, nothing refused; several tabs at once, and Chrome on the Mac, unmeasured | A full plate stored, the page reloaded |
| A stored plate | Dropped after 12 hours unused, once no tab holds it | The storage not filling with plates nobody will open again, and yesterday's plate not greeting today's user | Set here. Met | A test with a clock the test moves |
| Faces found for a part | Patches appear within 100 ms of selecting an instance | Selecting feeling direct | Set here. Met: about a millisecond for the largest part allowed, its faces found when it arrived; about a quarter of a second (0.24 s) to find them from nothing | Timed on the real exported parts and the largest part allowed, in Chrome on the machine without a graphics card |
| Auto-orient | A part lies its best way within one second of arriving | Parts arriving laid down, not jumping later | Set here. Met: at most 0.24 s for the largest part allowed as tried (a round hub of 150,000 triangles), and 0.15 to 0.67 s for it when measured again in Chromium on a machine shared with other builders, the slowest run a spike of that machine; at most 0.17 s for a real part. A part as large on which step 5 drops faces costs more, since the test for a first layer reads the whole part once for each face it drops: a twelve-pointed star bar of 144,000 triangles, its sides cut into thousands of thin strips, took at most 0.49 s on Node and 0.37 s in Chromium, an L-shaped bar as large at most 0.3 s on Node and 0.23 s in Chromium but for one run of twelve at 0.94 s, and a saw-toothed bar as large at most 0.33 s on Node and 0.55 s in Chromium | The same |
| Arrange | Under 2 seconds for 150 instances | A button that feels like a button; anything longer would need progress and a way to cancel | Set here. Met: at most 0.03 s for 150 small spacers, all placed, and 0.044 s for a mix of 150 real parts | The same |
| The placement check | Keeps up with a drag, with 150 instances on the plate | The instances in trouble turning red while the user moves things | Set here. Met, measuring shadows: in Chrome's engine on the machine without a graphics card, each check during a drag answered in a median of 7 ms on 150 L-shaped parts nested by hand and 9 to 17 ms on the plates of parts side by side (about 40 ms on the real parts' mix, most of it carrying the plate to the worker and back), against a frame's 100 ms at 10 frames a second. The one slower answer is the first after an instance comes near another of a part whose shadow was never needed: up to a quarter of a second for the largest real or test part measured, once for each part and way it lies, in the worker, never holding the page; made-up parts at the size limit, built to be hard (a comb of thousands of thin teeth, a column with uneven walls), take 1 to 2 seconds for that first answer | Timed by the Layout view's measure in Chrome, and a test comparing every distance with the definition |
| The Layout view | At least 30 frames a second while an instance is dragged or the view turned, on the machine with a graphics card, and at least 10 on the one without, at the largest plate allowed: 150 instances of parts of up to 157,284 triangles (measured at 150,000) | Dragging an instance feeling joined to the hand | Set here, the same figures as the layer preview, since the same hand does the dragging; a coarser look is allowed while the view moves. Measured without a graphics card, in Chromium: 150 instances of the robot's real parts dragged at 16 to 21 frames a second (a turn draws a frame only when it moves by a whole degree, so frames a second do not measure a turn; its frame times and the hold do), 150 of the largest part allowed dragged at 14 to 42, and 150 small L-shaped parts nested by hand at 52 to 54; with a graphics card, unmeasured: in first testing on Wed 2026-12-02 the owner found the Layout step "very good" in Chrome on a MacBook Air, with no figure, so the 30 frames a second at 150 instances is still unmeasured | Timed in Chrome on both machines, and reported by the page in real use |
| The layer preview | In Chrome, at least 30 frames a second on the machine with a graphics card and at least 10 on the one without, while the view is turned or the layer bar dragged, on a 14.1 MB sliced file and on a plate at the 150-instance limit; a simpler look allowed while moving | Inspecting a plate being possible at all on a machine that draws in software | Set here. Measured: the mockup's method took many seconds a frame without a graphics card; the method chosen in the first trial of phase 2 kept 10 to 20 there, with a thin margin on a busy machine ([The risks to try first](#the-risks-to-try-first-in-phase-2)), and the view built on it kept 15 to 20 in the wizard's own page, though on the heaviest plate it held the page for longer than the quarter of a second allowed in two runs of five, 0.25 and 0.34 seconds (the row "The main thread held", above); with a graphics card, unmeasured | Timed in Chrome on both machines, reported by the page in real use, and test renders |
| The first layer drawn | Within 5 seconds of opening the Preview step on a sliced plate, with the print time and filament shown at once | The numbers a user plans around not waiting for the picture | Set here. Measured in the first trial without a graphics card: 1.5 to 2.7 seconds from fetching the sliced file to the first layers on the screen, the full look 2.4 to 8.5 seconds; the view as built, 0.8 to 1.7 seconds, the full look 1.5 to 6.5, both timed from the fetch of the sliced file before the view sat in the Preview step; from the opening of the step, with the result around the view, unmeasured | The same |
| The page's memory | Under 1 GB for the page at the largest plate, with the layer preview of a 14.1 MB sliced file open | A laptop with 8 GB of memory, of which the browser has a share, not closing the page | Set here. The gigabyte is counted as 1,024 megabytes of 1,048,576 bytes each, as the memory is measured. Measured in the first trial: 839 such megabytes at the heaviest plate; with the view as built, in the wizard's own page, 992 to 1,016 over five runs, under the target by only 8 to 32 (in megabytes of a million bytes, 1,040 to 1,065). The owner accepted this as built on Wed 2026-12-02; it is looked at again only if users report a problem. Twenty-five parts of 7.5 MB are about 190 MB before anything is drawn | Measured in Chrome at that plate |
| Time since the user last interacted before a self-reload | 120 seconds, unless the user moves between steps | The page never refreshing under a person who is looking at it or touching it | Set here. Met | A test with a clock the test moves |
| The wizard's reports about itself | At most a few a minute from one page | The log not filling from one broken page | Set here at four a minute, failures and drawing summaries together; the front server sets its own limit as well. Met | A test that makes failures faster than the limit |
| A sliced file | At most 50 MB; 0.08 to 14.1 MB on the plates measured ([the architecture](../docs/architecture.md#the-sliced-file)) | The time to the first picture, and the download | Someone else's: the limit is the slice service's and the front server's; the range is measured by the slice service | A slice whose file would be larger ends with the slice service's sentence |
| A silent progress stream | Kept alive at least every fifteen seconds by the front server; reopened by the page whenever it closes | Progress surviving the hosts' time limits (125 seconds without data at Cloudflare, five minutes without data and fifteen minutes in all at Railway) | Someone else's | A test that closes the connection at chosen moments |

### What the wizard reports about itself

Targets that are checked only before a release say nothing of what users get on their
own machines, and a failure that happens only in the browser reaches no server by
itself. The plan's standing requirement is that a failure can be diagnosed from the
server's log without asking the user for anything. So the wizard tells the front server
two kinds of thing about itself, and the front server writes each to the log
([the front server's guide](../front/README.md#the-log)).

**How it draws, in real use.** The wizard measures its own drawing and sends one summary
for each use of the Layout view and of the Preview step, never frame by frame, when the
user leaves the step. A use that ends with the tab closing sends none, so the log's
drawing figures count fewer uses than there were. A summary holds:

- frames a second, typical and worst;
- the time from opening the Preview step to the first layer drawn;
- the longest stretch the main thread was held;
- how much was drawn: the number of instances, and the sliced file's size and lines;
- of the machine: the browser and its version, the operating system, whether drawing is
  by a graphics card or in software and the card's name as the browser gives it, the
  number of processors and the memory as the browser reports them, the panel's width and
  the screen's pixel density, and whether the wizard is inside Onshape's panel.

It holds no part names and no geometry. This is how the frame rates and the 250
milliseconds of the table above are known to hold, or not, on the machines people really
use.

**Failures in the browser.** A part the page cannot draw, storage refused or found
cleared, a 3D drawing context that is lost, the layout code failing on a part, the
page's own code failing: each is reported, and the front server writes one log line for
it, with what failed, on which step, the page's version, the browser's name and version,
whether 3D is drawn in software, and the hash of the part concerned. The hash lets the
part be found in the slice service's own lines without its geometry ever leaving the
browser by this path. A report never holds a part's bytes or geometry, and never the
contents of the storage.

**What a user was shown of the last print's ending.** The page writes one line when this
browser first draws an ending's badge and one when the user has seen the ending, each with
the ending's id and how it ended, once for each ending
([The last print's ending](#the-last-prints-ending)). A front server of before them refuses
them, and the page then sends neither again.

**What a user chose under Print from.** When the user picks, on the Send step, a spool other
than the one preselected for the sliced plate, the page writes one line naming the spool
shown as preselected (or none), the spool picked and the slice. Picking the preselected spool
writes nothing, and neither does picking the same other spool again; picking yet another
writes again. Coming back to the preselected spool writes nothing, and leaving it again
writes again, even for the spool picked before, so that each line is one move away from what
the page proposed. Printer delivery keeps its own record of each send, with the spool it
preselected at that moment and the one sent; together the two tell a user's choice from a
change at the printer between the step being shown and the send. Nothing on the step shows
the line, and a line that cannot be sent changes nothing on the step. It goes under the same
limit as the ending's lines, held rather than dropped when the limit is reached. A front
server of before it refuses it; after a line that is refused or lost, the page sends no other
for that page load.

**What a user met with several printers** (stage 2). Three lines, each with only its own
fields, sent and limited as the line of Print from is: one for each change of printer at the
Send step, naming where it was made, the printer or printer type before and after, the nozzle
chosen and the one fitted, and what the change led to (the same sliced plate, slicing again,
laying out again, changing settings, a download only, or slicing for the fitted nozzle
instead); one when the Settings step first shows that the catalog has lost a filament or
printer type the configuration names, once a page load and Onshape group; and one for each
supported printer whose fitted nozzle PenguinSlicer cannot slice for, once for each printer,
nozzle and reason. None carries a serial number, an IP address, an access code or a part's
name.

**How a file chooser ended** (stage 3). One line for each press of Put back from a file: whether a
file came back, the chooser closed with none, or the user left before either; the file's size;
and whether it could be read as a configuration. It never carries the file's name or contents.
It exists because whether the browser's file chooser opens inside Onshape's panel cannot be
tried before real use. A front server of before stage 3 refuses it, and the page then sends no
other of it for that page load, while the lines of several printers go on.

Both kinds go by the same means and under the same limit: at most a few reports a minute
from one page, and a report that cannot be sent is dropped, never retried into a loop.

**Which reports reach Sentry, and as what.** The page loads nothing of Sentry and talks to no
outside service: its reports go to the front server alone, which keeps each in the log and
decides by what failed whether it also goes on to Sentry, the hosted service that mails the
owner about errors ([the front server's guide](../front/README.md#what-reaches-sentry)). The
page sends nothing it did not send before.

- **A failure the user can act on** becomes a log line in Sentry, never mailed: a part the
  page cannot draw, browser storage refused or found cleared, and a lost 3D drawing context.
  Each comes from the user's file or the browser's state, and reloading or another file helps.
- **A failure of the service** becomes an error, which mails the owner the first time it is
  met: the page's own code failing, and the layout code failing on a part. Its title names
  what failed and on which step, so one fault on one step is one error however many pages
  meet it.
- **The page's loop guard tripping** is an error of its own, named by the step, since
  something repeating without bound is a fault of the page's whatever the user did.
- **The notes** (a printer case shown, an ending's badge drawn or seen, another spool picked,
  and from stage 2 a change of printer, a lost name shown, a printer type that cannot be used)
  and **the drawing summaries** send nothing to Sentry: they record what a user saw, chose or
  got, not a failure, and stay in the log.

A report still holds no part's bytes or geometry and nothing of the storage, and what the
front server passes on to Sentry is checked again there. The one thing of a user's document
that can reach Sentry from a report is a part's name quoted in its free text, such as an
error's message, which is the known limit the front server's guide states.

## Inside Onshape's panel and outside it

The wizard is one body of code with two homes: a page opened directly in a browser tab,
from phase 2, and the same page in Onshape's right panel, from phase 4. Everything in this
guide holds in both, with these differences.

| | In a tab | In Onshape's panel |
|---|---|---|
| Parts come from | Uploaded STL files | A click on a part in Onshape, through the Onshape integration |
| A part's units | The switch beside the upload area | The units of the Part Studio or Assembly |
| Where to mend a broken part | "your CAD program" | "Onshape" |
| Sign-in | Lasts thirty days from its last use; a trip to Onshape and back in the tab when it is missing; a Sign out link | One click on Connect the first time in a browser, with a small window that closes itself; after that it lasts as long as the user is signed in to Onshape and is not felt; no Sign out link |
| The configuration in use | That of the printer chosen | The same: the document the user has open chooses nothing |
| The browser's storage | Shared by every tab at the same address, each tab with its own plate in it | Kept apart by Chrome from the tabs', although the address is the same; each Onshape tab with its own plate in it |
| Width | Whatever the window gives | Whatever the user drags the panel to, from 320 px |
| The History's Put back from a file and Download | The browser's file chooser and its download | The same, believed and not yet tried in real Onshape; each press of Put back from a file writes a line to the server's log saying how it ended, and a user whose chooser does not open puts the file back from a browser tab ([The History](#the-history)) |

**Storage is kept apart.** Chrome gives a page embedded in another site its own storage,
separate from the same page opened directly, so a plate made in the panel is not offered
to a tab opened directly, nor the other way round
([What the browser keeps](#what-the-browser-keeps-and-why-it-is-the-record)).

**What must work inside the panel** and can only be proved there: signing in by the
Connect button and staying signed in as an embedded page, and whether the trip to
Onshape can be made without the user seeing it; storage that survives the panel
being closed and reopened; the mouse on the Layout step, where Onshape's own gestures
are next to the pointer; and the layout at whatever widths the panel can really be
dragged to ([What only real Onshape can settle](#what-only-real-onshape-can-settle)).

A touch screen works for everything that is a click; the Layout step's gestures are
designed for a mouse.

### Browsers other than Chrome

Chrome is supported: the current stable version, on a desktop or laptop, and every
measurement in this guide is made in it. Edge is tested, since it is built on the same
engine as Chrome and schools issue it, which costs a second run of the checks that need a
real browser.

Safari, Firefox and Brave are expected to work, from their documentation. Nobody has tried
them. The sign-in inside Onshape's panel is where they differ, and it is tested in Chromium
set to block cookies from other sites ([Signing in](#signing-in)). In Brave the panel is
expected to stay signed out unless its user allows those cookies; the tab does the whole job.
What each browser documents about everything the page uses, and what was changed for it, is in
[PenguinSlicer in browsers other than Chrome](../docs/research/2026-12-23-other-browsers.md).

The oldest versions that have all the page needs are Chrome 105, Edge 105, Firefox 113 and
Safari 16.4. An older one, and Internet Explorer in any version, shows "PenguinSlicer does not
work in this browser. Use a current version of Chrome, Edge, Firefox, Safari or Brave." The
page finds this out by trying what it needs, never from the browser's name.

## Accessibility

The wizard's accessibility is the mockup's. Accessibility beyond what the mockup has is
not a goal of this version, and what that leaves out is said plainly below.

**What the mockup has, and the wizard keeps.**

- The step circles, advanced settings, the printer-status icon and the Send button's menu
  can be reached and worked by keyboard, with focus visible. Where focus goes when
  advanced settings opens and closes is under [Advanced settings](#advanced-settings).
- A tooltip appears at once when the keyboard focuses its element, and nothing a user
  needs is said by a tooltip alone, since touch shows none.
- The printer-status icon gives a screen reader one sentence ("Shop H2S is free"). The
  layer bar moves with the arrow keys and reports its layer to a screen reader.
- The Send button's menu opens with Enter on the caret, moves with the arrow keys and
  closes with Escape.
- Colour never carries a meaning alone: a message has its sentence, the printer-status
  icon has its word, a changed setting has its dot and bar, and the layer preview's four
  colours were checked for the three common kinds of colour blindness.
- Text is at the body size of 14 px or larger, with the pointer line at 11 px as the one
  exception, and the panel's amber is darkened to be readable on white.

**What is left out.** The Layout step is designed for a mouse, and no keyboard support
is designed for it beyond the mockup's four keys (zoom to the instances, the view from
above, select every instance, clear the selection). Its buttons are ordinary buttons,
parts arrive lying their best way and Arrange places them, so a plate can be taken from
the Parts step to the Send step by keyboard with the wizard's own layout. A test in a real
browser does so, from choosing the file to downloading the sliced file, and finds the focus
visible on every element it reaches on the way. Without a pointer an instance is laid down by
Auto-orient, from the toolbar or from the button of a message about an instance too tall, and
the keyboard has the same choice as the pointer: Enter or Space lays every instance of the part
concerned its best way, and Alt with Enter or Space only the selected instance, or the one the
message names. What cannot be done without a pointer is to choose another face or place an instance by hand. A screen
reader is told nothing of the plate, and nothing of the layer preview beyond the layer
bar's layer. No conformance to a published accessibility standard is claimed or tested.

## Security, from the browser's side

**The browser holds no secret.** No key, token or pairing code is in the page's code or in
the browser's storage. The pairing code is typed once and is dead after use. What proves
who the user is is one cookie, which the front server sets at sign-in, encrypted with a
key only the front server has. Its sign-in lasts thirty days from its last use outside
Onshape and, inside the panel, as long as the user is signed in to Onshape; it is made
afresh by the page's own trip to Onshape when it is missing, which inside the panel is
made by the Connect button and its small window. The page's code neither reads nor writes it; the
browser attaches it to each request.

**The page never says who the user is.** The front server takes the user from the cookie,
so no request of the page's can name another user and reach their parts, slices or sliced
files. The page does say which group it is working in, and the front server accepts that
only if the cookie lists the group among the user's.

**The cookie alone is not proof that a request came from the wizard.** Inside Onshape's
panel the cookie has to be one that browsers send to an embedded page, which means another
site could cause a browser to send it too. So every request that changes something also
carries a mark that only the wizard's own page can set, and the front server checks where
the request came from and refuses one that fails either check.

**What the page trusts.** Only the front server, at its own address. The page loads no
code, font or picture from any other site, and never makes a request to one.

**What the page treats as hostile.** Everything it shows that someone else wrote: a part's
name, another user's name, a plate's description, a group's or a profile's name, the
printer's name, and the sentences of an error report are shown as text and never
interpreted as markup. An uploaded file is hostile input to the page as well as to the
slice service: reading it must be bounded by the size limit, and a malformed file must
end in a notification that the part was not added, never in a frozen panel.

**What a flaw would expose.** A flaw that let someone run their own code in the page
could do whatever the user can: read the parts in the browser's storage, and start a print
on the group's printer, which starts by itself with nobody beside it. It could not read
the cookie's contents or any server secret.

**One user's work is never shown to another.** The stored work is tied to the signed-in
user, and it is cleared when a different user signs in at the same browser, so a shared
computer does not show one person's parts to the next, and the page never sends one
user's parts to the slice service under another's name. Outside Onshape a user can also
sign out ([Sign-out](#sign-out)).

**What the wizard reports about itself holds no user's work:** never a part's bytes or
geometry, never a part's name in a summary of drawing, never the contents of the
storage; a failure report names a part by its hash only.

**Accepted risks.** The parts sit unencrypted in the browser's storage until their plate
is dropped, which for a plate nobody opens again is 12 hours after its last use; so on a
computer shared under one browser profile, a person with the browser's developer tools
can read them until then. Users of one group see each other's names and what is
printing. Any user of a group can send a print or unpair the printer from anywhere. Each
is accepted for the small groups PenguinSlicer is meant for.

## When things go wrong

Each failure a user can meet is described at the step where it happens. This is the index,
with the three things that are true of all of them: a failure never loses the plate,
every one says what the user can do next, and its sentences are written by the component
that failed ([Who writes the sentences of a failure](#who-writes-the-sentences-of-a-failure)).

| What happened | Where it shows | Described under |
|---|---|---|
| A part cannot be used, or is over a limit | A notification on the Parts step | [A part that cannot be used](#a-part-that-cannot-be-used), [The limits on a plate](#the-limits-on-a-plate) |
| A saved configuration cannot be read | Nowhere on the steps: the default is served, and the configuration area says so | [The configuration in use](#the-configuration-in-use) |
| The front server is slow or cannot be reached, or a progress stream is lost | The panel line, on every step | [When the server is slow](#when-the-server-is-slow-or-cannot-be-reached) |
| An instance does not fit | The status line and red messages on the Layout step | [The placement rules](#the-placement-rules-and-what-each-problem-says) |
| A slice waits, waits while the slicer restarts, is refused for lack of room, fails, runs too long, runs out of memory or would give a sliced file over 50 MB | The Preview step | [Slicing](#slicing), [When a slice fails](#when-a-slice-fails) |
| A sliced plate expires | The Preview step and the Send step | [A sliced plate that expires](#a-sliced-plate-that-expires) |
| The printer is busy, offline, not paired, or has gone quiet | The Send step and the printer details | [When Send is not offered](#when-send-is-not-offered), [A print that has gone quiet](#a-print-that-has-gone-quiet) |
| A print waits for a person or fails | The print card | [After Send](#after-send) |
| The sign-in is missing or has run out | Nothing, when the page's own trip to Onshape succeeds; inside Onshape's panel, the Connect button; a message in place of the step when the trip fails | [Signing in](#signing-in) |
| The browser refuses to store a part, or has cleared the storage | An amber line on the part's row; an empty plate | [What the browser keeps](#what-the-browser-keeps-and-why-it-is-the-record) |
| A part the page cannot draw | A notification on the Parts step; the part is not added | [A part that cannot be used](#a-part-that-cannot-be-used) |
| A 3D view is lost | The view draws again without a reload | [The layer preview, as a requirement](#the-layer-preview-as-a-requirement) |

**Failures that happen only in the browser** would reach no server by themselves: a part
the page cannot draw, storage refused or cleared, a 3D drawing context that is lost, the
layout code failing on a part, the page's own code failing. The page reports each to the
front server, which writes it to the log
([What the wizard reports about itself](#what-the-wizard-reports-about-itself)).

**Cancelling.** A slice cannot be cancelled by hand: changing the plate replaces its
slice with a new one, and a slice nobody wants is left to finish
([Slicing](#slicing)). A send can be cancelled until printer delivery allows the print
to start. A print is stopped at the printer.

**A restart or a deploy** costs a user a pause and nothing else. The front server restarting pauses requests, which are retried, and closes progress
streams, which reopen; nobody is signed out. For a few seconds the printer-status icon
shows a grey dot and "…" and a print card keeps its last figures, until the connector next
reports. The slice service restarting loses a waiting or running slice, which the page
starts again by itself from the browser's storage, so the slicing card goes back to its
start with a line saying why. A plate submitted while the slice service is stopping
shows its slice as waiting, with words that the slicer is restarting, and the page
submits it again by itself for up to 300 seconds ([Slicing](#slicing)). A print goes on
through both.

## How it is tested

The rules are the project's, applied to code in a browser.

- **No test waits.** Time passes through a clock the test moves, so the 150 ms of a
  tooltip, the 20 and 300 seconds of retrying, the 45 seconds of a silent progress
  stream, the 120 seconds before a self-reload, the two hours of a sliced file and the
  12 hours of a stored plate and of a last-print note are each tested in an instant, and
  no test sleeps.
- **The front server is a fake the test controls.** Anything that depends on the order of
  events over the network is tested with a stand-in front server that lets the test put
  the events in an exact order: an answer lost and the request repeated, a progress
  stream closed mid-slice or open and silent, a slice replaced by the same plate's later
  one, a part the slice service has forgotten, a newer version announced while a request
  is waiting.
- **Several tabs are tested as several pages on one storage:** each keeps its own plate,
  a new tab takes up a plate only when no other holds it, a closed tab's plate is
  released, and a different user's sign-in clears them all.
- **Every row is a test.** Each row of each table in this guide that describes a state or
  a message has a test that reaches that state on purpose and checks what the user sees:
  every row of the returning page's table, every failure of a slice, every state of the
  printer-status icon, every refusal of a part.
- **Another component's sentences are shown unchanged.** For each kind of error report,
  a test gives the page a report with sentences the test made up and checks that exactly
  those sentences appear, as text, with the buttons the report's action calls for.
- **The geometry is tested on real parts.** Finding faces, auto-orient, Arrange and the
  placement check are tested without a browser window, on a fixed set of real exported
  parts kept in the repository, with the expected faces and placements written down.
- **The two placement checks run one shared set of plates.** Some of the plates just
  pass and some just fail; the wizard's tests and the slice service's both run all of
  them and must give the same answers.
- **The 3D views are tested coarsely, by machine.** Test renders are made with
  Playwright, a tool that drives a browser from a test, in Chrome's engine, on real
  sliced files. The automated tests check that the preview draws something and not a
  blank or an error, fills roughly the expected part of the view, shows the four
  line-type colours, changes when the layer bar or the view moves, and draws again after
  the graphics context is lost. Any comparison with a kept picture allows a wide
  tolerance. The aim is to catch a badly broken preview, not to judge a good one. The
  same holds for the Layout view.
- **The page measures itself in the tests as in real use:** the frame rates and the
  longest stretch the main thread was held come from the same measuring that makes the
  wizard's reports about itself, so a test and the log speak of the same figures. The
  reports are tested too: what each holds, that none holds a part's name or geometry,
  the limit of a few a minute, and that a report that cannot be sent is dropped.
- **A previous version's page is run against the new front server,** as the architecture
  requires of every change, from the second release on, since the first has no previous
  version. Until then a test takes the page's files away from the server after the page has
  loaded, as a deploy does, and checks that the page still draws its layer preview.

What tests of that kind cannot prove, and what proves it instead:

| What | Proved only by |
|---|---|
| That the layer preview and the Layout view look right (no combs, no show-through at any angle) | A person looking at the test renders one by one, when the view is first built and whenever its drawing code changes |
| That the preview and the Layout view are fast enough | Timing in Chrome: without a graphics card in the agents' container, and with one on the owner's Mac. After that, the wizard's own reports from real use |
| Sign-in, storage and the mouse inside Onshape's panel | Real Onshape, in phase 4 |
| What the printer reports while waiting, failing and after a stop | The session at the H2S |
| That progress passes through the hosts unheld | The hosted service, in phase 3 |

## Designed here and not in the mockup

The screens below have never been drawn: they are designed in this guide, in words,
in the mockup's look and following its patterns. They are the ones to read hardest. The
table says where each is. All are written in the body as the design, except the last
row, which belongs to an item that is still open.

| Screen or state | Where it is described |
|---|---|
| A sign-in that could not be made, the page after Sign out, and the Connect button inside Onshape's panel | [Signing in](#signing-in), [To be confirmed inside Onshape, in phase 4](#to-be-confirmed-inside-onshape-in-phase-4) |
| A filament or profile gone when the configuration is read again, and a configuration the user no longer has | [The configuration in use](#the-configuration-in-use) |
| The switch that says how STL files are read, and the Remove all parts button | [The Parts step](#the-parts-step) |
| The slicing card without a Cancel button | [Slicing](#slicing) |
| A sliced plate that expires, with the page open or found expired on return | [A sliced plate that expires](#a-sliced-plate-that-expires), [Coming back to running work](#coming-back-to-running-work) |
| A slice waiting behind others, a slice waiting while the slicer restarts, and no room to wait | [Slicing](#slicing) |
| The pairing form in the printer details, the Send step's link to it, a wrong code, too many wrong codes, and unpairing | [Pairing a printer](#pairing-a-printer) |
| A print gone quiet, a print gone quiet at a printer that is Not connected, and Stop following for the sender | [A print that has gone quiet](#a-print-that-has-gone-quiet) |
| The page reloading itself for a new version | [The page reloading itself](#the-page-reloading-itself-for-a-new-version) |
| What a restart shows: the slicing card starting again, and a printer not heard from yet | [Slicing](#slicing), [The printer-status icon](#the-printer-status-icon) |
| A printer busy with a print nobody sent from PenguinSlicer | [When Send is not offered](#when-send-is-not-offered) |
| The limits on parts: 7.5 MB, 25 different parts, 150 instances | [The limits on a plate](#the-limits-on-a-plate) |
| Running out of memory | [When a slice fails](#when-a-slice-fails) |
| The retry message with its countdown, on the panel line, also for a progress stream that is lost | [When the server is slow](#when-the-server-is-slow-or-cannot-be-reached) |
| The Send step before there is a printer, with Download as its button | [The Send step](#the-send-step) |
| A confirmation, the box in which the panel asks once more | [How the panel tells the user something](#how-the-panel-tells-the-user-something) |
| A part the slice service accepts and the page cannot draw | [A part that cannot be used](#a-part-that-cannot-be-used) |
| A part the browser refuses to store | [What the browser keeps](#what-the-browser-keeps-and-why-it-is-the-record) |
| The Send step in one column with one style of message, the card of the last print with sending again below it, and the estimate of a print's time left (the owner's testing of Sat 2026-12-05) | [The Send step](#the-send-step), [After Send](#after-send) |
| A printer that cannot be connected to: the heading's second line, the case's text with "What to do" as a numbered list, the two fields of a change opened by quiet links in the pairing form's look, the grey troubleshooting details, the followed printer's notice and the Send step's four lines | [A printer that cannot be connected to](#a-printer-that-cannot-be-connected-to) |
| The line "The configuration changed after these parts were sliced." with Slice again, on the Preview step's result and the Send step (stage 3 before other Onshape groups) | [The configuration in use](#the-configuration-in-use) |
| Advanced settings' Filament tab with its states, Save as profile's dialog, and a profile holding a lost setting refused before the slice (stage 3; the later mockup draws the area's screens, not these) | [Advanced settings](#advanced-settings) |
| Still open to the owner, with its recommendation built: the printer-status icon and the printer details after a print is no longer followed | [After a print is no longer followed](#after-a-print-is-no-longer-followed) |

The screens designed here follow the decisions recorded in the body.

## What is to be built, by phase

Of what a user sees, the panel as a whole, the Parts step, the Settings step, the Layout step,
the Preview step's slicing and its failures, its result with the layer preview, a sliced plate
that expires, the Send step with Download as its one button, coming back to running work and the
page reloading itself for a new version are built, and so are the wizard's reports about itself:
all of phase 2 but the test of the previous release's page against the new front server, which
needs a previous release. The
mockup is kept in the repository as the reference for the look, and its style sheet for the
panel is taken over whole, unchanged, as the cheap way to match it; its scripts were faked,
and the wizard's behaviour is built from this guide
([The mockup, this guide and Orca](#the-mockup-this-guide-and-orca)).

What is built is the ground the rest stands on. The wizard is a project of its own with
its commands: install its tools, run its fast tests, run its tests in a real browser,
build the page, and run and serve the two trials. The fast tests already hold the page to
the rule that makes every later test fast and repeatable: no part of the page may read
the clock, start a timer or reach the network except through the few places a test
replaces, and a test fails naming the file and line that does; that search covers every
way a page can read the time or reach the network. The page loads under the strict rules
of what the browser may run and reads its version, and the build gives each of its files,
the 3D library's included, a name that changes with its contents and with the contents of
every file it loads, so a browser that keeps a file for a year never mixes an old one with
a new one. The 3D library is kept with the wizard's code, a newer release than the
mockup's, published in the form the page loads as it is.

On the page, the panel as a whole is built and matches the mockup at each width: the
header, the step tabs as circles below
480 px and named from 480 px, the rule that a click on a later tab goes there only when
every step before it allows it (and the line under the tabs saying which step holds it and
why), the plate summary with its pill and the change details, Back and Next, the six ways
of telling, and the panel's own tooltip. Every request goes through one place, which adds
what the front server needs to every request and retries as
[When the server is slow](#when-the-server-is-slow-or-cannot-be-reached) says, with the
line under the tabs counting down. When the page opens it asks who the user is, finds the
tab's plate in the browser's storage, reads the printers, and then the configuration in use and
the list of settings, saying at a later reading which filament or profile was replaced when the chosen one has gone. The
browser's storage keeps a plate for each tab, through a refresh, with a lock the browser
releases when a tab closes so that the next tab takes up the plate; it drops a plate nobody
has used for 12 hours, clears every plate for a different user, and reports a refused or
cleared storage to the server's log. A full plate of 25 parts of the largest size was
stored and read back in Chromium on the machine without a graphics card with nothing
refused. The worker reads a part's file and draws the small picture of it that its row
will show, in software, so that even the largest part holds the page for no more than a
hundredth of a second or so.

The Parts step is built as this guide describes it: the upload area, taking files dropped
or chosen, with the switch beside it that says how they are read and remembers the user's
choice; one row for each part, with its picture, name, size in its own units, quantity and
remove button, a thin moving bar while it is uploaded and the slow sentence after four
seconds without an answer; the page's own three limits, checked before anything is sent; every
refusal of the slice service shown with its own sentences, naming the part, and every warning
on its row in amber; a part the page cannot draw refused with the wizard's own sentences and
reported to the server's log; the amber line of a part the browser could not save; the line
counting the plate; the red messages at the top of the step past 150 instances and past 25
different parts; the notification of a part that arrives after the user has moved on; and
Remove all parts with its confirmation. A part removed, or a
plate emptied, while its upload is still being retried has that upload stopped. A page opened
again takes up its stored parts and uploads again any part whose upload was never answered.
A part's instances join the plate on the Layout step. Pictures of the
built step beside the mockup's, at four widths and in each state the mockup shows, are kept
with the build records.

The Layout step is built as this guide describes it, on the geometry the second trial tried:
the toolbar with Arrange, Auto-orient and the list of gestures behind "?"; the status line
above the view, green when every instance fits and red when anything holds Next; the 3D view
of the plate, with its three view buttons and the pointer line; the selection line with its
one link; the messages under it, each problem with its button; and the line of printer and
plate figures. A part's
instances join the plate when the step is shown, lying their best way with nothing said: the
first instances of a plate are arranged, and those that join a plate already laid out each
take the free spot nearest the others, so nothing the user placed moves. An instance is
moved by dragging it, turned by its round handle (Shift for 45-degree steps), and laid down by
a click on one of the patches that show on the one selected instance or by a double-click on a
flat face; a lay-down that no longer fits is moved to the nearest free spot, turned if need
be, or waits beside the plate, and says so. A lay-down and Auto-orient change every instance of
the part, the others where they stand, and with Alt held only the selected ones. Every selected
instance is drawn in one strong blue. Arrange, Auto-orient, Turn it to fit and the offer
to lay the instances the best way when Arrange cannot fit them all are built, with the four
moments the wizard turns an instance itself. The placement check runs on every movement of a
drag, and its messages name the instances as the slice service will. The layout is kept in
the browser's storage with the plate, so a refresh finds every instance where it was. The
supports' spacing follows the settings without moving anything. While the view moves, and at
rest on a plate too heavy to draw whole in time, each part is drawn as a coarse copy of
itself, the selected instances whole at rest; without a graphics card, 150 instances of the
robot's real parts were dragged at 16 to 19 frames a second (a turn draws a frame only when it
moves by a whole degree, so frames a second do not measure a turn), and 150
of the largest part allowed dragged at 14 to 42 (the target is 10). The page is still held
longer than its quarter of a second at the start of a drag on the plate of real parts: a press
on an instance draws the plate twice at rest, once for the selection and once for its patches,
with no pause between, and on that plate the two took 0.28 to 0.29 s together; on a plate of 150
small spacers 0.21 to 0.23 s, and on 150 of the largest part under 0.1 s. Drawing more of each part
coarsely at rest brought it down from 0.39 to 0.49 s; the records of the builds list it as
missed. A 3D drawing the browser takes away is drawn again when the browser gives it back, and
reaches the server's log. Pictures of the built step beside the
mockup's, at four widths and in each state the mockup shows, are kept with the build records.

The Preview step's slicing is built as [Slicing](#slicing) and
[When a slice fails](#when-a-slice-fails) describe it. Entering the step sends the plate's
description, made from the stored plate, the Settings step's changes and the Layout step's
instances, in exactly the form the slice service reads; a plate already sliced, or slicing,
as it stands is not sent again, a plate that failed or found no room to wait is sent again,
since it is not sliced, and a slice goes on, still followed, when the user leaves the
step. A slice the server no longer knows two hours or more after it was sent is not sent
again by the page itself: the expired message shows, and entering the step again slices. A repeat after a lost answer, the plate sent again while the slicer stops, and the
plate sent again after the parts the slicer no longer holds have been uploaded again from the
browser's storage (twice at most; a third time is shown as a failure) all carry the same
value, so that they start one slice; the page sends a new value only when it decides to slice
anew. The slicing card shows waiting behind others, waiting while the slicer restarts (with
the line under the tabs saying the server could not be reached only after the 300 seconds),
slicing, no news while the server cannot be reached and the line when the page hears again,
and the line that the slice began again from the start; it shows the time taken and no time
left. No room to wait is the
amber message with Slice again, and every failure of the slice service is the red message
with its own sentences and the wizard's buttons, a failure of the service with Slice again
only when it may succeed sent again, with Orca's own sentence under Details on the
two empty-layers failures (the slice service writes no separate sentence of where to look on
the part, its message naming the instance and the heights, so Details holds Orca's sentence
alone); Turn on Supports and slice again checks the plate's spacing first.
Progress arrives on a stream that is reopened silently when it closes, counts as failed after
20 seconds without reopening or 45 seconds without a word, and is followed by asking every two
seconds when the front server refuses a fifth stream. The description the page sends was
checked against the real slice service's reading of the thirteen shared plates and of the
contract's example, all fourteen read as expected, and the whole path was walked once from the
built page through the real front server to the real slice service, with the slice service's
stand-in for Orca. Pictures of the slicing card and of each failure beside the
mockup's, at four widths, are kept with the build records.

The Settings step and advanced settings are built: the Filament and
Profile menus (with no filament colour since stage 1 of the plan before other Onshape
groups), in one column at most 480 px wide, the four quick
changes with the owner's values and a value off a menu's list as its top entry, the caution
and the changes box, and advanced settings drawn from the table of settings with its
accordion and its rail, its three levels and its pinned section heading, its controls on one
right edge, what it remembers, its keyboard, a value refused where it is typed and Reset all
with its confirmation; the changes are kept in the browser's storage, and advanced settings
reopens after a refresh. Their pictures beside the mockup's are kept with the build records
too, and the changes the owner ordered on Wed 2026-12-02 are pictured at 320 and 680 px with
that work's records. Pictures of the built
panel beside the mockup's, at four widths, are kept with the build records. For the two trials, the eight real parts
of the Popcorn Penguins' robot are kept beside the contracts, and two made parts beside
the trials: a round hub of 150,000 triangles, near the largest a part may have, and the
slice service's reference spacer. Each trial has its own place and its own command, so
that both can be built at once. Both trials have been run. The first, the layer preview's
speed, keeps its pages, figures and test renders with the trials. After the second, the
geometry of the Layout step (finding the faces a part can lie on, auto-orient, Arrange and
the placement check) is built in the worker as the wizard's own code, and the Layout step
uses it.

The layer preview's view is built on the way the first trial chose, as a piece the Preview
step's result holds: given a sliced file, a second thread of its own reads it and prepares
what is drawn while the page keeps answering, saying how far it has got; the view then draws the
toolpaths in the four colours with the ghost of what is still to print, the layer bar at its
right moved by dragging or by the keys and telling a screen reader its layer, the simpler look
while the view turns or the bar is dragged and the full look when it comes to rest, and draws
again by itself after the browser loses its 3D drawing. A file it cannot read and a failure of
its own each end in the service's words, a browser without 3D drawing in the wizard's own
sentences saying what the user can do, never a blank view, and reach the server's log. Measured
in the page on the three plates of the first trial, on the machine without a graphics card, it
meets the frame rates and the first layer the trial met, with a faster first layer and a smaller
margin of memory, but not the trial's hold of the main thread: on the heaviest plate the page was
held for longer than a quarter of a second in two runs of five, for 0.25 seconds while the file
loaded and 0.34 seconds while the view turned, where the trial's longest was 0.20 (under
[How well it must do it](#how-well-it-must-do-it)); its test renders at the fixed angles, looked
at one by one, are kept with the build records.

The result is built as [The result](#the-result) describes it. Once the plate is sliced, the
Preview step shows the print time and the grams of filament large, at once, and under them one
quiet line of the instances, the layers and how long the slice took, leaving out any figure the
slicer did not report; the slicer's warnings follow in amber, past three of them folded. The layer
preview takes its place below, its sliced file fetched for it and never kept, with "Reading the
sliced file" and how far through while it is read, the view showing its own light background
meanwhile, and at 320 px the two small buttons, which can do nothing yet, giving those words their
room; it stays drawn while the plate stays sliced, so coming back to the step
does not fetch the file again. Under it, the readout of the layer and its height stays on one line
even at 320 px with the longest figures a plate can have (the mockup's wraps there), beside the two
small buttons, Reset view and the "?"; the colour key opens from the view's corner with its four
rows. A sliced file the preview cannot read, or a browser that cannot draw it, is an amber message
in place of the view only: the plate stays sliced and Next stays on, since the file can still be
downloaded.

A sliced plate that expires is built as [A sliced plate that expires](#a-sliced-plate-that-expires)
describes it: the page counts the time the front server gives on its own clock, and at that moment
the grey message with Slice again takes the place of the result on the Preview step and of the
button on the Send step, and nothing shows on the other steps. A request the front server refuses
as expired first shows the front server's own sentence in the same place.

The Send step is built as its phase 2 form: the card of what will be printed (the instances, by
part, the print time and the grams of filament, and no printer), and one button, Download the
sliced file. Download first asks the front server about the sliced file, so that a file that has
expired is told to the user on the step rather than in the browser's downloads, and then lets the
browser save the file straight from the front server, so that the page never holds it; a
notification then names the plate by its instances and gives the file's true size by the one
rule for sizes ([Sizes](#sizes)), so that a file at the 50 MB limit reads "50 MB", as the slice
service's and the front server's sentences about a file too large give the limit. While
Download is asking, its button looks busy (a lighter blue and the waiting pointer) and a second
press does nothing. An answer that arrives after the plate has expired or been sliced again is
set aside: nothing is saved from it. The whole path
of phase 2, from adding parts through laying out, slicing and inspecting the preview to
downloading, has been walked in Chromium against the fake front server, and is a test. Pictures
of the result and of the Send step beside the mockup's, at four widths, are kept with the build
records.

Coming back is built as [Coming back to running work](#coming-back-to-running-work) describes it;
its first row, the printer's, is phase 5's and is described with it below. A page that opens on a stored
plate whose slice is of the plate as it stands asks the front server once what became of it: still
slicing, it opens the Preview step with the slicing card and says "Back where you were. Your plate
was still slicing when you left; see below."; finished, the Preview step with the result and "Back
where you were. Your plate was sliced and ready to send when you left."; failed, the failure as if
the page had stayed open; expired, the step the user was on, with the expired message on the
Preview and Send steps; unknown less than two hours after it was sent, or ended because the slicer
was asked to stop, the plate is sent again by itself and the card starts from the beginning. A plate
changed since its slice has no slice to come back to and opens where it was, saying nothing. Two
cases the table does not name are settled: a slice the slicer says a later slice of the same plate
replaced, which can only happen when the answer to that later slice was lost in the refresh, sends
the plate as it stands again; and a page left on the Send step with nothing sliced opens the Preview
step, which slices it.

The page reloading itself for a new version is built as
[The page reloading itself](#the-page-reloading-itself-for-a-new-version) describes it: at a move
between steps, or two minutes after the user last touched the page, never while a request of its
own is waiting for its answer, and with nothing said afterwards; the note that the reload is the
page's own is kept in the tab, so that another tab opening at that moment never takes it for its
own. A move between steps made while a request was waiting reloads when the answer comes, unless
the user has touched the page since. The page starts the layer preview's second thread when it
loads, so that a page loaded before a deploy still draws its first preview after the deploy has
taken the old files away.

The wizard's reports about itself are built as
[What the wizard reports about itself](#what-the-wizard-reports-about-itself) describes them:
every failure in the browser, the page's own code failing anywhere included, and one drawing
summary for each use of the Layout view and of the Preview step, sent when the user leaves the
step, with the machine's figures and never a part's name. A use in which the view never moved has
no frame rate to report, and sends no summary. The layout code failing on a part is told apart from
the page asking the layout code for something wrong, which is reported as the page's own failure.

Of phase 5, every item but one is built and joined with the real front server, relay and connector
against the simulated printer, and unproven at the H2S; the one not built, the paired printer's name on the Layout step, below, was replaced by stage 2's line of sizes only, and the work of the design after the first prints at the H2S is listed after it. The wizard's fast tests and browser tests run it
against a stand-in that answers every printer request as the contract and its examples say; the
joined suite runs it over the real chain (the last item below). Built:

- **The printer-status icon and the printer details**, as
  [The printer-status icon](#the-printer-status-icon) describes them, in every state the
  contract names, with the lines of a print no longer followed and of an old connector. The page asks for the printer's status when it opens and every ten seconds after. The
  details open after the pointer rests on the icon for 150 ms and close 300 ms after it leaves; a
  click pins them. In advanced settings the icon moves into its own name line, as the mockup's does.
  Pictures of the icon and the details beside the mockup's, in its eight printer states and in the
  ten it never drew, at four widths, are kept with the build records; the header with its icon is
  now as tall as the mockup's at every width. Against a front server that has no printer yet (one
  of phase 2) the icon is hidden, and the page does not ask again. Stop following, which the
  details also hold, comes with a print that has gone quiet.
- **Pairing and unpairing**, as [Pairing a printer](#pairing-a-printer) describes them: the
  pairing form at the bottom of the printer details with no printer paired, each answer in its
  place, the field and Pair off for the wait printer delivery names after too many wrong codes,
  and a code whose answer was lost and whose second sending met the wrong-code answer shown as the
  success when the group now has a printer. A code being typed, and the focus in its field, outlive
  the page's asking for the printer's status every ten seconds. Unpair this printer asks in a
  confirmation, is off with its line while a print PenguinSlicer follows is going on, and shows
  the relay's refusal under it; after too many unpairings it stays off for the wait printer
  delivery names, even if the details are closed and opened again. An answer to a pairing that
  says it worked but whose printer the page cannot read is taken as a success only once the
  printer's status shows a printer; otherwise the page says the service's words. An
  answer that arrives once another configuration is in use is about that other configuration's printer, so the page
  shows nothing of it; only a wait for too many
  tries is kept, since that limit is the user's own.
- **The Send step with a printer**, as [The Send step](#the-send-step) and
  [When Send is not offered](#when-send-is-not-offered) describe it: the printer's name on the
  card, the plate-clear line above Send to the printer's name with its caret, whose menu offers
  Download and changes what the button does without acting (by pointer and by keyboard); the busy
  card, the three amber messages with Download, the line of a printer not heard from yet, and with
  no printer paired the heading "Sliced file cannot be sent directly to printer." and the one
  sentence linking to the documentation page on setting up a printer in a new tab, Download alone and nothing
  naming a printer. A send refused is shown in printer delivery's
  sentences above what the printer's status then shows, and the page never sends again by itself.
  After too many sends, Send is off for the wait printer delivery names, with its sentence in red,
  and the two end together, even if the sliced plate or the group changes meanwhile, since the
  limit is the user's own;
  a send whose answer was lost and whose second sending met the answer that a print is already on
  its way follows that print when it is the same sliced plate. Pictures of the step beside
  the mockup's in its five printer states, and of the screens the mockup never drew (the form,
  Unpair, a refused send), at four widths, are kept with
  [the build record](../docs/orchestration/printer/records/wizard-p2-pairing-send.md).
- **After Send**, as [After Send](#after-send) describes it: once a send is accepted the print card
  stands at the top of the step, the plate in words ("2 instances, on Shop H2S"), its stage lit on
  the track of Sending, Starting, Preparing (the mockup's Heating, renamed on Sat 2026-12-05),
  Printing and Done, with printer delivery's own words for
  the stage under it, and the figures the printer reports; the button is off and follows the stage,
  and the plate-clear line is gone while the plate is on its way. Cancel sending is offered until
  printer delivery allows the start; cancelled, the card goes and a notification says nothing will
  print; a cancel that comes too late shows printer delivery's sentence on the card, which goes on
  following the print. Waiting for a person is an amber message on the card; every ending is the
  card of the last print at the top of the step, a failure with printer delivery's sentences and
  Slice again when printer delivery says the plate must be sliced again, and Send back below it
  under the plate-clear line for the same sliced plate. Each end moves the moment the sliced file
  expires, and while a print goes on the page does not count down to it. Only the figures change
  between reports, so a button is never replaced under the pointer.
- **A print that has gone quiet**, as [A print that has gone quiet](#a-print-that-has-gone-quiet)
  describes it: the card keeps its last figures, greyed, under the amber line that says since when
  nothing has been heard, and clears at the next report; the card stays when the printer turns
  Not connected. Stop following, for the sender only and only once the print had started, is on the card
  and in the printer details, asks in a confirmation, and ends with "Stopped following your print on
  Shop H2S. How it ended is not known."; each refusal shows the fresh figures, and a print printer
  delivery gave up after a day says so in its own sentences. After too many requests, the link is
  off for the wait printer delivery names, with its sentence beside it, on the card or in the
  printer details, also for a print sent from another tab, and a press during the wait sends
  nothing. Neither is ever shown as a failed or a
  finished print.
- **The last-print note and coming back**, as [The user's last print](#the-users-last-print) and the
  first row of [Coming back to running work](#coming-back-to-running-work) describe them: the card
  of the last print at the top of the Send step, and "Your print finished at 11:25 am." on another
  step a returning page opens until the user leaves it, gone 12 hours after the print finished or when the user sends again. A
  returning page whose plate has a print, running or ended with its sliced file still kept, opens on
  the Send step, whatever the slicer says of the slice: running, the card and "Back where you were.
  You had sent your plate to Shop H2S before you left; its progress is below."; finished, the note;
  failed, the failure on the card. The page asks for the user's own prints only once the printer's
  status has answered, so a front server without a printer is never asked; a returning page
  therefore opens its step only once the printer's status has first answered, which a slow
  printer status delays by as long.
- **The whole, by keyboard**: a plate is taken from the Parts step through Send to a print's end by
  keyboard alone, against the stand-in, as a test. Pictures of the step after Send beside the
  mockup's, at each stage, waiting, failed and finished, and of the screens the mockup never drew (a
  print gone quiet, Stop following, a cancel too late, a returning page's print), at four widths,
  are kept with
  [the build record](../docs/orchestration/printer/records/wizard-p3-after-send-quiet-last-print-whole.md).
- **Following a print**: the page follows a print's progress as it follows a slice's, and takes the
  first report after a restart of the front server as the current one, since the server may then
  number its reports from lower than the page saw. When the front server says the page asks about
  the printer too often, the page waits as long as it is told and asks again, showing nothing.
- Two gaps between the mockup and what can be known remain
  ([the record of the batch that closed the rest](../docs/orchestration/printer/records/printer-join-2-wizard-browser.md#decisions-made)):
  while a plate is on its way to the printer, the icon, the details and the print card all show the share of the file the printer has received, with its bar, but no time left or
  expected finish, and no layer, until the printer itself reports them, where the mockup showed
  figures from the slice's own estimate from the start; and a failed print's folded Details say
  what the printer reported (its own error code, and that its screen shows the fault with its own
  help), not what to check, which only the printer's own help knows.

- **Joined with the real front server and relay**: the real wizard has been walked in a browser
  over the real front server, the real relay, the real connector and the simulated printer, on one
  machine: from a page with no printer paired, through pairing in the printer details, slicing
  and Send, to a finished print and the last-print note, the print card and the icon following
  every stage; and a restart of the front server during a print; and once with the real
  Orca. The common cases around it (a send refused because another user's plate got there
  first, Cancel sending in time and too late, a refresh, the connector switched off during a
  print, unpairing) are held by the wizard's own tests against its stand-in. Where the two sides read the contract differently is recorded beside the build records
  ([the seam of the wizard and the front server for the printer](../docs/orchestration/printer/seam-wizard-front-printer.md)).
- **Replaced: the paired printer's name on the Layout step.** The line of plate figures was to
  name the paired printer. Stage 2 gives it the plate's sizes only and names the plate's target
  in the plate summary instead ([What is on the step](#what-is-on-the-step)), so this item will
  not be built.
- **Built: the printer connector's one name.** Every sentence the wizard shows, and the page
  on how to pair a printer, say "the printer connector" and "the computer the printer
  connector runs on", never the connector's names of before its rename.
- **Printer delivery after the first prints at the H2S**
  ([the design](../docs/specs/2026-12-03-printer-after-first-prints-design.md),
  [its implementation plan](../docs/plans/2026-12-04-printer-after-first-prints-plan.md)).
  Built against the wizard's stand-in of the front server, fed the shapes the contract fixes: the
  page asking every second after a pairing until it is done; the print card's ticks for the
  stages the printer was seen in, no figure until it is this print's, and a
  print waiting for a person in the printer's own words; the card for a user of the group who
  did not send the print, and one line for how a print ended; and Stop print on the card, with
  its question and its refusals; Send turned off for a plate sliced for another nozzle, with the
  sentence naming both nozzles; and "Print from", the filament source chosen on the Send step,
  one line for each source the printer reports with its colour, material and name, the source the
  relay preselects already chosen, a warning naming both materials for a spool that may not be the
  plate's, an empty slot that cannot be chosen, and the step as before when the printer reports no
  filament sources. What the printer reports of its nozzle and its spools is read as believed until
  it is seen from the H2S; the page only shows the verdict it is given.

Of phase 3, what the page does about signing in, signing out and the group is built, tested
against stand-ins for the front server, and joined with the real front server's sign-in
against a stand-in for Onshape; it has not yet met real Onshape. A page whose requests are refused for want of a sign-in makes the trip by itself
at a quiet moment, which now also waits while a box, a menu or a question is open over the panel;
a page that comes back from the trip still refused shows the message with Sign in with Onshape in
place of the step and does not leave again by itself. Sign out sits under Back and Next on every
step. Where the page runs is one
piece of its own that says how the trip is made and whether there is a Sign out link, so that the
page in Onshape's panel in phase 4 changes those two
things and nothing else. Both stand-ins for the front server now refuse a request that changes
something without the wizard's mark, as the front server does from this phase, so every test shows
the page sends it. Whether progress reaches the page unheld through the hosts is measured by a
command run by hand against the hosted address, which follows one slice two ways at once; its
answer waits for the hosted service.

What waits for the real printer. Everything else above is built and joined against the simulated
printer, and unproven at the H2S. What a real printer reports while it heats, waits and fails, and
so the words under the card's track, the sentences of a failure and the error codes its Details
name, is known only once it is recorded. How to pair a printer is the documentation page "Set
up a printer" ([its source](../docs/user/pages/set-up-a-printer.md)), written from the code as
built, and has not been followed at a real printer by someone new to it.

Of stage 1 of [the plan before other Onshape groups](../docs/plans/2026-12-17-before-other-groups-plan.md),
which ships the configuration's new form and Orca's wider catalog before any screen to edit
them, the page's reading of the configuration is built (Thu 2026-12-17), tested against
stand-ins for the front server and joined with the real front server and slice service.
What a user sees that changed:

- **Filaments are listed by name,** capitals and small letters counted alike, and the
  Filament menu shows no colour, since the configuration no longer holds one.
- **A new plate still starts on PETG · Structural,** as it did before, though G-Flex PETG now
  comes first in the list.
- **The configuration is read again** at every move between steps, when the user comes back
  to the page and when the Filament or Profile menu opens (at most once a second); a filament
  or profile that went says so, ending "The parts now use PETG · Structural."
- **Stage 1 sliced only for the H2S with its 0.6 mm High Flow nozzle.** Slicing for the
  Onshape group's own printers came with the printers list in stage 2.
- **G-Flex PETG is sliced as Orca's Generic PETG with 29 settings of G-Flex's own over it.**
  The file the printer runs is the same as before but for the lines that name profiles, and
  the summary names "Generic PETG" as the filament profile, with G-Flex's own filament
  identifier, so the printer still matches the spool. That every built-in profile slices to the same file was
  seen on the real Orca, against the code of before, on Thu 2026-12-17.
- **A plate sliced by the page of before shows as changed** after the deploy and is sliced
  again, since what the page sends for it now carries the nozzle and the filament's own
  settings.

What stays believed: that every group's saved configuration, turned into the new form, slices
as before is shown only by the slices made after the deploy. Stage 2 then greyed a filament
Orca's catalog no longer has, "Can no longer be sliced", and said in the configuration area
that differences could not be used.

Of stage 2 of [the plan before other Onshape groups](../docs/plans/2026-12-17-before-other-groups-plan.md),
which brings several printers, other Bambu Lab models and the configuration area, the page's
part is built (Thu 2026-12-17), tested against stand-ins for the front server, and joined with
the real front server, relay and printer connector against two simulated printers, the second
added from the page and sent to while the first prints. Shipped Sat 2026-12-19. What a user sees:

- **The gear in the header** opens the configuration area, with its Printers section (printer
  connectors paired, printers added, changed and removed) and For download
  ([The configuration area](#the-configuration-area)).
- **Each plate is for its own printer or printer type and nozzle,** by a rule that starts it on
  the printer the user last sent to ([Which printer a plate is for](#which-printer-a-plate-is-for)),
  named in the plate summary's third line.
- **The Settings step** has Printer and Nozzle, greys what does not fit, names the Orca print
  settings taken, and holds Next when the profile asks more than the printer type takes
  ([The Settings step](#the-settings-step)).
- **The Layout step's line of figures** gives the plate's sizes only, and the layout follows a
  change of plate size around the centre ([What is on the step](#what-is-on-the-step)).
- **The Send step** chooses among the printers, says what a change means, waits for the right
  nozzle and points to a free printer
  ([Choosing the printer at the Send step](#choosing-the-printer-at-the-send-step)).
- **The printer-status icon** counts several printers, and its details list them
  ([Several printers](#several-printers)).

What reaches a printer is unproven at the H2S and on any printer but the simulated one. Not built
yet: keeping a plate's sliced files for other printer types beyond the page's memory, and
showing one again on return to its printer type. Two behaviours are open:
[Saving while the slice service cannot be reached](#saving-while-the-slice-service-cannot-be-reached)
and [Choosing a printer type of another plate size at the Send step](#choosing-a-printer-type-of-another-plate-size-at-the-send-step).

Of stage 3 of [the plan before other Onshape groups](../docs/plans/2026-12-17-before-other-groups-plan.md),
which brings the screens that edit filaments and profiles and the History, the page's part is
built (Sun 2026-12-20), tested against stand-ins for the front server, every screen of the
configuration area of the three stages held to the area's six rules at four widths, and a walk
through the new screens in a browser; the History's save, Download and Put back from a file are
joined with the real front server. Shipped Sun 2026-12-20. What a user sees:

- **A section for each filament** in the configuration area, with its profiles, its name and
  Remove this filament, and **Add a filament** from PenguinSlicer's catalog
  ([Filaments and their profiles](#filaments-and-their-profiles)).
- **A profile's screen** with its name, what it is for, its Layers, what it changes, its own
  advanced settings with both flows, and Add a profile and Remove this profile.
- **The History**, with Download, Put back and Put back from a file ([The History](#the-history)).
- **Advanced settings' Filament tab and Save as profile** on the Settings step, and a profile
  holding a setting PenguinSlicer no longer has refused before the slice
  ([Advanced settings](#advanced-settings)).
- **A sliced plate keeps its sliced file when the configuration changes,** with the line and
  Slice again on the Preview and Send steps ([The configuration in use](#the-configuration-in-use)).

What stays believed: the file chooser and Download inside real Onshape's panel. The page's line
for Put back from a file records the chooser's first use, and another records each press of a
History entry's Download, with the entry and nothing of the file; whether the file then reached
the user's computer only the user sees. The joined suite does not carry Put back by an entry, the filament values or the
profile check through the real front server: each is held by the front server's suite against
the contract's examples, from which the page's stand-ins are made.

Of [the user documentation](../docs/plans/2026-12-21-documentation-plan.md), the page's part is
built (Mon 2026-12-21) and shipped that day, tested on Node against the rendered help texts, in
Chromium at the three widths, and joined with the real front server for the help link: the help
icon on the header, advanced settings and the configuration area; the help overlay with the
help text of the screen the user is on and its link in a new tab; the two help lines on their
own budget; the reload waiting while help is open; every link to a documentation page in one
place; and the command that takes the documentation's pictures
([The help icon and the help overlay](#the-help-icon-and-the-help-overlay)). What stays
believed: the overlay and its new tab inside real Onshape's panel, which the help lines show at
their first use there.

Of [the printer choice](../docs/plans/2027-01-01-printer-choice-plan.md), the five steps, the header
and the printer details are built, tested against stand-ins for the front server and not yet joined
with the real one:

- **The printers of every configuration in one menu,** on the Settings and Send steps and in the
  printer details, and the filaments and profiles that follow the printer chosen
  ([The configuration in use](#the-configuration-in-use)).
- **A new plate starts on the last printer,** kept by the front server
  ([Which printer a plate is for](#which-printer-a-plate-is-for)).
- **The gear on the top line, and the plate summary on every step** ([The header](#the-header)).
- **A send and a print that is followed** name their own printer and its configuration
  ([Choosing the printer at the Send step](#choosing-the-printer-at-the-send-step)).

| Phase | What of the wizard is built |
|---|---|
| 2, one machine | The page opened directly in a browser, signed in by the front server's development identity through the page's own sign-in trip. The stored work tied to its user, every stored plate cleared for a different user. The panel, the header, and all five steps: parts from binary STL files, with the switch that says how they are read, and Remove all parts; the Settings step and advanced settings; the Layout step with laying on a face, auto-orient, Arrange and the placement check; the Preview step with slicing, every slice failure and the layer preview; the Send step with Download as its one button. The workers. The browser's storage with a plate for each tab, sending each part once, coming back, progress streams, retrying, and reloading for a new version. The wizard's reports about itself. The mark on every request that changes something (checked by the front server from phase 3) |
| 3, hosted | Signing in with Onshape by the page's own trip, Sign out, and the message in place of the step for a page that comes back from a trip still not signed in. A trip that fails at Onshape ends on the front server's plain page, not the wizard's |
| 4, inside Onshape | The page in Onshape's panel, with parts picked in Onshape and their units, its storage kept apart from a tab's, the Connect button with its small window and the sign-in that follows Onshape's. After the first use in real Onshape (Sun 2026-12-06), built against the fakes: the one policy for retrying with Try now and Stop, three tries for a request that costs a call to Onshape, the sign-in checked when the panel opens, Connect centred in place of a step, a repeat click that costs nothing, and an arriving row that says it is waiting |
| 5, the real printer | The printer-status icon and the printer details; pairing and unpairing; Send, the print card (also for a print the user did not send), Cancel sending, Stop following; the card of the last print on the Send step and the last-print note elsewhere; the estimate of a print's time left; coming back to the Send step. The paired printer's name on the Layout step's line of figures was replaced in stage 2 |
| Before other Onshape groups, stage 1 | The configuration read in its new form and worked out from Orca's catalog for the H2S with its 0.6 mm High Flow nozzle, read again at every step move, on coming back to the page and when a menu opens; filaments by name with no colour; a new plate on PETG · Structural; the choice kept through a rename |
| Before other Onshape groups, stage 2 | The gear and the configuration area with the Printers section and For download; the printers list; each plate's own target and nozzle chosen; the Settings step's Printer and Nozzle with the check of the profile; the Layout step's sizes and the move around the centre; the Send step's printer choice; the icon and its details for several printers. Not built: sliced files for other printer types kept beyond the page's memory |
| Before other Onshape groups, stage 3 | A section for each filament with its profiles and its name, Remove this filament, Add a filament from the catalog; a profile's screen with its advanced settings, Add a profile and Remove this profile; the History with Download, Put back and Put back from a file, and the page's line for the file chooser; advanced settings' Filament tab and Save as profile; a profile holding a lost setting refused before the slice; a sliced plate keeping its sliced file when the configuration changes, with Slice again |
| The user documentation | The help icon on every screen and the help overlay with nineteen help texts, its help lines, every link to a documentation page in one place, and the command that takes the documentation's pictures |
| Import from Bambu Studio or Orca Slicer | The section that reads the files the user exported from either program and adds their filament and process presets in one save |
| The printer choice | One Printer menu over every configuration, with filaments and profiles that follow the printer; the last printer as the start of a new plate; the gear on the top line; the plate summary on every step; sends and followed prints that name their printer's configuration |
| Claude prints | The Claude screen; "with Claude" beside a name; the plate engine, which runs the wizard's own code on the server for Claude's tools |

## What is undecided or unmeasured

### The risks to try first in phase 2

Two things could each show that part of this design cannot be built as written, and both
can be tried before the rest of the wizard exists. They come first because of what a
failure would change, not because of their size. How each trial is run is in
[README-details.md](README-details.md).

**The layer preview's speed on a machine without a graphics card.** To be learned:
whether any way of drawing meets 10 frames a second there, at the largest plate, with
the look that is required. Why it matters: the one method tried took 4 to 21 seconds a
frame on such a machine, which made Chrome lose every 3D view on the page, so the target
asks for roughly a hundredfold improvement and will shape the method more than any other
requirement. The decision that depends on it, if no method gets there: the largest plate
that can be previewed is made smaller than the largest that can be sliced, and the step
says so; or a machine without a graphics card is declared unsupported for the Preview
step; or the target is lowered, at which the step is usable but sticky.

*Tried on Fri 2026-11-27 and measured again on Sat 2026-11-28, and the target is met
there.* Three ways of drawing were tried on
three real sliced plates (two of each of the robot's eight parts with supports, 8.8 MB;
twelve of its largest block with supports, 14.1 MB; 150 spacers, 2.7 MB), on the agents'
machine (8 processors and 12 GB, shared with other work at the time), in the Chromium the
wizard's tests use. All three draw every line as a small box as wide as the line and as tall
as its layer, so that stacked layers close into surfaces: that is how the look has no combs
and no show-through. Drawing every box in every frame managed one to ten frames a second
and held the page for up to seven seconds. The way the Preview step is built on draws, while
the view is turned or the layer bar dragged, only every fourth or eighth layer, each of those
boxes as tall as the layers it stands for, which keeps the four colours and the shape; when
the view comes to rest it draws the full look a piece at a time, the ghost of what is still
to print last, over one to two seconds at the heaviest plate, without holding the page, and
shows it when it is whole. It kept 10 to 20 frames a second while turning and dragging on
all three plates, never held the page for more than a fifth of a second, drew the first
layer within three seconds and stayed under 1 GB at the heaviest plate. The margin is thin
on a machine busy with other work: at the heaviest plate the last run reached exactly 10
frames a second while turning, and an earlier one fell to 8.6 and held the page for 0.3
seconds; on the 150 spacers, one run of a later check held the page for a third of a second.
The look while moving is visibly coarser (some infill shows
on the sides of round parts); the full look is the one the requirements describe. The
figures, the renders and the reasons are in the trial's
[record](../docs/orchestration/phase-2/records/wizard-1a-trial-preview.md). Still the
owner's: the renders, looked at one by one, and the frame rate in Chrome on the Mac.

**Laying on a face, auto-orient and Arrange on real exported parts.** To be learned:
whether the rules for round sides sort the unequal facets of a part exported from
Onshape; whether auto-orient's choices on real robot parts are ones a person would agree
with; and whether all three meet their times on a part of 150,000 triangles and a plate
of 150 instances. Why it matters: all three are new code, proved so far only on the
mockup's seven generated parts. The decision that depends on it: tuning the rules and
their angles changes nothing a user sees and needs no decision; if no rule sorts real
round sides well, the Layout step offers fewer patches and leans on the bounding-box
patches, which is a visible change and comes back for a decision.

What the trial found, on Fri 2026-11-27, on the machine without a graphics card: all
three meet their times with a wide margin (the figures are under
[How well it must do it](#how-well-it-must-do-it)), and, after three rules were tuned on
the real parts ([Finding the faces a part can lie on](#finding-the-faces-a-part-can-lie-on)),
every flat face of each of the robot's eight parts has its patch, and the round sides of
the robot's pulley and of the made hub give no patches of their own: each part gets its
two end faces and four bounding-box patches for its rim. Two things remain the owner's:
a look at each part's picture, to say whether its chosen way and its patches are what a
person would choose; and round parts exported from Onshape at its coarse and fine
settings, which only the owner can supply. Until they come, the round parts tried are
the pulley and the Inner Spacer, which turns out to be a thin square plate with rounded
corners, so the pulley is the one real round side the rules have met. The pictures and what was seen in them are in
[the trial's own notes](trials/geometry/README.md).

### Still open in the design

Seven things a user would see are not decided. Each says what it is, what is known, the
options with what each costs, and a recommendation.

#### A quick change whose value is not on its menu

**What it is.** Each of the four quick changes offers a short list of values (Infill 10,
15, 20, 30, 40, 50, 90 and 100 percent; Walls 2, 3, 4, 5 and 6; Supports Off and On; Bed adhesion
Auto, Brim, Raft and Off), while the setting under it can hold any value the table of
settings allows. The profile's own value may be off the list (a profile with 18 percent
infill, or seven walls, or a mouse-ear brim), and so may a value the user set in advanced
settings. The owner's review of Wed 2026-12-02, which set the Infill and Walls values,
restated that such a value shows as one more entry at the menu's top. What the
menu then shows is the owner's to decide. The Settings step, built in phase 2, does what is
recommended below, the first option, until the owner answers.

**What is known.** The mockup draws the menus from these lists only, and its made-up
profiles never meet the case. Counted when the Settings step was built: none of the 16
process profiles of the pinned Orca's catalog has a value off any of the four lists, so the
case comes only from a configuration profile's own changes (the hand-written example's
"Stiff bracket" has 35 percent infill) and from advanced settings.

| Option | What a user sees | What it costs |
|---|---|---|
| The value off the list is one more entry of the menu, at its top, written as advanced settings writes it ("18 %", "Mouse ear") and chosen; picking another value replaces it, and the entry stays while it is the profile's value | The true value, always; the menu never claims a value the plate will not be sliced with | A menu whose entries vary by profile; a little more to build and test |
| The menu shows "Other: set in advanced settings", which opens advanced settings at that setting | That the value is set elsewhere, without what it is | A sentence of the wizard's and a link; the user must open advanced settings to learn the value |
| The menu shows the nearest value on its list | A value that is not the one the plate will be sliced with | Nothing to build, and a quiet lie: the plate summary and the menu disagree |

**Recommended:** the first.

#### After a print is no longer followed

**What it is.** A print stops being followed in two ways: its sender confirms Stop
following, or printer delivery's relay gives the print up after a day (24 hours) without
word.
What the printer-status icon and the printer details show afterwards is not decided.

**What is known.** Printer delivery ends such a delivery job as stopped following or as
given up, two endings apart from a failed print, each with a sentence that the outcome is
unknown. The icon's "Failed" means a fault at the printer that
someone has to see to, and the printer details' Failed row says when the print stopped
and at which layer; neither is true here. The connector is still silent at that moment, so
the printer's own state is not known either.

| Option | What a user sees | What it costs |
|---|---|---|
| A state of its own: the icon shows what the connector reports once it is heard from (Not connected until then), and the printer details carry one line until the next print, "PenguinSlicer stopped following Alex Chen's print at 11:40 am. PenguinSlicer does not know how it ended." or "PenguinSlicer stopped following Alex Chen's print after 24 hours without news. PenguinSlicer does not know how it ended." | The truth, in words that never say the print failed | Printer delivery must report this ending apart from a failure at the printer, which is an ask on it; the line is the wizard's, since it is a state |
| Shown as Failed | A red icon and "failed" for a print that may have finished well | Nothing to build. It sends someone to the printer to look for a fault |
| Nothing is shown | The print vanishes from the panel; the sender, coming back, finds no trace of it | Nothing |

**Recommended:** the first. Printer delivery's guide notes its part of it, an ending
reported apart from a failure at the printer
([its pointer](../delivery/README.md#what-the-wizards-guide-asks-of-printer-delivery)).
What is built is the first, on both sides, with the two lines given under
[the printer details](#the-printer-status-icon), in the words of the design of Mon 2026-12-07
("PenguinSlicer stopped following Alex Chen's print at 11:40 am. PenguinSlicer does not know
how it ended."); the owner may overrule it. Since that design the icon has no Failed at all
([The last print's ending](#the-last-prints-ending)), so the second option no longer exists.

#### Saying that a part will need supports

**What it is.** The Layout step shows no mark that a part will need supports, since
nothing is said about orientation, and auto-orient gives a part that needs supports
whichever way it lies the least bad answer with nothing said.

**What is known.** The first hint that Supports should be on comes as an empty-layers
failure on the Preview step, with its one-button fix. How often real parts meet that
failure is not known.

| Option | What a user sees | What it costs |
|---|---|---|
| Leave it so | The failure on the Preview step, and one button that turns Supports on and slices again | Nothing. A slice is spent to learn it |
| Warn on the Settings or Layout step when the plate's overhang is large and Supports is off | An amber line before slicing | A threshold tuned on real parts; a warning that is wrong either way teaches users to ignore it |

**Recommended:** leave it until real parts show how often the failure happens.

#### Who writes the one-line description of a plate

**What it is.** The description that other users of the group read while a plate prints
("8 instances of Gusset Plate") is written either by the page, with its send, or by the
front server, from the plate configuration.

**What is known.** The description is shown on other users' panels, on the print card of
another user's print and in the printer details.

| Option | What a user sees | What it costs |
|---|---|---|
| The page writes it | The same words | The simplest to build. Another user's panel shows text that a page made up, which a changed page could make say anything |
| The front server writes it and hands it to the relay with the send | The same words | A little more in the front server. No panel ever shows text a page made up |

**Recommended:** the front server. The front server's and printer delivery's guides note
the same recommendation from their sides. What is built is that recommendation, which the
owner may overrule: the page sends no description, and the front server writes it.

#### Saving while the slice service cannot be reached

**What it is.** A save in the configuration area passes through the front server to the slice
service, which checks the configuration. While the slice service cannot be reached, for
instance during its deploy, the save cannot be made.

**What is built.** The save is retried quietly, as every request is under the one retry policy:
the form reads "Saving…" for as long as the retries last, and after five minutes the panel line
under the step tabs says the server cannot be reached, with Try again. Nothing is said on the
form itself. The later mockup draws a screen where the form shows the service's sentences at
once.

| Option | What a user sees | What it costs |
|---|---|---|
| Keep it as built | "Saving…" for up to five minutes, then the panel line; a deploy's short gap passes unseen and the save is made | Nothing more. A longer outage keeps the user waiting with no word on the form |
| The mockup's screen | The service's sentences on the form at once, the change kept, Save to press again | The save must stop its quiet retries for this one refusal, against the one retry policy, and every short gap of a deploy then shows a failure the user must answer |

**Recommended:** keep it as built, since a deploy at any moment must interrupt no user and the
panel line already says what happens after five minutes. Not known: how long the slice service
is out of reach in a real deploy of the hosted service.

#### Choosing a printer type of another plate size at the Send step

**What it is.** At the Send step a user may choose a printer whose printer type has another
plate size than the sliced plate's. The design says the change line comes first, with **Lay out
for** to move the parts onto the new plate or **Slice for** to open the Preview step, and
nothing moves until one is pressed.

**What is built.** The plate takes the new size at once: every instance moves around the
centre straight away, the sliced plate no longer stands for the plate, and the page can go back
to the Preview step and slice again by itself; which of the change line and the new slice shows
first depends on timing. Go back puts everything back.

| Option | What a user sees | What it costs |
|---|---|---|
| Keep it as built | The parts move and may be sliced again without a press | Nothing more. The user may meet a slice they did not ask for, and the line's buttons may come after it |
| Move the parts only on Lay out for or Slice for | The design's: the change line first, nothing moved or sliced until a press | The configuration and the plate's size, which follow the plate's printer type at once today, must wait for the press; a change in the working-out of the configuration per plate. Stage 3's work on a plate open while the configuration changes holds a newer configuration back while the plate is sliced, but not a change of printer type, so it does not settle this |

**Recommended:** move the parts only on the press, as the design says, as a piece of work of its
own ([its backlog entry](../docs/plans/penguin-slicer-plan.md#a-change-of-plate-size-at-the-send-step)).
Not known: how often a group's printers differ in plate size.

### Unmeasured

Each item says what is to be learned, why it matters and what depends on it. How each is
measured is in [README-details.md](README-details.md).

#### What only real Onshape can settle

To be learned in phase 4: whether Onshape tells a panel the user and the company, and
whether the trip to Onshape can be invisible inside the panel
([To be confirmed inside Onshape, in phase 4](#to-be-confirmed-inside-onshape-in-phase-4));
how wide and how narrow the right panel can be dragged, since Onshape publishes no
limits; whether the panel, and so the page, stays open as the user moves between a
document's tabs; whether full screen works from inside it; how Onshape's trackpad
gestures sit beside the Layout step's; and whether Chrome keeps allowing an embedded
page its cookie and storage. Why it matters: the sign-in that is never felt and the
stored plates both rest on the last of these inside the panel. What depends on it: what
happens when Chrome withholds the cookie is the front server's item
([The cookie inside Onshape's panel](../front/README.md#the-cookie-inside-onshapes-panel)).

#### Whether the browser's storage reliably holds a full plate

To be learned: how often a browser refuses to store a part or clears a site's storage,
with a full plate of 25 parts of 7.5 MB for each of several tabs, in a tab in phase 2
and in Onshape's panel in phase 4, where the allowance may differ. Why it matters: it is
far more than a page usually stores, and a plate for each tab multiplies it. What
depends on it: if refusals are common, whether the 12 hours a plate is kept, or the
number of plates kept at once, must come down.

#### Whether progress reaches the page unheld when hosted

To be learned, with one slice on the hosted service in phase 3: whether Cloudflare and
Railway pass a progress stream on without holding it back, which neither promises. Why
it matters: the slicing card shows a slice as it happens only if they do. What depends
on it: if one holds it, the page asks for the latest progress report every
second or two instead, and the user sees progress up to two seconds late. The item is
the front server's
([Whether progress arrives as it is sent](../front/README.md#whether-progress-arrives-as-it-is-sent)).

### Open in the other guides

Each of these is owned by another component's guide, with its options and a
recommendation there. It is listed here because its answer changes what a user sees or
what the page does.

#### A configuration that names a profile the catalog has lost

Each filament of a configuration is made from a filament of Orca's catalog, named by Orca's
name, and those names belong to the Orca version the slice service runs. Who notices a configuration that
names one that version no longer has, and what a user of that group then sees, is open until
Orca is first upgraded, the only time a name can be lost. As built, the page tells nobody: a
profile of such a filament cannot be worked out for the printer, so the Preview step says the
filament or profile is not one the configuration offers and sends nothing. The line the page
is to write to the server's log when it first meets a lost name is designed and not built.
The item is the front server's and the slice service's
([A configuration that names a profile the catalog has lost](../front/README.md#a-configuration-that-names-a-profile-the-catalog-has-lost)).

#### The limit on wrong pairing codes

Wrong codes are limited for each user. The figure is printer delivery's, and is built at
ten a minute for each user, with the reasoning in its guide
([The rate limits](../delivery/README.md#the-rate-limits)). The sentence is printer
delivery's and names the wait that the figure gives, at most a minute: "Too many wrong
codes. Wait a minute, then try again.", as quoted under
[Pairing a printer](#pairing-a-printer). Nothing here is the wizard's to decide beyond
showing the sentence.

#### Open items of the other guides that would change the panel

- **A user's fifth progress stream.** One user may hold at most four progress streams, on
  slices and on prints together, and the front server refuses a fifth, as built, with the
  figure open to the owner in its guide
  ([The fifth progress stream](../front/README.md#the-fifth-progress-stream)). With a
  plate for each tab, a user with several tabs slicing or following a print could meet
  that limit, and what the fifth tab shows is not designed. It is the wizard's to
  settle once the figure is ruled on. One answer needs nothing new of the front server:
  the page without a stream asks for the latest progress report by a short request
  every second or two, and the user sees progress up to two seconds late.
- **A send repeated while its delivery job is live.** The repeat is answered with the
  delivery job already under way, which the page follows as if its first answer had
  arrived. That is printer delivery's recommendation, and what is built
  ([A send repeated while its delivery job is live](../delivery/README.md#a-send-repeated-while-its-delivery-job-is-live)).
- **Unpairing while a print is followed.** The wizard withholds Unpair then, and the
  relay refuses it too, naming the printer. That is printer delivery's recommendation,
  and what is built
  ([Unpairing while a delivery job has not ended](../delivery/README.md#unpairing-while-a-delivery-job-has-not-ended)).
- **Pairing again.** A group that types a code while it has a printer is refused with
  printer delivery's sentence (the group already has a printer, unpair it first), and
  until a pairing's connector finishes it the printer details say that pairing is not
  finished; a pairing not
  finished within fifteen minutes is removed. Those are printer delivery's
  recommendations, and what is built
  ([Pairing again: three cases](../delivery/README.md#pairing-again-three-cases)).
- **An old connector.** The printer details tell the group when its connector cannot do
  something PenguinSlicer can, with how to bring it up to date. They show no code id or
  build time: those are for support, in the log. That is printer delivery's
  recommendation, and what is built
  ([Connector versions](../delivery/README.md#connector-versions)).
- **What the printer's required mode costs a group,** which the page on how to pair a
  printer must state once it is known
  ([The printer's required mode](../delivery/README.md#the-printers-required-mode)).
