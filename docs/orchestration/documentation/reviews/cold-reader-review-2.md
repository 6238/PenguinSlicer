# Cold-reader review 2 of the PenguinSlicer documentation export

Read as: someone who has 3D printed before and knows Onshape, and has never seen
PenguinSlicer. Only the files in the export folder were read.

Names used in this review: "how-to page N" is the Nth page of the reading order
(1 getting-started, 2 set-up-a-printer, 3 print-parts, 4 watch-a-print,
5 run-the-printer-connector, 6 filaments-and-profiles, 7 when-something-goes-wrong).
"Reference page" is any other page. Each finding gives the file, the heading and the
sentence.

## Verdict

The seven how-to pages tell one coherent story that a newcomer can follow from
sign-in to a recovered printer, and almost every product term is explained in the
sentence where it first appears or by a glossary entry that stands by itself. One
contradiction is blocking: the errors page and three other pages disagree about where
a rejected access code or a changed IP address is entered. The remaining findings are
stumbles: a handful of contradictions between the errors page and the step pages, two
steps that cannot be carried out exactly as written, an example whose values change
nothing, and lookup sections on the errors page whose headings promise something else
than they hold.

Counts: 1 blocking, 20 should-fix, 24 minor.

## Blocking

**B1. Where a rejected access code or a new IP address is typed: the errors page says
the printer details, three other pages say the printer details have no such field.**

- errors.html, "Not connected", table row "The printer rejected the access code.":
  "Type it under **Change the access code** in the printer details and press **Save**.
  The field then says 'The printer accepted the new access code.'" The row "A different
  printer is at IP address …" says "type it under **Change the IP address**". The
  paragraph above the table says "A rejected access code and a different printer at the
  address say instead what the field under the steps will show."
- printer-status.html, "No printer": "The details hold no fields to change the access
  code or the IP address, and no way to remove a printer: those are on the printer's
  screen in the configuration area."
- when-something-goes-wrong.html, "Troubleshooting the printer connector", step 5:
  "This is the only place to change the access code", meaning the Printers section.
- printers-section.html, "Changing the access code or the IP address": "This is the one
  place to change a printer's access code or IP address."
- The picture on the errors page itself (assets/printer-not-connected.png, directly
  above the table) shows steps that send the reader to "the configuration's Printers
  section", not to a field in the printer details. The sentence after the table ("With
  several printers … The steps then send you to the printer's screen in the
  configuration area") hints that one printer and several printers differ, but no page
  says so.

A reader with this message open looks for a field that, by three other pages, is not
there. The reader needed one statement of where the value is typed, the same on every
page, and if the place differs with one printer and with several, that said outright.

## Should-fix

**S1. Getting the PenguinSlicer icon into Onshape is not described.**
getting-started.html, "Where it runs": "Whether PenguinSlicer's icon is in Onshape
depends on PenguinSlicer having been added to your Onshape account. If you cannot find
it, use the Chrome tab". How-to page 3 is titled "Print parts from Onshape" and follows
Sam in Onshape's right panel. A reader without the icon is not told how PenguinSlicer
is added to an account, or whom to ask, so cannot follow the example as shown.

**S2. The Windows download step does not say how to save the file where the next step
expects it.**
set-up-a-printer.html, "Run the printer connector the first time", step 6: "On Windows,
open https://penguinslicer.popcornpenguins.com/connector.py in the browser and save the
file into the folder." A browser either shows the file as text or saves it to the
Downloads folder; the step does not say which to expect or how to get the file into the
new folder. Step 7 then fails with a missing file, and the remedy for that is on how-to
page 5 ("If a command does not work"), not here.

**S3. "turn supports off there" cannot be resolved.**
print-parts.html, "Settings", last paragraph: "On an H2S with a 0.8 mm nozzle, every
built-in profile fails at the Preview step, as page 2 said: turn supports off there."
"There" can be the Preview step (the last place named) or the Settings step (the
section the sentence is in). The reader needed "set the Supports menu to Off on this
step", if that is what is meant.

