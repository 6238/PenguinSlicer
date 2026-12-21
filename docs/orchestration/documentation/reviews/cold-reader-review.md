# Cold-reader review of the PenguinSlicer documentation export

Read in the stated order: READING-ORDER.txt, index.html, the seven how-to pages, the reference
pages, help-texts.txt. Two reference pages were not read to the end: advanced-settings.html (read
to the start of the generated tables, then headings only) and built-in-profiles.html (read to the
end of the table under "The settings, profile by profile", then headings only). Pictures looked
at: header.png, printers-rows.png, send-printer-choice.png. Nothing outside the export folder was
read.

Severity: **blocking** = a reader gets stuck or is misled; **should-fix** = a reader stumbles;
**minor**.

## Verdict

The seven how-to pages do tell one story in a sensible order, each page says at its top what it
is for and at its foot what comes next, and most product terms are explained in the sentence
that first uses them. A reader is nevertheless misled or stuck at five places: an instruction
with no way to carry it out ("Tell PenguinSlicer developers"), an unconditional promise that
stored work is never lost against a 12-hour rule stated elsewhere, "the printer's screen" meaning
two different things, "printer type" defined two ways with no how-to route for adding one, and a
connection-check message that contradicts the pages around it. Beyond those, the stumbles are
mostly of one kind: one word for two things (screen, plate, panel, card, code, instance, line
under the tabs), and a claim of completeness (glossary "every other term", errors "every
message", "exact sentences") that the page does not meet.

## Blocking findings

**B1. "Tell PenguinSlicer developers" gives no way to do it.**
- when-something-goes-wrong.html, "Two kinds of failure": "For the second kind, tell
  PenguinSlicer developers what you were doing and roughly when."
- errors.html, "Something went wrong inside PenguinSlicer": "so tell PenguinSlicer developers
  what you were doing and roughly when."
- Also preview-step.html "Slice failures", signing-in.html "When the trip fails".
- No page says who they are or how to reach them (an address, a form, a person). The reader
  cannot carry the step out. Related, same gap: run-the-printer-connector.html "Where its log
  is" and printer-connector.html "Its log" say "whoever looks after PenguinSlicer", an actor
  never identified.

**B2. "Loses nothing" is promised without its condition; stored work is dropped after 12 hours.**
- getting-started.html, "Where it runs": "closing the tab or reloading the page loses nothing."
- when-something-goes-wrong.html, "Work kept across a reload": "a reload, a closed tab or a
  laptop opened after lunch loses nothing."
- limits.html, "Work kept in the browser": "so a refresh or a closed tab loses nothing."
- Against: signing-in.html, "What the browser keeps": "Work unused for 12 hours is dropped,
  unless an open tab is showing it." and "A different person signing in clears everything stored
  in that browser."; print-parts.html "If the tab closes" hints at it ("if you used it in the
  last 12 hours ... otherwise it starts empty") only after repeating "loses nothing".
- A reader of page 1 closes the tab on one day and expects the parts the next day. The reader
  needed the 12-hour rule, and the different-person rule, wherever the promise is made. In the
  page-3 sentence "if you used it in the last 12 hours", "it" can be the tab or the work.

**B3. "The printer's screen" means two things, sometimes in one sentence.**
- Sense 1, the touchscreen on the printer: set-up-a-printer.html "Get the printer ready" ("On
  the printer's screen, open Settings").
- Sense 2, the screen for that printer inside PenguinSlicer: set-up-a-printer.html "The
  nozzles" ("choose Shop H2S. Its screen opens"), picture caption "The printer's screen with its
  values and its nozzles"; printers-section.html heading "A printer's screen".
- Collisions: set-up-a-printer.html "Add the printer", quoted message: "It reports a 0.6 mm High
  Flow nozzle, now in its list of nozzles. Add its other nozzles on its screen." A reader who
  has just spent a section at the touchscreen goes back to the printer. errors.html "Not
  connected", row "The printer rejected the access code.": "Read it on the printer's screen
  (Settings, then LAN Only) and enter it on the printer's screen in the Printers section with
  Change." printer-status.html "Not connected": "send you to the printer's screen in the
  Printers section". help-texts.txt config-add-printer ("On the printer's screen, turn on LAN
  Only Mode") beside config-printer ("A printer's screen holds the printer's name").
- The reader needed two different names, and the quoted product message explained where it is
  quoted.

**B4. "Printer type" is defined two ways, and the how-to pages never show how to add one.**
- set-up-a-printer.html, "What you need": "The P2S is sliced for but not sent to yet: you can
  add it as a printer type for download and print the file another way." The term is used here
  first, unexplained; its link goes to glossary.html#printer-type, which says "A printer type is
  a model together with a nozzle size and flow ... PenguinSlicer slices for one printer type at
  a time" and links on to The Settings step. Neither says where or how to add one. The steps
  exist only in printers-section.html "For download". A P2S owner following the how-to pages
  cannot do what page 2 tells them.
- print-parts.html, "Settings": "a printer type is a model and a nozzle, sliced for but not sent
  to, for a printer PenguinSlicer does not send to." That makes a printer type a download-only
  thing. The glossary, settings-step.html, send-step.html ("The parts were sliced for one
  printer type") and printer-models.html use it for any model-and-nozzle pair, including
  printers that are sent to.
- print-parts.html, "Send": "Choosing a printer of another type slices the parts again for it."
  After the page's own definition a reader cannot tell what "another type" is here.

**B5. The connection check's "the login" message contradicts the rest of the documentation.**
- printer-connector.html, "The connection check", row "the login": "The printer refused the
  access code. Check it against the one on the printer's screen, and type it again when you run
  uv run connector.py pair."
- run-the-printer-connector.html, "Moving the printer connector to another computer", step 6,
  says of `pair`: "It asks nothing." Every other page says a changed access code is entered in
  PenguinSlicer (when-something-goes-wrong.html step 5: "press Change beside the access code").
- errors.html, "The printer connector's screen", row "the login": "check it against the
  printer's screen and type it again" without saying where.
- A reader with that line in the terminal runs `pair`, is asked nothing, and is stuck. The
  reader needed to be told where the access code is actually typed.

## Should-fix findings

**S1. The example's names and pictures work against the story.** The printer connector is
"Shop" and the printer "Shop H2S", so set-up-a-printer.html has sentences such as "Shop is
connecting to the printer." and "Its screen opens and asks Shop for the printer's serial
number", where a reader takes Shop for the printer. The story sets up one printer, but
header.png on page 1 shows "2 of 2 free" beside text about a single word ("With no printer set
up yet it reads No printer"), and printers-rows.png on page 2 ("The first send") shows a second
printer, Lab P1S, under the caption "Shop and its two printers" while the text says "Shop is
listed as Online with Shop H2S under it" and the icon "shows Free". "2 of 2 free" is explained
only on page 4.

**S2. "Panel" is two things.** getting-started.html "Where it runs": "PenguinSlicer runs in two
places, and both show the same panel" (the interface), then in the next paragraph "it does
everything the panel does except take clicks from Onshape" (Onshape's right panel, as opposed
to the Chrome tab). Later pages say "the panel" for both.

**S3. "Wizard" is used but never introduced in the how-to pages.** index.html heading "The
wizard's steps"; glossary.html "step": "one of the five stages of the wizard ... See Getting
started", but getting-started.html never uses the word. It is defined in signing-in.html and
parts-step.html only. limits.html uses it undefined ("the wizard retries by itself").

**S4. "Plate" is the printer's build plate and also the job.** print-parts.html "Preview": "This
plate's slice has expired."; "If the tab closes": "Your plate was sliced and ready to send when
you left."; preview-step.html: "The slicer is busy with other plates.", "Your plate is
unchanged."; send-step.html: "Your sliced plate is kept until 4:15 pm." Beside that the same
thing is called "your work", "a new set of parts", "the parts", "a print". The second sense of
plate is never stated, and it sits next to "check that the printer's plate is clear".

**S5. "Instance" is used in Onshape's sense two sentences before it is defined in
PenguinSlicer's.** print-parts.html "Parts": "In an Assembly, a click on an instance of a part
adds that part." then "Each copy of a part is called an instance". An Onshape user reads the
first as an assembly instance; the product's term means a copy to print. (parts-step.html
avoids this with "any placed copy of a part".)

**S6. "The card" on page 3 is several cards, none named.** print-parts.html "Preview": "a card
shows the progress"; "Send": "From the top, the card on the step shows", then "a card appears
at the top of the step that follows the print" (which also parses as "the step that follows the
print"). The reference names them (slicing card, card of what will be printed, print card, card
of the last print); the how-to reader needed at least the first two told apart.

**S7. Page 4 contradicts itself on who sees the print card.** watch-a-print.html "The
printer-status icon and the printer details": "The card is on your Send step only. Everyone
else in your Onshape group follows the print through the printer-status icon" and, three
paragraphs on, "their Send step shows your print's card with your name".

**S8. "Named after the stage."** watch-a-print.html "The print card": "The printer's own step is
named after the stage." Read as "called after", it means nothing; send-step.html shows it means
the printer's step is shown following the stage word.

**S9. The badge's lifetime needs re-reading.** watch-a-print.html "When a print ends": "The
badge stays while the ending is news to you: for 12 hours after the print ended, until you have
seen it. You have seen it once its sentence is on your screen". Two limits joined by a comma
(the earlier of the two is meant), and "its sentence" has not been introduced. Then "The badge
appears only for an exact time. An ending with a span or a bound" uses two new words for the
"between two times" and "before a time" forms just described.

**S10. Who may Stop following.** send-step.html "Stop following": "every user of the Onshape
group gets a Stop following link, on the print card and in the printer details."
printer-status.html "The printer details", row "A print gone quiet": "With Stop following for
the print's sender".

**S11. History the reader was not there for.** run-the-printer-connector.html "After the
update: getting your printer back": "PenguinSlicer's update for several printers changed how
the printer connector and PenguinSlicer talk to each other." A new reader does not know which
update, whether it is past, or whether it concerns them; the next section, "Bringing the
printer connector up to date", is about a different "update". errors.html "Send refused at
once": "The page is from before several printers. Reload it."

**S12. "Code" has four senses on page 5.** Pairing code, access code, "fetches the printer
connector's latest code" (program code), and in the sample start line "The printer connector
(code 3f9a1c27b0d4) is running", which is not explained there (printer-connector.html "No
version number" calls it a code id). The sample line also differs from the reference's form,
which has "(code …, built …)".

**S13. "The printer connector's screen" is two things.** printers-section.html "A printer
connector's screen" is a screen in PenguinSlicer. printer-connector.html "Its screen" and
errors.html "The printer connector's screen" are the terminal window, which the how-to pages
call "its window". index.html says of The printer connector: "its screen and its connection
check".

**S14. "The line under the step tabs" is three things.** getting-started.html "The panel's
header": "a line under the tabs says which step holds you and why", and "three lines under the
tabs sum up what you are printing". when-something-goes-wrong.html "The line under the step
tabs" is the retry line. The summary is "under the tabs" on page 1 and "under the header" in
settings-step.html.

**S15. macOS's Local Network permission is absent from the setup page.**
set-up-a-printer.html never mentions it; a Mac user would meet "Nothing answered at that IP
address within 15 seconds." and the page's advice (check the address, the printer is on) does
not cover it. It first appears, as if known, in run-the-printer-connector.html "Restart it"
("such as macOS's Local Network permission") and is explained only in
when-something-goes-wrong.html step 8.

**S16. "Printed on" against "tried only against a simulated printer".**
set-up-a-printer.html "What you need": "The H2S is the model PenguinSlicer has printed on."
Then "Add the printer": "Adding a printer this way has so far been tried only against a
simulated printer, not a real one". The reader cannot tell how a model was printed on without a
printer having been added, and so how far to trust the page.

**S17. Layers on page 6.** filaments-and-profiles.html "Add a filament": "with Medium layers"
comes before Layers is explained in "Make a profile". There: "On the H2S this follows Orca
Slicer's own sets of settings. On other printers, which set each Layers takes was worked out by
rule rather than tried." The second sentence needed re-reading and still does not say what the
reader should do about it.

**S18. The example profile "Strong" is made twice.** filaments-and-profiles.html "Make a
profile": "Sam types Strong", with walls 6 and infill 40% set in "Advanced settings in a
profile". Then "Save as profile" ends "Saved Strong for PETG." The page does not say these are
two ways to the same result, and a second profile named Strong would be refused.

**S19. Repetition at length.** filaments-and-profiles.html "What other users see" and
when-something-goes-wrong.html "Another user changed the configuration" give the same three
cases in nearly the same words. "Your work is kept in the browser" is told in
getting-started.html "Where it runs", print-parts.html "If the tab closes" and
when-something-goes-wrong.html "Work kept across a reload", each with different detail (see
B2). The H2S 0.8 mm nozzle limit is told in set-up-a-printer.html, print-parts.html,
settings-step.html, preview-step.html, printers-section.html, printer-models.html, errors.html
and the step-settings help text.

**S20. "A gap that has nothing under it."** when-something-goes-wrong.html "Slice failures":
"A part with a gap that has nothing under it, with supports off". The reader could not picture
it. errors.html "The part" says it clearly: "Part of the model hangs in the air with nothing
under it at some height."

**S21. How long a sliced file is kept.** print-parts.html "Preview": "for two hours after
slicing, or after the last print of it ends"; the same form in glossary.html "sliced file",
limits.html and the step-preview help text. Only preview-step.html "Two hours, then expired"
says "whichever is later".

**S22. The glossary does not hold what index.html says it holds.** index.html: "The last page
below, Words PenguinSlicer uses, explains every other term." Not in the glossary: wizard,
panel, print card, card of the last print, slicing card, notification, quick changes, pairing
code, gone quiet, Stop following, Not connected, badge, plate (second sense), For download,
Put back, band, connection check, status line, built-in profile, the slicer, Online and
Offline.

**S23. The glossary's printer-status icon is not the one the pages describe.** glossary.html:
"the word at the right end of the PenguinSlicer line ... It shows the state of the printer the
parts are for". getting-started.html: "The pill with a printer, a coloured dot and a word".
printer-status.html: "whether your Onshape group's printers are free", and under "Several
printers" it sums all of them up.

**S24. A person in no Onshape company or classroom.** getting-started.html "Signing in and
your Onshape group": "PenguinSlicer puts you in your Onshape group: the Onshape company or
classroom you belong to." Only signing-in.html "Several Onshape groups" says the configuration
is named "by your own name if you belong to none". A reader with a personal Onshape account
does not know from the how-to pages whether they can use the product. Page 1 also says the
header "names the configuration in use" without saying that the name is the Onshape group's.

**S25. Someone with a message on screen cannot always find it in errors.html.** Under "A slice
that fails" and the second table of "A file you chose or dropped", the tables are keyed by
"The remedy you see", the second sentence; the first sentence, which a reader searches for, is
not given ("The first part of each message is Orca Slicer's verdict in PenguinSlicer's words").
preview-step.html says errors.html "gives every slice failure with its exact sentences" and
parts-step.html "Every refusal and its exact sentences". Elsewhere many rows paraphrase without
quotation marks, so a search of the page fails: "The printer is busy printing another file,
with ...", "The printer has a paused print waiting for someone", "A user removed the printer",
"PenguinSlicer could not read the part's shape and did not add it", "This browser cannot draw
the layer preview".

**S26. "Every message" is not every message.** errors.html opens "This page lists every
message PenguinSlicer can show you about a problem". Messages quoted on other pages and not
found there: "This part could not be saved in this browser, so a refresh will lose it.";
"PenguinSlicer stopped something that was repeating."; "Your browser blocked the sign-in
window."; "PenguinSlicer did not answer." (Connect); "PenguinSlicer was opened without a
document."; the three nozzle lines of send-step.html "The nozzle"; "Sliced file cannot be sent
directly to printer."; "Waiting to hear from Shop H2S."; "Onshape did not answer about the part
you clicked, so it was not added."; the Add a printer results (errors.html sends the reader on
to printers-section.html for those).

