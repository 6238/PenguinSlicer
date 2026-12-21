# Voice and audience review of the user documentation

This review reads every page source under `docs/user/pages/` (26) and every help text under
`docs/user/help/` (18), whole, against the writers' brief: voice, audience, and whether each
page behaves as its kind. It does not check whether terms are explained before use or whether
the exposition holds together in order; the cold-reader review does that. Nothing but this file
was changed.

Terms used here, each with one meaning throughout:

- **How-to page**: one of the seven numbered pages read in order.
- **Reference page**: any other page but the contents page and the not-found page.
- **Help text**: one file under `docs/user/help/`.
- **Words block**: a block of definitions at the top of a page, before its first content
  ("Words used on this page:").
- **Inline definition**: a definition put in brackets or between commas inside a sentence that
  is about something else.
- **Citation**: a page's name and line numbers of its source, such as print-parts 52-53. The
  table under [Page by page](#page-by-page) links each page's source.

## Verdict

The documentation is well above the usual standard and most of it should be kept as it is. It
is specific (figures, quoted messages, named buttons), it gives reasons, it is unusually honest
about what has not been tried, and it has almost none of the stock filler: one "simply", one
"Note that", no "ensure", "seamless", "robust", "leverage", "in order to" or "it is important
to note" anywhere, and bold is used only for controls. The how-to pages are the strongest part.

The faults are few in kind and repeat. Four clearly break the standard: one page framed around
robots, definitions written for a rule instead of a reader, the project's own dialect for
"untested", and a dozen sentences that carry too many ideas. The rest are stiffness and
leftover design-specification detail.

| Severity | Findings |
|---|---|
| Must-fix | 4 |
| Should-fix | 10 |
| Minor | 6 |

## What to keep: the three best passages

**1. watch-a-print 62-65.**

> This is how other users know the printer is busy: their Send step shows your print's card with
> your name, and says "Send comes back when the printer is free; nothing queues." PenguinSlicer
> never queues prints, because a queued print would start by itself on a plate nobody has
> cleared.

A limitation stated flat, with the one physical reason that makes it obviously right. No
apology, no hedge.

**2. when-something-goes-wrong 53-55.**

> The reason for the quiet first 20 seconds is that almost every pause is over by then, and a
> message for each would teach people to ignore messages.

This is "how to think about it" done properly: the reader now knows that silence is designed,
and why a message, when it comes, deserves attention.

**3. layout-step 176-179.**

> PenguinSlicer turns an instance by itself only when it has just laid it down itself and the
> instance is then too long for the plate. It turns it a quarter, an eighth or three eighths of
> a turn, the first that fits. A 353 mm part on a 340 × 320 mm plate fits only on the diagonal,
> and you should not have to find that out yourself.

A rule, its exact behaviour, a concrete case, and the reader's interest, in three sentences.

Close behind, and the same kind of writing: set-up-a-printer 11-16 ("Why there is a setup at
all") and 52-58 (what the two modes cost everyone who uses the printer); print-parts 163-166
("That line is the only confirmation… so the check is yours"); printer-connector 45-50, which
ends "The cost is that the access code is shown in PenguinSlicer only by asking the printer
connector, and only while it is online"; built-in-profiles 58-79 (the flow limit) and 220 ("on a
large part, the choice of profile can double the print time. Use Draft while the design is
still moving, and Structural only for parts that really carry load"); printer-status 95-96
("an ending in the evening still carries the badge at breakfast").

What these share, and what the fixes below should move the rest toward: a named actor, a
concrete figure or case, one reason, short sentences, and no vocabulary the reader has not
seen on a screen.

## Must-fix findings

### M1. One page is framed around robots

**Where:** built-in-profiles only, about 40 lines. No other page or help text has any school,
team or robotics wording.

The brief forbids robotics framing. This page says "People who print bearing blocks for robots"
(120), "People printing robot parts" (125), "people who print pulleys for robots" (139), "The
figures come from slicing five parts of a robot" (197), "The kinds of printed part people report
making for robots" (230), "drivetrains, intake linkages" (253), names its test parts "elevator
blocks" and "carriage elevator block" about thirty times (74-77, 199-218, 265-364), lists "hard
stops" (230), and cites one robotics forum six times, one link's address containing "team"
(254).

The profiles themselves are not the problem: pulleys, brackets and mounts are ordinary
mechanical parts.

**Rewrite (197-201):**

> The figures come from slicing five real parts, each alone on the build plate in the
> orientation it would be printed in:
>
> - Three bearing blocks: a large one (88.9 × 63.5 × 82.55 mm), a medium one and a small one.
> - A flanged belt pulley, 19.05 mm across and 17.78 mm tall, printed with its axis upright.
> - A flat clamp, 4.76 mm thick, with bolt holes.

Then "the large bearing block" for "the bottom inner elevator block" throughout, "people who
print bearing blocks" for "…for robots", and "a forum thread on printed bearing blocks" stays
as the link text. The forum's address cannot change, but one link text should not advertise
it: 254 can cite the thread as "a forum thread on which filaments people use and why", as it
already does.

### M2. Definitions written for a rule, not for the reader

**Where:** words blocks in 9 pages; inline definitions, 12 in 8 pages.

*Words blocks:* index 12-19, settings-step 10-20, configuration-area 13-16, printers-section
10-29 (20 lines), filaments-section 12-32 (21 lines), printer-connector 11-20, printer-models
9-22, limits 8-22, errors 17-38 (22 lines).

*Inline definitions:* parts-step 5 and 9, signing-in 18 and 125-126, settings-step 73-74 and
157, advanced-settings 102, layout-step 16, preview-step 48-49 and 64, send-step 6 and 32-33,
printer-status 51-52.

Three things are wrong with them.

1. A reference page is for finding one fact fast. errors makes a reader with a message on the
   screen scroll past 22 lines of glossary; limits puts 15 lines of definitions before a
   14-row table. The same six definitions recur almost word for word across the nine pages
   ("An Onshape group is the Onshape company or classroom whose users share one PenguinSlicer
   configuration and its printers" appears in six of them).
2. Several explain what this reader knows. "A nozzle has a size, such as 0.4 mm or 0.6 mm"
   (settings-step 16), "Slicing turns the parts and settings into the sliced file: the file of
   printer instructions that the printer runs" (preview-step 10-11), and the glossary's entries
   for slice, model and step talk down to someone who has run a printer.
3. The inline definitions break the sentence they sit in. preview-step 46-50 is the worst:

   > If you change anything on the Parts, Settings or Layout step (a part added, removed or read
   > in other units, a quantity, the filament, the profile, any setting, an instance (one copy of
   > a part on the plate) moved, turned or laid on another face, Arrange, Auto-orient), the old
   > sliced file is no longer shown, previewed, downloaded or sent.

Every one of these terms is already a link to the glossary at its first use on the page. That
link is the definition. This fix must be agreed with the cold-reader review, since it removes
text that review may be counting on: the proposal is that a linked term counts as explained.

**Rewrite (printers-section 3-31, the whole opening):**

> The Printers section of the [configuration area] lists every printer your [Onshape group] can
> send to, under the [printer connector] that reaches it. For the first setup from start to
> finish, read [Set up a printer]; this page is the reference behind it.

**Rewrite (preview-step 46-52):**

> A sliced file is offered only with the exact parts, layout and settings it was made from.
> Change anything on the Parts, Settings or Layout step and the old sliced file is no longer
> shown, downloaded or sent, and the Send step waits until you slice again. Moving one
> [instance] counts, and so does pressing Arrange. Put the change back and the old sliced file
> is yours again.

Keep one kind of definition: the two or three sentences where a term is the page's subject and
the definition says something the glossary does not (layout-step 5-8 on instances is right).

### M3. The project's own dialect for "not tried yet"

**Where:** "believed", "belief": 19 times in 10 pages (printer-models 7, errors 3, send-step 2,
and once each in configuration-area, filaments-and-profiles, parts-step, printers-section,
printer-status, set-up-a-printer, watch-a-print). "Standing": 5 times in 4 pages (errors
416-428, printer-models 193, printers-section 367, set-up-a-printer 27). "Span" and "bound": in
2 pages (printer-status 169, 197-202; watch-a-print 123). "Simulated printer" and
"designed and tested against": send-step 151-152 and 332, printer-status 72, set-up-a-printer
204, when-something-goes-wrong 107.

The honesty behind these is the documentation's best quality and every caveat should stay
(there are about 28, in 15 files). The words are the builders' words. Nobody outside the project says
"that Onshape reports every change of a part this way is believed, not seen" (parts-step 56),
"on what is believed of them" (set-up-a-printer 21), "A model PenguinSlicer believes it can send
to" (a heading, send-step 83), "the automatic updates are then believed to come back, and
PenguinSlicer is believed to lose the printer" (printer-models 64-65), "A span or a bound is
never news" (printer-status 202), or "every standing a model can have" (printer-models 193).
"Believed" is also a passive with no actor: believed by whom?

Use the plain forms the documentation already has in its better places: "nobody has yet printed
on one through PenguinSlicer" (set-up-a-printer 21-22), "printed on / not yet printed on"
(printer-models 171-175).

**Rewrites:**

| Source | Now | Rewrite |
|---|---|---|
| parts-step 56 | That Onshape reports every change of a part this way is believed, not seen. | Nobody has yet checked that Onshape reports every kind of change this way. |
| send-step 83-86 | A model PenguinSlicer believes it can send to. For the Bambu Lab X1, P1 and A1 families, what PenguinSlicer knows of the printer is believed, not yet seen at a real printer of that family. | A model nobody has printed on yet. Nobody has yet printed on an X1, P1 or A1 printer through PenguinSlicer, so what it shows about a print on one may be wrong. |
| printer-models 63-66 | The cloud, the Bambu Handy app and the automatic updates are then believed to come back, and PenguinSlicer is believed to lose the printer | The cloud, the Bambu Handy app and the automatic updates should then come back, and PenguinSlicer should lose the printer. Nobody has tried this yet. |
| printer-status 202 | A span or a bound is never news, so it never carries the badge. | The badge shows only when PenguinSlicer knows the exact time. |
| errors 416-424 | A model's standing … Believed (the X1, P1 and A1 families) | Which models PenguinSlicer sends to … Not yet printed on (the X1, P1 and A1 families) |
| send-step 149-152 | They are designed and tested against a simulated printer only. | Nobody has tried them on a real printer yet. |

For the three forms of an ending's time, drop the labels and keep the examples: "at a time",
"between two times", "before a time", as watch-a-print 117-121 already does.

### M4. Sentences that carry more than one subordinate idea

**Where:** about a dozen, in 9 pages. Each needs a rewrite of its own; these are all of the
clear cases.

| Source | The sentence |
|---|---|
| print-parts 52-53 | "a printer type is a model and a nozzle, sliced for but not sent to, for a printer PenguinSlicer does not send to." |
| print-parts 55-56 | "The size matters for line widths and layer heights, and the flow, standard or High Flow, for how fast the printer can push filament." |
| filaments-and-profiles 13-16 | "A filament is a material, made from one of the filaments in PenguinSlicer's catalog, which holds the filament profiles Orca Slicer ships for Bambu Lab printers: Generic PETG, Bambu PLA Basic, Polymaker's and others." |
| filaments-and-profiles 79-82 | "Layers chooses which of Orca Slicer's own print settings the profile builds on, for whichever printer and nozzle a print uses: finer layers, or faster ones. … On other printers, which set each Layers takes was worked out by rule rather than tried." |
| settings-step 42-44 | "New work starts on PETG with the Structural profile, while the configuration offers them and they can be printed on the printer. Otherwise it starts on PETG's first profile that can be printed, or else on the first filament by name that can." |
| advanced-settings 41-42 | "A filament setting that a profile or the printer may set for itself offers that as a choice before its field: the printer's value or the print settings' value, or its own value, which you type." |
| advanced-settings 116-117 | "A change stored in your browser earlier that the current list of settings no longer holds, or whose value no longer fits, is dropped when the page opens, since the slicer would refuse it." |
| preview-step 46-50 | Quoted under M2. |
| send-step 194 | The table cell for "Not connected": one cell of about 90 words holding four quoted lines, three alternatives in brackets and a link. |
| printers-section 45-46 | "When PenguinSlicer knows only that it was silent from some earlier time on, the row reads Offline since at least, and that time; with no time at all, Offline." |
| filaments-section 101-103 | "Each new filament gets one profile, named Standard, with what it is for set to the catalog filament's name and as Orca ships it, and Medium layers" |
| configuration-area 156-157 | "The screens prevent every change the configuration's rules forbid, so a save the server refuses as not valid would be PenguinSlicer's own fault." |
| printer-connector 217-219 | "The check blames the computer's system only on evidence. On a Mac it compares with a tool macOS always lets reach the local network; on Windows and Linux nothing is known to be blamed yet, so the step finds nothing and the failure stays with the ports." |

**Rewrite (advanced-settings 41-42):**

> Some filament settings can be left to the printer or to the print settings. Such a setting
> has a menu before its field. Choose the printer's value or the print settings' value there,
> or choose to type your own.

**Rewrite (print-parts 52-56):**

> Under **For download** come the Onshape group's [printer types]: models PenguinSlicer slices
> for but does not send to. You download the file and print it another way.
>
> **Nozzle** is the nozzle to slice for. The one fitted on the printer now is marked. Its size
> sets the line widths and layer heights. Its flow, standard or [High Flow], sets how fast the
> printer can push filament.

**Rewrite (send-step 194):** take the case out of the table into four bullets under it, one per
line the message shows.

## Should-fix findings

### S1. built-in-profiles is about a third too long, and the excess is not for the reader

At about 7,400 words it is three times the next reference page of its kind. About 4,800 of
those words serve a reader who wants to know what a profile does, why, and what it costs. The
rest is the builders' working file.

**Keep, as it is:** the two cautions (7-10); the four profiles' table and Layers (12-27); what
every profile shares (38-56); the flow limit (58-79), which is the best explanation on the
site; the settings table (81-104); the four profile sections (110-193); the cost table and its
reading (195-220); "Limits no profile removes" (248-255); "Where the profiles do not slice"
(244-246).

**Cut or move out of the user documentation:**

- "What tests would settle" (257-366, about 1,700 words). Nine test protocols with
  Question / Print / Look at / Adjusts, opening "None has been run." This is a test plan for
  whoever maintains the profiles. A reader needs one short list, "What is still open", with one
  line per open point and the setting it bears on (about 150 words). The part-cooling fan
  evidence (353-358) is worth keeping in two sentences under the filament.
- "A fifth profile" (228-230), "A maker's filament profile" (236-238), "A second material for
  supports" (240-242). These are options that were considered and turned down. A reader does
  not ask why there is no fifth profile. Keep "Hole compensation" (224-226), which tells the
  reader what to do.
- "The stock count of top layers" (106-108) and its four echoes (127, 151, 173, 269). One
  sentence where it first matters is enough: "Top shell layers 5 probably adds one layer, not
  two, since Orca Slicer already adds layers to reach 0.8 mm; nobody has checked a slice."
- "The other built-in filaments" (29-36) belongs on filaments-section, or shrinks to two
  lines; the page's title is about the PETG profiles.

**Make what stays findable.** Each setting's paragraph opens with a run-in label in plain text
("Wall loops 6 (stock 2). The sources agree…", 116). A reader looking for one setting cannot
see them. Set the labels in bold, or use a two-column table of setting and reason per profile.

**Smaller points on this page:** "process profiles" (10, 25) is a second name for what the page
elsewhere calls print settings; "on Sun 2026-12-06" (9) is a builder's date form; the opening
(5) lists the page's contents, which the headings already do.

### S2. "When it worked" as a fixed formula

**Where:** 34 times in 9 pages and 2 help texts: run-the-printer-connector 6,
set-up-a-printer 5, printer-models 5, when-something-goes-wrong 5, filaments-and-profiles 4,
printers-section 4, and once each in errors, signing-in, watch-a-print, and the help texts
config-add-printer and config-pair.

Ending each procedure with what success looks like is right and should stay. The formula is
not how a person says it: "When it worked, the panel says…" joins a past tense to a present
one, and after the fifth repetition on a page it reads as a stamp. "When it did not work"
(set-up-a-printer 192, printers-section 286) is odder still.

**Rewrite (set-up-a-printer 152 and 192):**

> The panel then says "The printer connector Shop is paired. Add its printers next."

> If the printer could not be added, the panel says what the printer connector found.

Vary it by what is seen: "You should now see…", "The window then shows…", "It worked if…".

### S3. Stiff and legalistic constructions

**Where:** throughout the reference pages; rare in the how-to pages. Four habits make most of
it.

*"Stands" for "is" or "appears".* configuration-area 8 times (59, 78, 81, 87, 153, 194, and twice in 201),
filaments-section 4 (50, 78, 162, 207), send-step 3, printer-status 3 (137, 181, 184),
printers-section 2 (37-39). "Under the menu stand two lines" (send-step 42), "Put back stands
on every save's entry but the newest. It never stands on PenguinSlicer's own entries"
(configuration-area 201), "Lines that may stand under any state" (a heading, printer-status
137).

*Noun-plus-"of" where English compounds or uses a verb.* "the card of the last print"
(send-step 291, 338; watch-a-print 81, 111, 137; when-something-goes-wrong 188), "the card of
what will be printed" (send-step 21, 32), "The check of a profile" (a heading, settings-step
155), "the fetch of the sliced file" (send-step 222-223), "the question of its model"
(printers-section 359), "not another profile's name of the same filament" (filaments-section
119), "every message of this step" (layout-step 287), "an update of the built-in default"
(configuration-area 181).

*An event as the subject.* "A click on a tab goes to that step when every step before it allows
it" (getting-started 99); "A click on a part already in the list raises its quantity"
(print-parts 22); "a click on a later step's tab is held" (parts-step 160, settings-step 163);
"A click on a surface or a sketch gives…" (parts-step 191).

*Inversions and negatives a speaker would not use.* "No keyboard support goes beyond the four
keys above" (layout-step 55); "Nothing of your work is lost" (when-something-goes-wrong 54);
"No user has rights another lacks" (getting-started 73); "each standard or High Flow, but for
0.2 mm, which is standard only" (printers-section 161-162); "A change is a difference from one
profile, and it means nothing against another" (settings-step 130; print-parts 69-70 says the
same); "what keeps it from being an ordinary printer to send to" (printers-section 57-58,
355); "A send the printer connector refuses all the same" (send-step 201); "so keep the list
true" (help config-printer 13); "older ones are let go" (configuration-area 178, limits 39).

**Rewrites:**

| Now | Rewrite |
|---|---|
| Put back stands on every save's entry but the newest. | Every save but the newest has **Put back**. |
| the card of the last print | the last-print card |
| The check of a profile | Checking a profile against the printer |
| A click on a tab goes to that step when every step before it allows it. | Click a tab to go to that step. It works once every earlier step is complete. |
| No keyboard support goes beyond the four keys above | Only those four keys work. To move, turn or lay an instance you need a mouse or trackpad. |
| A change is a difference from one profile, and it means nothing against another. | A change is measured from one profile, so it cannot carry over to another. |
| each standard or High Flow, but for 0.2 mm, which is standard only | each standard or High Flow, except 0.2 mm, which is standard only |

### S4. Passive voice where the actor is known

**Where:** about 12 pages. The documentation is mostly active; these are the places it slips,
often in the first sentence of a page.

- set-up-a-printer 5 "It is done once per printer"; 78 "This part is done on the computer…";
  165 "A pairing is kept".
- parts-step 8-9 "The check is made by the slicer"; 75 "A part you changed in Onshape is
  removed and clicked again", which is an instruction disguised as a fact.
- getting-started 69-70 "a printer set up once can be sent to by everyone"; index 15-16 "where
  an Onshape group's printers, filaments and profiles are edited".
- watch-a-print 96 "How it ended is shown apart from that word"; printer-status 24-25 and 79
  say the same.
- signing-in 99-100 "Safari is refused rather than half supported because parts of the wizard
  cannot be relied on there".
- filaments-section 145 "A profile's changes are checked before they are saved"; 149-150
  "nothing has been learned from a real print of such a profile".
- configuration-area 220 "PenguinSlicer reads it, has it checked".
- send-step 117-118 "Whatever the printer does not report about its nozzle is not checked";
  226 "Starting is the moment the print is started".
- advanced-settings 12-13 "The list of settings is taken from Orca's source code, never written
  by hand".

**Rewrite (parts-step 75):** "A row has no refresh button. If you change a part in Onshape,
remove its row and click the part again."

**Rewrite (set-up-a-printer 3-6):** "On this page you set up a Bambu Lab printer so that
everyone in your Onshape group can send prints to it. Anyone in the Onshape group can do it,
and each printer needs it once."

### S5. Words from how the product is built

**Where:** about 10 pages. The brief rules out jargon from how the product is built unless the
reader must type or recognise it. File names and commands the reader types (`connector.py`,
`uv run connector.py status`) are right to show, and so is `pressure_advance`, which appears
on the screen.

- "the wizard": signing-in 5 times, parts-step 2, errors 2, and once each in built-in-profiles,
  glossary, index and limits. The reader never sees the word on a screen, and it needs an
  inline definition each time it appears. "PenguinSlicer" or "the panel" says the same.
- "the trip" and "the failed-trip page" for the redirect to Onshape and back: signing-in 24,
  30-36, 61, 73-74, 110; errors 373.
- "deploy": configuration-area 97 and 102, errors 196. The how-to pages say "updated", which is
  the reader's word.
- "the page's memory", "your tab's memory": printers-section 117 and 275.
- "whether it holds a token" and "telling each other their abilities on every exchange":
  printer-connector 229 and 124-126. "a note of a start command whose outcome is not known yet"
  (257-258); "There is one writer of the settings at a time" (277); "what lets problems from
  the field be understood" (303).
- Calls to Onshape and its "yearly allowance": parts-step 53-55 and 124-125, signing-in
  191-193. The reader needs the consequence (three tries, then the row goes), not the
  accounting.
- "The generated list below" (advanced-settings 128); "each time this page is built" (203).
- "the server's sentence" (signing-in 177); "in the words PenguinSlicer uses for its own
  faults" (advanced-settings 38), where quoting the sentence would be shorter and clearer.
- "The page is from before several printers" (errors 230); "runs code from before this
  feature" (printers-section 150).

**Rewrite (parts-step 123-127):** "If Onshape does not answer, PenguinSlicer asks again by
itself, up to three times, and the row says "Taking longer than usual; still trying…". After
the third try the row goes and a notification says…"

**Rewrite (signing-in 24):** "If your sign-in runs out while a page is open, the page sends you
to Onshape and back by itself."

### S6. Design-specification detail left in reference pages

**Where:** 8 pages. These are facts about how the interface was designed, not facts a user
looks up. They pad the reference pages and lengthen the search for the fact wanted.

- Pixel widths: "480 pixels" or "480 px" 9 times in 5 pages (configuration-area 42, 59, 61,
  72; advanced-settings 54, 56; getting-started 98; set-up-a-printer 139; filaments-section
  207), and "4:3 from 520 px" (layout-step 26). Nobody measures a panel. "In a narrow panel"
  and "in a wide panel" say all a reader can use.
- configuration-area 67-82, "The same six rules hold on every screen of the area": a design
  rule list, with "One form at a time, with one foot" and "A question before anything is lost
  stands in place of the foot". Also 34, "the keyboard focus goes back to the gear".
- layout-step 185-186 "Its height never changes, so the view never moves"; printer-status 85-86
  "and it adds no width to the header"; send-step 309-310 "The Send button below is drawn white
  with blue words, still one press away"; parts-step 135 "**Cancel** (first, and focused)";
  advanced-settings 80-81 "since a number field cannot hold the % sign".
- What a screen reader hears: printer-status 44-46 and 220-222. Useful to a reader who uses
  one, but it belongs in one short section on accessibility, not inside the table of states.
- preview-step 133 "The four colours stay apart for the three common kinds of colour
  blindness": keep, shortened; it answers a real question.

**Rewrite (configuration-area 67-82):** replace the six rules with what a reader meets: "Every
screen has a back button that names where it goes, and one **Save** at the bottom, grey until
you change something. A screen that adds something has its own button in place of Save. Before
anything is lost, a question takes the place of the buttons."

### S7. Interface text and section names run into the sentence unmarked

**Where:** 6 pages; run-the-printer-connector is the worst.

A sentence that quotes a label or names a section without marking it cannot be parsed at first
reading:

- run-the-printer-connector 152-155: "If it says the printer connector is not running, start it
  as in Start it: that is the restart. … the computer starts the printer connector by itself;
  see A computer that starts it by itself, below." Also 113-114, 176, 196, 211, 224-225, 253,
  278, 291.
- watch-a-print 34-36: "the card's head reads Waiting for a person, and a message in amber
  quotes what the printer says, after The printer says:, with the fault's code."
- when-something-goes-wrong 27-28: "Orca Slicer's own words there, after Orca Slicer:, and a
  failed print the stages…"; 188-190.
- send-step 233-238, 294-302; printer-status 115-119; printers-section 44-46 and 166-168.

The source format already has the means: a link to a section of the same page
(`run-the-printer-connector.md#restart-it`), quotation marks for a sentence the screen shows,
and bold for a control.

**Rewrite (run-the-printer-connector 152-155):** "If you cannot find the window, [check that it
is running]. If the check says it is not, [start it]: that is the restart. If the check says it
is running and no window is open, the computer starts the printer connector by itself: see
[A computer that starts it by itself]."