**S4. The H2S 0.8 mm nozzle caveat is told in nine places with three different
remedies.**
set-up-a-printer.html "The nozzles" ("To print with it, turn supports off");
print-parts.html "Settings" (as S3); settings-step.html "The H2S's 0.8 mm nozzle"
("choose another nozzle, or use a profile with supports off"); preview-step.html "Slice
failures"; printers-section.html "The nozzles"; printer-models.html "The H2S's 0.8 mm
nozzle" ("turn supports off in advanced settings for the parts, or save such a
profile"); built-in-profiles.html "Where the profiles do not slice"; errors.html "The
H2S's 0.8 mm nozzle"; help text step-settings (no remedy at all). No page says whether
setting the Supports quick change to Off is enough, which is the first thing a reader
would try. The reader needed one remedy, worded once and the same everywhere.

**S5. The printer-status icon is said to read "Printing" before "Preparing", with no
reason given.**
watch-a-print.html, "The printer-status icon and the printer details": "**Printing**
while the print starts, then **Preparing**, then **Printing** with a percentage, while
the printer works". Read cold, this looks like a mistake in the list. Only
printer-status.html ("Every state") shows that the word Printing is used for the state
Starting. The reader needed that said in the how-to sentence.

**S6. The pair-again instructions on how-to page 5 conflict with the page's own rules
when the printer connector is already running.**
run-the-printer-connector.html, "Check that it is running":
- "A line that says PenguinSlicer `no longer accepts the printer connector's pairing`
  … means it must be paired again. Start it: its window then shows a pairing code."
  The same page says "Start the printer connector only after the check said it is not
  running" and "Do not start a second copy". If the printer connector is running, the
  reference page (printer-connector.html, "Pairing") says its window already shows the
  new pairing code. The reader is not told to look at the running window first.
- "A line that says PenguinSlicer `did not recognise this printer connector's pairing`
  … Type `uv run connector.py pair` … then start it". `pair` refuses while `run` is
  running; that is only said under "If a command does not work". The reader needed
  "stop it first" in this bullet.

**S7. The example profile on how-to page 6 sets values the starting profile already
has, and the settings cannot be found by the names given.**
filaments-and-profiles.html, "Make a profile": "Sam wants a profile for brackets that
carry more load than Structural is meant for … Sam keeps Structural" as the start.
"Advanced settings in a profile", step 2: "Find the setting, by its section, and type a
new value. Sam sets the walls to 6 and the infill to 40%." built-in-profiles.html,
"The settings, profile by profile", gives Structural as Wall loops 6 and Sparse infill
density 40% already. So the example changes nothing, and a reader following along sees
the values already in place. Also, the settings are named "Wall loops" (Strength:
Walls) and "Sparse infill density" (Strength: Infill) in advanced settings, there is no
search box (advanced-settings.html, "Sections and quick changes"), and the step gives
neither the names nor the sections.

**S8. "Message", "notification" and their colours do not hold together.**
- when-something-goes-wrong.html, "Message colours": "Red holds you on the step until
  it is fixed". parts-step.html, "Limits": the 26th part gives "a red message at the top
  of the step" which "closes with ×, and goes by itself when you remove a part or leave
  the step", and nothing is held.
- when-something-goes-wrong.html, "Notifications": "A notification is a card at the top
  of a step, closed with ×." No colour is given for a notification. parts-step.html,
  "Refusals and notifications", picture caption: "A part refused for its size, with the
  red message at the top of the step", while the text under it calls the same thing a
  notification. errors.html, "Adding parts": "These show on the Parts step, as a
  notification", though the table includes a red message that holds Next and amber
  lines on a part's row.
The reader cannot tell whether a notification is a kind of message, whether it has the
four colours, or whether red always holds.

**S9. errors.html contradicts layout-step.html on what moves after laying an instance
on a face.**
errors.html, "The Layout step", sentence after the table: "After you lay an instance on
a face, the instances it now overlaps are moved, as in 'Bracket #2 no longer fitted
where it stood, so it was moved to the nearest free spot.'" layout-step.html, "Laying
an instance on a face": "Laying an instance down never moves another instance. If the
instance no longer fits where it stood, it moves to the nearest free spot".

**S10. errors.html and the step pages disagree on the button of two slice failures.**
errors.html, "A slice that fails", "The settings", rows "This plate cannot be sliced:
its filament or profile is not one the configuration offers." and "Strong holds
pressure_advance, a setting PenguinSlicer no longer has.": Button "None: go back to the
Settings step with its tab". preview-step.html, "Slice failures", table: both rows give
**Back to Settings**. advanced-settings.html, "A profile that holds a setting
PenguinSlicer no longer has": "stops the slice at the Preview step … with **Back to
Settings**".