**S27. "Send a new slice" on the Parts step.** parts-step.html "Refusals and notifications" and
errors.html "A file you chose or dropped": "Export the part again and send a new slice.",
"...and slice again." The reader is adding a part and has sliced nothing. The pages quote these
without a word on why a part refusal speaks of slicing.

**S28. Slices per user.** preview-step.html "Waiting for the slicer": "There is no limit per
user: each of your tabs can have its own slice running or waiting." limits.html "Other figures
you may meet": "You can follow at most four slices and prints at once across your browser's
tabs."

**S29. Not connected: counts and times.** when-something-goes-wrong.html: "Not connected has
nine cases in all"; the table in errors.html "Not connected" has ten rows.
when-something-goes-wrong.html step 2 quotes "within 1 minute"; errors.html quotes "within 2
minutes".

**S30. Message colours.** when-something-goes-wrong.html "Message colours" and errors.html:
red, amber, grey ("Grey informs"), green. send-step.html: "amber for a caution, red for a
failure, blue for a fact."

**S31. "The first send" contains no send.** set-up-a-printer.html, heading "The first send":
the section says the setup is done and what to remember. A reader looks for a step to do.

**S32. What the Download menu entry does.** print-parts.html "Send": "a menu with Download the
sliced file, which saves the file to your computer instead". send-step.html "Send and
Download": "Choosing from the menu changes what the button does; it does not act."