### S8. What something does, without how to choose

**Where:** 5 places that matter.

- **Layers.** filaments-and-profiles 79-82, filaments-section 125-127, glossary 99-104 and the
  help text config-profile 9 all say what Layers selects inside Orca Slicer. None says how to
  pick one. built-in-profiles has the answer: thin layers for the truest outlines at a cost in
  time, thick for a quick check, and in PETG thick layers barely print faster because the flow
  limit holds the speed (58-79). One sentence of that belongs wherever Layers is chosen.
- **Binary STL only.** parts-step 20-22 gives the builder's reason ("whose length it can check
  exactly") and not the reader's next step: how to get a binary STL, which is an export option
  in Onshape and most CAD programs.
- **"PenguinSlicer stopped something that was repeating."** when-something-goes-wrong 229-231
  quotes the message and says reloading is safe. It does not say what kind of thing was
  repeating or whether anything was lost, so the reader cannot tell a nuisance from a fault.
- **Choosing a profile at the Settings step.** print-parts 57-61 says profiles are "named for
  what they are for" and that Sam keeps Structural. It does not say that the choice can double
  the print time (built-in-profiles 220), which is the thing a reader would want before
  choosing. One sentence and a link.
- **Save again or Revert.** Explained well in configuration-area 124-142; the help texts for
  the configuration screens never mention the conflict, which is one of the things people get
  stuck on there.