**S11. errors.html, "Warnings in amber", holds four of the many amber messages.**
The heading and the contents list promise the amber warnings; the section has four
rows and then the table of printer models. The other amber messages are under their
places ("Adding parts", "A slice that fails", "The configuration area", and so on). A
reader with an amber message goes to this heading first and does not find it. The
reader needed either a heading that says what the section holds, or a sentence at its
top saying that an amber message is listed under the place where it shows.

**S12. The messages of the line under the step tabs have no place of their own on the
errors page.**
errors.html is "ordered by where on the screen the message appears". "The server is
being slow. Your browser is retrying in 8 s." and "The server could not be reached."
appear only in the last paragraph of "Something went wrong inside PenguinSlicer", which
then says "That is not a failure of this kind". A reader looking by place finds no
heading for the line under the step tabs or for messages that can show on any step.

**S13. "The printer connector's screen" names two things.**
printers-section.html, "A printer connector's screen": the screen in the configuration
area, and "This is not the printer connector's own window on its computer."
printer-connector.html, heading "Its screen": "This section is about the printer
connector's own window on its computer, not about its screen in the configuration
area." errors.html, heading "The printer connector's screen": "This heading means the
printer connector's own window". Two headings use "screen" for the thing every other
page calls the window, and each has to correct itself in its first sentence. The
contents list of errors.html shows only the heading.

**S14. errors.html says `pair` runs the connection check.**
errors.html, "The printer connector's screen": "Its window shows its connection check
when you run `pair` or `status`." run-the-printer-connector.html ("`status` checks it …
`pair`, gives it a new pairing code"), printer-connector.html ("Its three commands",
"The connection check": "`status` runs the connection check") and the glossary entry
"connection check" give `status` only.