**S33. Where the view tips are.** getting-started.html and glossary.html: "inside the 3D
views". layout-step.html "View tips": "The ? button at the right of the toolbar". Help text
step-preview: "behind the question-mark button under the view".

**S34. Help texts: link labels read as broken sentences.** config-add-printer: "Where to find
these on the printer's screen says where." config-pair: "How to run it says how." Without the
link's styling these do not parse.

**S35. "Built-in profile" before its explanation, and a second name.**
set-up-a-printer.html "The nozzles": "every built-in profile fails at the Preview step", three
pages before filaments-and-profiles.html explains the built-in default. filaments-section.html
says "built-in default profile" for the same thing.

## Minor

- set-up-a-printer.html "What you need": "About a quarter of an hour. ... the code is good for
  15 minutes" runs the length of the setup and the life of the code together.
- set-up-a-printer.html "Run the printer connector the first time", step 1 names a terminal for
  Windows and macOS, not Linux, though Linux commands follow.
- set-up-a-printer.html "Add the printer connector": "the band at the top" before the band is
  described (configuration-area.html).
- print-parts.html: "a notification" is used on page 3 and defined on page 7.
- print-parts.html "Settings": "on the printer you last sent to" does not say what a first-time
  user gets. "the summary at the top" relies on one sentence of page 1.