### S9. Two claims a little ahead of the evidence

**Where:** getting-started 9-11 and 72-73.

"so you do not install anything or tune settings to get a good first print" promises a good
first print. built-in-profiles 10 says that when the settings were chosen none of the four
profiles had been printed, and filaments-and-profiles 33-34 says G-Flex PETG's and an Onshape
group's own profiles have never been printed. "This sharing is why PenguinSlicer can be ready
to print for a new person in minutes" is the nearest thing to marketing on the site.

**Rewrite (getting-started 9-11):** "It slices on its own server with Orca Slicer, using
profiles that are already set up, so you install nothing and can print without tuning settings
first."

**Rewrite (72-73):** "Because of this sharing, a new person has nothing to set up: someone set
up the printer once, and everyone after them just prints."

If the built-in PETG profiles have been printed since built-in-profiles was written, that page
should say so; if not, print-parts should carry one line saying that the first print with a
profile deserves a close look.

### S10. How-to pages that drift into reference

**Where:** 3 how-to pages. The how-to pages are otherwise well kept to their tasks.

- watch-a-print 105-124. The exact rule for when the badge counts as seen ("You have seen it
  once its sentence is on your screen and you then do something on the page, such as a click or
  opening the printer details"), and the three forms of an ending's time, are reference detail
  that printer-status 88-104 and 191-205 already hold. The how-to needs: the badge says how the
  last print ended, it goes once you have looked, and the printer details keep the ending for
  12 hours.
- getting-started 87-105. An inventory of the header, line by line, with the 480-pixel rule and
  the tab-click rule. The reader of page 1 needs the two icons and the gear; the rest can wait
  for the reference pages.
- run-the-printer-connector 163-189, "After the update: getting your printer back". It
  describes one past update ("PenguinSlicer's update for several printers changed how…") as
  though the reader lived through it. A reader who arrives later has no such update. Reword it
  as the standing case, "When PenguinSlicer says the printer connector needs a restart", or
  fold it into "Restart it", which it repeats.

In the other direction, the errors page claims "every message" but paraphrases some where its
neighbours quote: 54, 112, 144, 219-221, 225, 235, 248, 250-251, 253, 261, 265, 282, 295. A
reader searching the page for the words on the screen will not find those. Quote them, as the
rest of the table does. Seven "what it means" cells are empty (227, 234, 348, 351, 355, 374,
377); fill them or merge the columns for those rows.

## Minor findings

### N1. Openers that announce the page, and closers that sum it up

Ten pages open with "This page says / shows / covers / explains / lists…": getting-started 3,
set-up-a-printer 3, print-parts 3, watch-a-print 3, filaments-and-profiles 3,
when-something-goes-wrong 3, signing-in 8, built-in-profiles 5, errors 3,
run-the-printer-connector 10. In the how-to pages the opener earns its place where it states
what the reader needs first (print-parts 3-6 does). In the reference pages it lists the
sections the headings already list: signing-in 8-10, configuration-area 7-9, printers-section
5-7, filaments-section 4-8, printer-connector 6-7, printer-models 5-7. Cut those lists.

"This page sets up a Bambu Lab printer" (set-up-a-printer 3) has the page doing the reader's
work; see the rewrite under S4.

Two closers say nothing: "You now know the whole path: set up, print, watch, keep the printer
connector up, and tune the configuration" (filaments-and-profiles 176-178) and "These seven
pages are the whole story" (when-something-goes-wrong 237). Start each with the next sentence.

### N2. Headings that do not describe, or that mix forms

- "The rows" (printers-section 33): "The list of printer connectors and printers".
- "Removing" (printers-section 338): "Removing a printer, a printer connector or a nozzle".
- "Times" (printer-status 191, send-step 317): "When a print ended, and how sure the time is".
- "Lines that may stand under any state" (printer-status 137), "The check of a profile"
  (settings-step 155), "A model PenguinSlicer believes it can send to" (send-step 83): see S3
  and M3.
- "Two hours, then expired" (preview-step 140) is good; so is "Print the rest later"
  (layout-step 273).
- run-the-printer-connector mixes imperatives ("Check that it is running", "Start it",
  "Restart it") with "-ing" forms ("Bringing the printer connector up to date", "Moving the
  printer connector to another computer") and noun phrases ("After the computer restarts").
  The imperatives are the ones PenguinSlicer's messages link to; make the tasks all
  imperatives.

### N3. Builders' date forms

"Bambu Lab's blog post of Mon 2025-01-20" (printer-models 39, 61), "Seen on a Bambu Lab H2S on
Sat 2026-12-05" (printer-models 80), "on Sun 2026-12-06" (built-in-profiles 9). A reader
expects "20 January 2025". The second and third are also notes to the builders: "Checked on an
H2S" says what the reader needs.

### N4. "Classroom"

"The Onshape company or classroom" appears 15 times in 11 pages. It is the nearest the site
comes to a school setting. If "classroom" is Onshape's own name for that kind of account, as
shown on the reader's screen, it is right to keep, since the reader must recognise it; if it is
not, "company or other shared account" avoids the implication. Whoever knows Onshape's wording
should decide.

### N5. Small filler

- "and is simply sent again" (when-something-goes-wrong 40): drop "simply".
- "Note that this differs from the Layout step" (preview-step 109): "This differs from…".
- "a slice thrown away would only be a wait repeated" (preview-step 38) and "the first such
  card anyone meets is worth a second look at the printer" (when-something-goes-wrong 199-200):
  turned phrases where a plain one is shorter ("you would only wait again"; "look at the
  printer when you first see this card").
- "A few words first." (settings-step 10), "Some things to know:" (layout-step 260), "Some
  things follow from this:" (signing-in 135), "Two things help when you read a message:"
  (errors 7): signposts with no content. The lists stand without them.
- "It is built for the common case and stays short" (settings-step 6-7); "the view that keeps
  every slicing setting you may change within reach" (advanced-settings 5).
- "own" as a tic: "the printer's own screen", "Orca Slicer's own names", "its own files on its
  own computer". Once per page it distinguishes; ten times it is noise.
- The five steps are listed three times on parts-step 5-13 and again on signing-in 18-19.

### N6. Help texts

All 18 help texts meet the brief's shape: no preamble, what the screen is for in the first
sentence, what to do in a list, the sticking points in a closing paragraph, and about a
screenful. step-preview and step-parts are the models. Four small faults recur:

- **A step or a screen as the actor**, in 12 of 18 first sentences: "This step chooses how the
  parts are printed" (step-settings 6), "This step places every instance" (step-layout 6),
  "This step sends the sliced parts" (step-send 6), "This task adds…" (config-add-download,
  config-add-filament, config-add-printer, config-add-profile, config-pair), "This screen
  sets…" (config-profile-advanced 6). The reader is the one who chooses. "Here you choose how
  the parts are printed: the filament, the printer, its nozzle and a profile."
- **List items that are not actions**: "Read **Its printers**" and "Read **Moving this printer
  connector to another computer** before you move it" (config-connector 9-10), "Read **From
  PenguinSlicer's catalog** to see which catalog filament it is made from" (config-filament 9),
  "Change the name if you like" (config-printer 8), "Read **What it changes**" (config-profile
  10). These describe fields in the form of steps. Say what the field tells you, or leave it
  out.
- **The closing paragraph as a run of unrelated sentences.** config-add-filament 12,
  config-printer 13, config-profile 13 and step-send 12 each put three or four separate
  warnings in one paragraph. Where a screen has one obvious action, give that action a
  sentence and spend the one permitted list on the sticking points.
- **Niche cases taking a large share of 140 words.** The P2S is in four help texts
  (config-add-download, config-add-printer, config-printers, step-send). The H2S's 0.8 mm
  nozzle takes 40 of step-settings's 150 words, and matters only to someone with that printer
  and that nozzle; a reader stuck on the Settings step is more often stuck on a greyed
  filament or on changes that were cleared.

"So keep the list true" (config-printer 13) and "a red message says each problem" (step-layout
12) are covered by S3.

## Page by page

Sources are under `docs/user/pages/`. "Worst" marks the pages that need the most work for the
standard; "light" marks pages that need only the mechanical fixes.

| Page | Kind | State | Main findings |
|---|---|---|---|
| [index](../../../user/pages/index.md) | Contents | Light | M2 (12-19 as a paragraph of five definitions) |
| [getting-started](../../../user/pages/getting-started.md) | How-to | Good | S9, S10, S3 |
| [set-up-a-printer](../../../user/pages/set-up-a-printer.md) | How-to | Good | S2, S4, M3 (21, 27) |
| [print-parts](../../../user/pages/print-parts.md) | How-to | Good | M4 (52-56), S8 |
| [watch-a-print](../../../user/pages/watch-a-print.md) | How-to | Good | S10, S7, M3 (123) |
| [run-the-printer-connector](../../../user/pages/run-the-printer-connector.md) | How-to | Good | S7, S2, S10, N2 |
| [filaments-and-profiles](../../../user/pages/filaments-and-profiles.md) | How-to | Good | M4 (13-16, 79-82), S8, S2 |
| [when-something-goes-wrong](../../../user/pages/when-something-goes-wrong.md) | How-to | Good | S2, S7, S8 |
| [signing-in](../../../user/pages/signing-in.md) | Reference | Needs work | S5 (wizard, trip, allowance), S4 |
| [parts-step](../../../user/pages/parts-step.md) | Reference | Light | M2, M3 (56), S5, S4 |
| [settings-step](../../../user/pages/settings-step.md) | Reference | Needs work | M2, M4 (42-44), S3 |
| [advanced-settings](../../../user/pages/advanced-settings.md) | Reference | Needs work | M4 (41-42, 116-117), S5, S6 |
| [layout-step](../../../user/pages/layout-step.md) | Reference | Good | S3 (55), S6 |
| [preview-step](../../../user/pages/preview-step.md) | Reference | Light | M2 and M4 (46-50), N5 |
| [send-step](../../../user/pages/send-step.md) | Reference | Needs work | M3, M4 (194), S3, S7 |
| [printer-status](../../../user/pages/printer-status.md) | Reference | Needs work | M3 (span, bound, believed), S3, S6 |
| [configuration-area](../../../user/pages/configuration-area.md) | Reference | Worst | S6 (67-82), S3 (stands), S5, M2 |
| [printers-section](../../../user/pages/printers-section.md) | Reference | Worst | M2 (10-29), M4, S2, S3 |
| [filaments-section](../../../user/pages/filaments-section.md) | Reference | Worst | M2 (12-32), M4, S3, S8 |
| [printer-connector](../../../user/pages/printer-connector.md) | Reference | Needs work | S5, M2, M4 (217-219) |
| [printer-models](../../../user/pages/printer-models.md) | Reference | Light | M3 (7 uses), S2, N3 |
| [built-in-profiles](../../../user/pages/built-in-profiles.md) | Reference | Worst | M1, S1 |
| [errors](../../../user/pages/errors.md) | Reference | Needs work | M2 (17-38), S10 (paraphrased messages), M3 |
| [limits](../../../user/pages/limits.md) | Reference | Light | M2 (8-22) |
| [glossary](../../../user/pages/glossary.md) | Reference | Light | M2 (slice, model, step), S5 |
| [not-found](../../../user/pages/not-found.md) | Other | Good | None |

## Noticed in passing, outside this review

These are not voice or audience faults; they are recorded so they are not lost.

- "the printer's status appears here within 1 minute" (when-something-goes-wrong 122) against
  "within 2 minutes" (errors 309), both given as the same quoted line.
- "After 300 seconds" (parts-step 115, preview-step 71) against "After 5 minutes"
  (when-something-goes-wrong 48, configuration-area 111, errors 196) for the same wait.
- "Quillmont Makers's configuration" (signing-in 178) is a quoted product sentence; the
  possessive is the product's.
- Several quoted remedies on the Parts step say "send a new slice" or "slice again"
  (parts-step 181-186, errors 63-67) where the reader has not sliced anything. That is the
  product's wording, not the documentation's, but the documentation quotes it without comment.