**S15. limits.html is announced as every limit and leaves several out.**
index.html: "Limits and figures: every limit, with its figure and its reason."
parts-step.html, "Limits": "Limits and figures lists every limit in PenguinSlicer."
Not on limits.html: the slice time limit of 240 seconds (preview-step.html, "Slice
failures"); the 60-second upload limit (parts-step.html, "Limits"); one slice running
and four waiting (preview-step.html, "Waiting for the slicer"); the 24 hours after
which a quiet print is given up (send-step.html, "Stop following"); the 30-day sign-in
(signing-in.html). In the other direction, "Profiles of one filament: 20" appears on
limits.html and on no page about profiles.

**S16. One line, two colours.**
errors.html, "Warnings in amber", lists "The configuration changed after these parts
were sliced." preview-step.html, "The configuration changed": "ends with one muted
line". filaments-and-profiles.html and when-something-goes-wrong.html call it "a line".

**S17. The rule for which printer new parts start on is stated only in a how-to page,
and the reference page refers to it without stating it.**
print-parts.html, "Settings": "The printer is the one you last sent to; the first time,
it is the first printer that is connected, by name." settings-step.html, "Notifications
on this step": "the parts move to the next printer by the same rules as new work". The
"Printer" section of settings-step.html gives no such rules. Also, "by name" in the
how-to sentence reads as either "alphabetically" or "identified by its name".

**S18. The help text for the Send step says nothing about the screen once a print is
under way.**
help-texts.txt, step-send: the text covers choosing, Print from and pressing Send. After
Send, the same screen shows the print card with **Cancel sending** or **Stop print**,
and later the last-print card (send-step.html). Someone who opens help while watching a
print finds nothing about what is on the screen.

**S19. How-to page 5 and how-to page 6 interrupt the arc from "a print" to "a
problem".**
when-something-goes-wrong.html, opening: "It builds on everything before it, page 5
most of all." Page 6 (filaments and profiles) sits between the two, and page 5 itself
already contains long troubleshooting ("Check that it is running", "If a command does
not work") before page 7 has explained how PenguinSlicer reports problems. Read in
order, page 5 feels like reference material in the middle of the story, and its last
section has to turn the subject around ("the next page turns to what you print with").
The reader always knows what comes next, because each page ends by saying so, but the
order of 5, 6 and 7 is the one place where the story is not a straight line.

**S20. The index promise about glossary links is not kept evenly.**
index.html: "A reference page links each of those words to Words PenguinSlicer uses".
Unlinked on first use in reference pages: "notification" (parts-step.html, opening of
"A part still arriving"; errors.html, "Adding parts"); "print card" and "last-print
card" (send-step.html opening list; errors.html, "The Send step and a print");
"summary" (layout-step.html, "The figures line"; advanced-settings.html, "Sections and
quick changes"); "slicing card" (preview-step.html); "catalog" (settings-step.html and
layout-step.html, where it is "Orca's catalog", see M9). A reader who arrives at
errors.html directly meets print card and last-print card with no explanation and no
link.

## Minor

**M1.** getting-started.html, "The panel's header": "From the Settings step on, three
lines under it, the summary, show what you are printing". "It" has no clear referent
(the header, or the step tabs of the bullet before).

**M2.** getting-started.html, "What PenguinSlicer does" and "Where it runs": "Each step
is one screen of the panel, PenguinSlicer's narrow window" is followed by "You can open
the panel in two places: In Onshape's right panel". Two panels in two sentences; the
glossary entry "panel" sorts it out, the text does not. signing-in.html shortens
"Onshape's right panel" to "Onshape's panel" in two headings.

**M3.** set-up-a-printer.html, "What you need": "The printer connector runs only while
that computer is on and awake and its window is open." The terminal window is first
described two sections later.

**M4.** set-up-a-printer.html, "Add the printer", last paragraph: "Nobody has yet added
a real printer the way this section describes" comes after the reader has done the
steps. It would have been wanted before step 1.

**M5.** print-parts.html, "Settings": "Nothing recorded says these profiles have been
test printed since they were chosen". The same wording is in settings-step.html and
built-in-profiles.html. "Nothing recorded says" made me re-read; it is not clear who
records what.

**M6.** print-parts.html, "Send": "PenguinSlicer chooses one already, a spool of the
right material when the printer reports one." send-step.html, "Print from": "When none
matches, Send waits for you to choose." The how-to reads as if a source is always
chosen.

**M7.** print-parts.html, "Preview": "Four colours tell walls, infill, top and bottom
surfaces, and supports and brim apart." The colours are named only in
preview-step.html.

**M8.** watch-a-print.html, "When a print ends": "On any other step, one line says it".
Which line is not said; send-step.html, "The last print", names it the last-print note.
The picture for this section (assets/last-ending-note.png) is captioned "The badge and
the last ending's lines" but shows the tick on the printer's row in the printer
details; no badge is visible on the icon itself, which is where the sentence above the
picture puts it.

**M9.** "Catalog" is PenguinSlicer's in the glossary and in filaments-section.html, and
Orca's in settings-step.html, "Filament" ("because Orca's catalog no longer has it")
and layout-step.html, "The figures line" ("as Orca's catalog gives them"). One name,
two owners.

**M10.** run-the-printer-connector.html, "Before you start": "You control it with three
commands", and the table under it has columns for two (Check, Start).

**M11.** run-the-printer-connector.html: that every start fetches the latest program is
told in "Before you start", "Restart it", "After the update" and "Bringing the printer
connector up to date". The last two sections overlap almost wholly.

**M12.** "Work is kept in the browser, dropped after 12 hours, cleared when another
person signs in" is told in full on how-to pages 1 ("Where it runs"), 3 ("If the tab
closes") and 7 ("Work kept across a reload").

**M13.** "Nobody has yet …" caveats: about fifteen across the how-to pages, several
repeating each other (watch-a-print.html has three; the stop-while-preparing caveat is
also in send-step.html and errors.html; the fails-by-itself caveat is in four pages).
They are honest and useful once each; the repeats weigh on the reading.

**M14.** send-step.html, "When a print ended, and how sure the time is" and
printer-status.html, "Times": the same three forms and the same closing paragraph,
nearly word for word.

**M15.** filaments-and-profiles.html, "Add a filament": "The section of the first new
filament then opens". That each filament is a section of the configuration area has
not been said in the how-to pages. In the same page, "A filament or a profile" uses
"the filament profiles Orca Slicer ships" in the bullet that precedes the definition of
PenguinSlicer's own profile.

**M16.** when-something-goes-wrong.html, "Notifications": "It tells you of something
that happened and has no row of its own". "Row" of what is not said.

**M17.** when-something-goes-wrong.html, heading "Troubleshooting the printer
connector": the eight checks are about reaching the printer (the printer's power,
network, access code and two modes as much as the printer connector). index.html
describes the same section as "a path to follow when the printer cannot be reached".

**M18.** errors.html, "Not connected": "its hover text says 'PenguinSlicer is not
connected to Shop H2S.'" printer-status.html, "With a screen reader": "The icon has no
tooltip. A screen reader hears one sentence".

**M19.** advanced-settings.html: the opening uses "the yellow changes box" as if known;
it is explained only in settings-step.html, "Advanced settings". The heading "A value
the printer cannot take" covers mostly values that do not fit the setting; the printer's
limits are its last paragraph. In the tables, Values such as "any number, or printer"
are not covered by the key above the tables (the menu that leaves a value to the printer
is described earlier, under "The two tabs").

**M20.** layout-step.html: "every sentence on it is PenguinSlicer's own" (opening) is
unclear without knowing that other steps pass on Orca Slicer's sentences. "Only those
four keys work." ("The view and its controls") has no four keys near it to point at.
The last two paragraphs under "Print the rest later" are about a layout the Preview
step sends back, not about printing the rest later.

**M21.** printer-connector.html: heading "Its settings file" is about a folder; under
"The connection check", "After the access code is typed, press **Save**" follows a
sentence about another row of the table. printer-status.html, "Every state": "A printer
whose nozzle is not known reads Nozzle not known, grey" does not say where it reads so.

**M22.** configuration-area.html, "Saving": "the line under the step tabs says 'The
server could not be reached.'" The configuration area covers the panel and its pictures
show no step tabs. The top bar of the area is "its top line" (set-up-a-printer.html),
"the bar at the top" and "the band" (configuration-area.html). The second header line
is "the second line" (getting-started.html) and "the Config line" (glossary,
configuration-area.html).

**M23.** Four things are called details: **Details** on a message, the printer details,
the change details (settings-step.html) and Troubleshooting details
(printer-status.html). Each is clear where it stands; together they blur. Likewise
"model" and "printer type": the field that picks a printer type is labelled **Model**
(set-up-a-printer.html, last bullet), and the glossary keeps the two apart only by its
two entries. READING-ORDER.txt calls the steps "The wizard's steps"; no page uses
"wizard" (index.html has "The five steps").

**M24.** Help texts, smaller points. step-settings: "On the H2S's 0.8 mm nozzle, every
profile PenguinSlicer ships fails at the Preview step." states the failure with no
remedy. step-layout: "Every instance of that part turns with it", where "turn" is the
word the same text uses for the round handle, and the action here is laying on a face.
config-profile-advanced: "the printer and nozzle chosen" does not say chosen where
(the Settings step). config-printer: "its connection values" is a new name for the
serial number, IP address and access code.

## Term table

"Explained before use" is yes when the sentence explains the term or a link leads to a
glossary entry that makes sense alone. Every glossary entry followed was understandable
by itself; none depended on another page.

| Term | First met | Explained before use |
|---|---|---|
| step, step tabs | getting-started, "What PenguinSlicer does" | yes |
| profile | getting-started, step 2 of the list | yes |
| panel | getting-started, "What PenguinSlicer does" | yes (see M2) |
| Onshape's right panel | getting-started, "Where it runs" | yes |
| Onshape group | getting-started, "Signing in and your Onshape group" | yes |
| configuration | same section | yes |
| printer-status icon | getting-started, "The panel's header" | yes |
| printer details | same | yes |
| configuration area, the gear | same | yes |
| line under the step tabs | same | yes, by the glossary entry |
| summary | same | yes (see M1) |
| help icon, view tips | getting-started, "Getting help" | yes |
| printer connector | set-up-a-printer, opening | yes |
| "its window" (the terminal window) | set-up-a-printer, "What you need" | no (M3) |
| serial number, access code | set-up-a-printer, "What you need" | yes |
| LAN Only Mode, Developer Mode | set-up-a-printer, "Get the printer ready" | yes |
| printer's touchscreen / printer's screen in the configuration area | set-up-a-printer, "Get the printer ready" and "Add the printer" | yes |
| pairing code | set-up-a-printer, "Run the printer connector the first time" | yes |
| High Flow, flow | set-up-a-printer, "Add the printer" | yes |
| built-in profile | set-up-a-printer, "The nozzles" | yes |
| printer type, For download | set-up-a-printer, "When the setup is done" | yes |
| model (beside printer type) | set-up-a-printer, same bullet | partly (M23) |
| notification | print-parts, "Parts" | yes |
| instance | print-parts, "Parts" | yes |
| quick changes, "+2 changes" | print-parts, "Settings" | yes |
| advanced settings | print-parts, "Settings" | yes |
| status line (Layout) | print-parts, "Layout" | yes |
| Arrange, Auto-orient | print-parts, "Layout" | yes |
| slicing card | print-parts, "Preview" | named without being introduced, clear from the sentence |
| plate (meaning your parts) | print-parts, "Preview" | yes |
| layer preview | print-parts, "Preview" | yes |
| sliced file | print-parts, "Preview" | yes |
| filament source, Print from, AMS | print-parts, "Send" | yes |
| print card | print-parts, "Send" | yes |
| track, card's head | watch-a-print, "The print card" | not explained, clear from the picture |
| the word Printing for the state Starting | watch-a-print, icon list | no (S5) |
| Stop print, Cancel sending | watch-a-print | yes |
| last-print card | watch-a-print, "Stop a print" | yes |
| badge | watch-a-print, "When a print ends" | yes |
| last-print note ("one line says it") | watch-a-print, "When a print ends" | no (M8) |
| gone quiet, Stop following | watch-a-print, "Stop following" | yes |
| Not connected | watch-a-print, "Stop following" | yes |
| status, run, pair | run-the-printer-connector, "Before you start" | yes |
| connection check | run-the-printer-connector, "Check that it is running" | yes |
| catalog | filaments-and-profiles, "A filament or a profile" | yes (see M9) |
| Layers | same | yes |
| built-in default | same | yes |
| a filament's section | filaments-and-profiles, "Add a filament" | no (M15) |
| nozzle flow | filaments-and-profiles, "Advanced settings in a profile" | yes |
| History, Put back | filaments-and-profiles, "Put back an earlier save" | yes |
| message colours, Details | when-something-goes-wrong | yes |
| icon reading ? and … | when-something-goes-wrong, troubleshooting step 1 | yes |
| changes box ("yellow changes box") | advanced-settings, opening | no when arriving there directly (M19) |
| change details, pill | settings-step, "The summary" | yes |
| pointer line, selection line, figures line | layout-step | yes |
| waits beside the plate | layout-step, "Selection" | yes |
| plate-clear line | send-step, opening list | yes, in its own section |
| printer notice | printer-status, "The printer notice" | yes |
| an ending that is "news" | printer-status, "The badge" | yes |
| the band, Config line | configuration-area | yes (see M22) |
| stock print settings, flow limit | built-in-profiles | yes |
| Set per flow, Follows the nozzle | advanced-settings, "Every setting you can change" | yes |
| error code | watch-a-print, "The print card" | ordinary sense, glossary entry exists |
| printer connector's screen (meaning its window) | printer-connector, "Its screen"; errors, heading | no: one name for two things (S13) |
| wizard | READING-ORDER.txt | no (M23) |

Used across pages with no glossary entry, each explained in place: quick change,
status line, last-print note, printer notice, plate-clear line, gone quiet, changes
box, the band, stock print settings.

## The story read in order

**1. Getting started.** Says what the product does, where it opens, how sign-in works
and how to read the header, and nothing in it needs a printer. It ends by telling the
reader whether to go to page 2 or skip to page 3, which is exactly the question a new
member of an existing Onshape group has. The only gap is how the icon gets into
Onshape (S1).

**2. Set up a printer.** Opens with why a setup exists at all, which makes the printer
connector make sense before any command appears. The order (printer, program, pairing,
printer, nozzles) is the order of doing, and each section ends with what the reader
should now see. It depends on nothing later; its forward pointers (page 5 for keeping
the program running) are only pointers. The Windows download step is the weak one (S2).

**3. Print parts from Onshape.** Follows directly: the printer from page 2 is the one
Sam prints on, with the same names. Each step gets a short section and a link to its
reference page, and the reader knows at each step what is being decided. Terms arrive
as needed (instance, notification, sliced file, print card). It hands over to page 4 at
the moment Send is pressed.

**4. Watch a print and stop it.** Picks up at that moment and stays with the same
print. Following, stopping, the ending, coming back and stop following are in the order
they would happen. It ends on the thought that everything depends on the printer
connector, which leads to page 5. The icon list is the one confusing place (S5).

**5. Keep the printer connector running.** Follows from page 4's ending, and each
section is one task, as the opening says. It is the longest how-to page and reads more
like a task reference than a chapter; a reader going straight through meets detailed
failure handling before page 7 has explained how problems are reported (S19). The
pair-again bullets are the place where I could not be sure what to do (S6).

**6. Add a filament and make your own profile.** A change of subject, announced by the
last section of page 5. Within itself it is well ordered: what a filament and a profile
are, then add, make, edit, save as, what others see, undo. The example is the weak
point (S7). It leads to page 7 through "a change that went wrong".

**7. When something goes wrong.** Draws the earlier pages together: the message
colours, notifications and the line under the step tabs that the reader has been
seeing since page 1 get their rules here, then one ordered path for a printer that
cannot be reached, which leans on page 5 as it says. It closes the story where the
index promised, with recovery, and points to the two lookup pages. Nothing in pages 1
to 6 could not be understood without it.

Taken together the seven pages are one story with one cast (Sam Rivera, Quillmont
Makers, Shop, Shop H2S), and no page needs a later one to be understood.

## Reference pages read directly

Every reference page opens by saying what the thing is and links its product terms to
the glossary, so a reader arriving directly can start. Exceptions: errors.html (S20,
print card and last-print card unlinked), advanced-settings.html (M19), and the
printer connector's "screen" (S13).

Finding a given message on errors.html works well when the reader knows where the
message showed: the contents list is by place, each row starts with the words on
screen, and the opening explains that names in messages are examples. It does not work
for an amber message looked up under "Warnings in amber" (S11), for the messages of the
line under the step tabs (S12), and for "Fix the error showing on the printer's screen,
then resume the print from the printer's screen.", which shows while a print waits but
is filed under "How a print ended". Where the errors page and a step page disagree
(B1, S9, S10, S14, S16, M18) the reader cannot tell which to trust.

## Help texts

Each of the sixteen makes sense to someone looking at that one screen: each says what
the screen is for, gives the actions in order, and names what most often goes wrong.
Terms a newcomer would not know are explained inside the text (printer connector,
printer type, instance, profile). The exceptions are S18 (Send step during a print)
and the four small points in M24.

## What works

- Terms are introduced where they are needed, in the same sentence, and the glossary
  entries each stand alone and say where the thing is met.
- The two easily confused pairs are handled deliberately and consistently: the
  printer's touchscreen against the printer's screen in the configuration area, and
  "plate" as build plate against "plate" as your parts in messages.
- One running example with fixed names across every page, including the pictures.
- Every how-to page opens with what it covers and what is needed, and ends with what
  comes next.
- Reasons are given with the rules: why there is a printer connector, why nothing
  queues, why Free is shown after a failed print, why the first 20 seconds are quiet,
  why the access code stays off the server.
- Steps end with what the reader should then see, quoted exactly.
- The documentation says plainly what has not been tried on a real printer, at the
  place where it matters.
- Figures agree across pages wherever I compared them (2 minutes, 40 seconds, 12
  hours, two hours, 15 minutes, 10 printers, 20 printer connectors, 8 nozzles, 150
  instances, 25 parts, 7.5 MB, 12 mm and 5 mm).
- built-in-profiles.html separates what is measured, what is sourced and what is
  reasoning, setting by setting.

## Pages not read to the end

All pages were read from top to bottom except the generated tables of
advanced-settings.html: its prose was read in full, the first three tables in full,
and rows sampled from nine further tables (Strength: Infill, Speed: Acceleration,
Support: Support, Multimaterial: Prime tower, Filament: Basic information, Filament:
Print temperature, Filament: Bed temperature, Setting Overrides: Retraction, and the
last table). errors.html was read in full. Of the 41 pictures, five were opened
(header, printer-not-connected, print-card-printing, last-ending-note,
printers-rows); the rest were judged by their captions only.