- print-parts.html "Send": the nozzle check before a send is told after the Download paragraph,
  out of the order things happen.
- send-printer-choice.png shows no Print from row, though page 3 lists it as part of the card
  and the reference caption names it.
- watch-a-print.html: the card has a Starting stage; the icon list omits it
  (printer-status.html shows the icon reads Printing then).
- run-the-printer-connector.html: "shows the printer as online" (the status line) beside
  Online and Offline for the printer connector.
- run-the-printer-connector.html says `pair` "gives it a new pairing code";
  printer-connector.html says `pair` also runs the connection check.
- when-something-goes-wrong.html: heading "Troubleshooting the printer connector" covers the
  printer, its network and its modes; index.html calls it "when the printer cannot be reached".
  Step 4 gives the H2S's menu path (Settings, then WLAN) without saying it is the H2S's.
- when-something-goes-wrong.html "A print that fails at the printer": "under **Send**" does not
  say button or step.
- signing-in.html: "the server's sentence"; "a yearly allowance" (unexplained); "When the
  configuration changes" sits under "Several Onshape groups".
- layout-step.html "Selection": "how many wait beside it" before waiting beside the plate is
  explained; the Send step's button is "a button to lay out for that printer" in send-step.html
  and "Lay out for" in layout-step.html.
- configuration-area.html "Moving between screens": "item", "task" and "foot" are used in the
  rules before they are said.
- printers-section.html opens "lists every printer your Onshape group can send to" and then
  describes rows for printers it cannot send to.
- printer-connector.html: heading "Its settings file" describes a folder.
- limits.html: "a mark" for the badge.
- errors.html: no list of its sections at the top of a long page; "Warnings in amber" is
  grouped by colour on a page "grouped by where you see it"; it lists "No longer offered. It
  still slices." as amber where filaments-section.html marks only the other line amber.
- built-in-profiles.html: "an elevator block" is an unexplained example part.
- help-texts.txt config-connector: "restart it there" where page 5 says to check first and
  start only if it is not running.

## The term table

"Explained before use" means on that page before the first use, or by a link whose target made
sense alone.

| Term | First met | Explained before use |
|---|---|---|
| Onshape group | index.html, intro | yes |
| printer connector | index.html, intro | yes |
| configuration area | index.html, intro | yes |
| advanced settings | index.html, intro | yes |
| printer-status icon | index.html, intro | yes (glossary entry differs, S23) |
| printer details | index.html, intro | yes |
| panel | index.html, intro ("at the top of the panel") | no; two senses (S2) |
| wizard | index.html, heading "The wizard's steps" | no (S3) |
| History | index.html, reference list | no there; yes on page 6 |
| step, step tabs | getting-started.html, "What PenguinSlicer does" | yes |
| profile | getting-started.html, step 2 | yes |
| plate (build plate) | getting-started.html, step 3 | ordinary word |
| configuration | getting-started.html, "Signing in" | yes |
| help icon | getting-started.html, "The panel's header" | yes |
| No printer, Free | getting-started.html, "The panel's header" | yes |
| view tips | getting-started.html, "Getting help" | yes (location varies, S33) |
| printer type | set-up-a-printer.html, "What you need" | no (B4) |
| serial number, access code | set-up-a-printer.html, "What you need" | yes |
| pairing code | set-up-a-printer.html, "What you need" | yes |
| LAN Only Mode, Developer Mode | set-up-a-printer.html, "Get the printer ready" | yes |
| band | set-up-a-printer.html, "Add the printer connector" | no (minor) |
| Printers section | set-up-a-printer.html, "Add the printer connector" | yes |
| High Flow, flow | set-up-a-printer.html, "Add the printer" | yes |
| the printer's screen (PenguinSlicer's) | set-up-a-printer.html, "Add the printer" (quoted message) | no; two senses (B3) |
| built-in profile | set-up-a-printer.html, "The nozzles" | no (S35) |
| Online (printer connector) | set-up-a-printer.html, "The first send" | by context |
| instance | print-parts.html, "Parts" | no; used in Onshape's sense first (S5) |
| notification | print-parts.html, "Parts" | no; defined on page 7 |
| For download | print-parts.html, "Settings" | yes |
| quick changes | print-parts.html, "Settings" | yes |
| status line | print-parts.html, "Layout" | yes |
| Arrange, Auto-orient | print-parts.html, "Layout" | yes |
| card (slicing, on the Send step) | print-parts.html, "Preview" and "Send" | no (S6) |
| sliced file | print-parts.html, "Preview" | yes |
| plate (the job) | print-parts.html, "Preview" (quoted message) | no (S4) |
| filament source, AMS | print-parts.html, "Send" | yes |
| print card, track | watch-a-print.html, "The print card" | yes |
| Waiting for a person | watch-a-print.html, "The print card" | yes |
| Cancel sending, Stop print | watch-a-print.html | yes |
| card of the last print | watch-a-print.html, "Stop a print" | by context only |
| badge | watch-a-print.html, "When a print ends" | yes |
| span, bound | watch-a-print.html, "When a print ends" | no (S9) |
| gone quiet, Stop following | watch-a-print.html, "Stop following" | yes |
| Not connected | watch-a-print.html, "Stop following" | by context; fully on page 7 |
| offline (printer connector) | run-the-printer-connector.html, intro | yes |
| connection check, six steps | run-the-printer-connector.html, "Check that it is running" | yes |
| code (code id) | run-the-printer-connector.html, "Start it" | no (S12) |
| the update | run-the-printer-connector.html, "After the update" | no (S11) |
| Local Network permission | run-the-printer-connector.html, "Restart it" | no (S15) |
| filament (an entry), catalog | filaments-and-profiles.html, "A filament or a profile" | yes |
| built-in default | filaments-and-profiles.html, "A filament or a profile" | yes |
| Layers | filaments-and-profiles.html, "Add a filament" ("Medium layers") | no; one section later (S17) |
| nozzle flow | filaments-and-profiles.html, "Advanced settings in a profile" | yes |
| Put back | filaments-and-profiles.html, "Put back an earlier save" | yes |
| line under the step tabs | when-something-goes-wrong.html | yes there; three uses (S14) |
| Details | when-something-goes-wrong.html, "Message colours" | yes |
| the slicer (the server) | parts-step.html, intro | yes, on each reference page |
| changes box, change details, pill | settings-step.html | yes |
| waiting beside the plate | layout-step.html, "Selection" | no; later on the page |
| slicing card | preview-step.html | yes |
| plate-clear line, last-print note | send-step.html | yes |
| printer notice | printer-status.html | yes |
| item, task, foot | configuration-area.html, "Moving between screens" | no (minor) |
| standing (of a model) | set-up-a-printer.html ("each model's standing") | by context; errors.html defines it |
| stock print settings | built-in-profiles.html, "What Layers means" | yes |

## The story, read in order

**1. Getting started.** Follows from the contents page and keeps its promise: what the product
does, where it opens, signing in, the header, help, and a fork at the end (skip to page 3 if
the icon already says Free). I knew why each section was there. Stumbles: "panel" in two senses
(S2), a header picture showing "2 of 2 free" beside text about one word (S1), and "loses
nothing" (B2).

**2. Set up a printer.** Follows directly: page 1 ended on "No printer". The paragraph "Why
there is a setup at all" is what makes the rest make sense, and each part ends with what
success looks like and the likeliest failures. Confusion came from the names Shop and Shop
H2S, "its screen" (B3), the P2S left with an instruction it cannot follow (B4), "printed on"
against "simulated printer" (S16), and a last section called "The first send" with no send
(S31). The page points forward to page 5 for a restart, which is fair, but depends on pages 5
and 7 for the Mac permission (S15).

**3. Print parts from Onshape.** Follows well: same person, same printer, five headings for
five steps, each ending "Sam presses Next". This is where the vocabulary starts to slip:
instance (S5), printer type (B4), plate (S4), card (S6). "If the tab closes" repeats page 1
with a condition page 1 left out.

**4. Watch a print and stop it.** Picks up at the press of Send and goes in the order things
happen: the card, the icon for everyone else, stopping, ending, coming back, going quiet. The
end leads naturally to page 5 ("Every print depends on the printer connector staying up").
Re-read points: who sees the card (S7), "named after the stage" (S8), the badge's lifetime
(S9).

**5. Keep the printer connector running.** The link from page 4 is good, and "check first,
then start" is clear and well argued. The page is the longest and the least like a story: it
is a set of tasks reached from messages, which it says. "After the update: getting your printer
back" breaks the flow for a new reader (S11); "code" does too much work (S12). Nothing here
depends on a later page except the Mac permission's explanation (page 7).

**6. Add a filament and make your own profile.** The join from page 5 is the weakest of the
seven ("With the printer connector running, printing is mostly a matter of choosing the right
filament and profile"), but the page stands: filament against profile first, then four tasks,
then what others see, then undo. Sam returns, which helps. Stumbles: Layers (S17), Strong made
twice (S18).

**7. When something goes wrong.** Says it builds on page 5 and does. The first half (colours,
notifications, the retry line, two kinds of failure) explains behaviour met on pages 3 and 4,
and it reads as the explanation those pages promised. The numbered path for a printer that
cannot be reached is easy to follow and each step ends with what success looks like. The page
ends on B1 (no way to tell the developers) and repeats page 6's "what other users see" (S19)
and the unconditional "loses nothing" (B2).

**As one story:** yes, from first opening to recovery, with one person and one printer through
pages 2 to 4 and 6. No how-to page needs a later how-to page to be understood, except the Mac
permission (S15) and "notification" (defined on page 7, used from page 3).

**Reference pages reached directly:** most can be read alone, because each opens with "Words
used on this page" or defines its terms in brackets ("the slicer (its server that runs Orca
Slicer)", "an instance (one copy of a part on the plate)"). Exceptions: limits.html uses "the
wizard" undefined; advanced-settings.html uses "the changes box" and "the summary's pill"
without saying what they are; layout-step.html refers to "Lay out for on the Send step";
errors.html fails the reader with a message in hand as in S25 and S26.

**Help texts:** each makes sense on its own screen within its few sentences, says what the
screen is for, what to do and what most often goes wrong, and defines the one or two terms it
needs (printer connector, instance, printer type). Exceptions: S34 (link labels as sentence
subjects), the two senses of "printer's screen" (B3), "Wait for the slicing card to finish"
(step-preview; a card does not finish), "built-in profile" unexplained (step-settings), and
"A printer of another type" (step-send; see B4).

## What works

- Every how-to page opens with what it covers and what is needed, and ends with "What comes
  next". I always knew why I was being told something.
- "When it worked" after each procedure, with the exact line to expect, and the likeliest
  failures straight after. This is the best habit in the set.
- Reasons are given in a clause, where the reader asks for them: why there is a printer
  connector at all, why nothing queues ("a queued print would start by itself on a plate nobody
  has cleared"), why the first 20 seconds are quiet, why the icon says Free after a failed
  print, why Arrange never turns a part.
- One running example (Sam Rivera, Quillmont Makers, two brackets and a pulley) through setup,
  printing and watching.
- Exact quotation of what the screen and the terminal say, so a reader can match them.
- Plain statements of what has not been seen on a real printer, placed where the reader would
  meet the case.
- Reference pages that define their own words at the top, so a reader arriving from a search
  is not lost.
- "Check that it is running" before "Start it", with the reason, and the table of what each
  last line of `status` means.
- The two kinds of failure (something you can act on; a fault inside PenguinSlicer) and the
  four message colours give the reader a model that the later pages then keep to, apart from
  S30.
