# Phase 2: the guide to the build of the owner's review feedback

The owner reviewed phase 2 on Wed 2026-12-02, from
[the guide for the owner's review](phase-2-review-guide.md), and gave 28 items of feedback,
kept in the owner's words in [the owner's review feedback](phase-2-review-feedback.md). Every
item was built in one build on the branch that carries this guide, from about 13:37 on Wed
2026-12-02 to 02:29 on Thu 2026-12-03 (Pacific time), the final review's fixes included. This guide says, item by item, what was built, what to look at or try
in the running copy at http://localhost:6238/, and what falls short. Then it gathers in one
place what falls short or was not done, the decisions the builders made that the owner may
want to overrule, and how the build was made and checked. Two more items, 29 and 30 about the
Layout step, were given on Thu 2026-12-03 and built after the others on a branch of their own;
their sections follow item 28 and their decisions are in their record.

Each item links to its pictures, taken at panel widths of 320 px and 680 px, and to the record
of the batch that built it. A batch's record says in full what was built, every decision with
its reason, and the suites run; the list of records is in
[the build's folder](orchestration/phase-2-feedback/README.md). An item that only changed
documents has no pictures.

## The items

### 1. The New plate button: "Remove all parts"

The button on the Parts step now reads "Remove all parts". It opens a confirmation that asks
"Remove all parts?", with two buttons, Cancel (first, and the one the keyboard is on) and
Remove all. None of the three says "plate". What the button does is unchanged.

**Try:** add two parts, press Remove all parts, then Cancel, then again and Remove all.
Pictures: [panel-1](orchestration/phase-2-feedback/look/panel-1/README.md), the pair
"remove-all". Record: [panel-1](orchestration/phase-2-feedback/records/panel-1.md).

### 2. Messages that stop the user: one style, at the top

Everything that holds the user on a step is now a red message of one style (a white box, a
pale red outline, a red left edge, a red first line), at the top of the step under its title.
On the Parts step that is the message about too many instances, which moved up from under the
list, and the refusal of a twenty-sixth part, which was a notification. The refusal keeps a
close button, since it tells of something that happened once; the message about instances has
none, since it lasts exactly while it is true. Both lost the word "plate": "163 instances are
too many to print together." and "Up to 25 different parts can be printed together, so Gusset
Plate was not added." They stay in sight at the top while a long list of parts scrolls under
them, so a quantity raised low in the list shows its reason where the user is. On the Layout
step, what holds Next is said at the top by the step's one-line status line above the 3D view,
which now has the red message's look (red left edge, pale red ground, bold red words) and names
the first problem, with "+1 more ↓" when there are others; the red messages with their buttons
stay under the view, where the mockup has them. That way nothing above the view ever changes
height, and the view never moves on the page while the user drags or turns (the final review
found that messages above the view moved it by up to 105 px at the release of a drag). An
instance left beside the plate with no free spot also has its red message, so Next is never
held without one. The Preview step's failures were already of this style and at the top.

The same words, without "plate", run through every sentence that asks the user to print some
instances another time: the two limits say what "can be printed together", and the remedy is to
"print the rest later" or "print them later". That holds on the Layout step ("Press Arrange to
make room, or lower some quantities and print the rest later."), in Arrange's offer when not
every instance fits, in the slice service's sentences (too many instances or parts, out of
memory, instances too close, a sliced file too large) and in the front server's refusal of a
sliced file over 50 MB (decision 1).

**Try:** on the Parts step, add eight parts (the repository's `contracts/examples/parts` and
its folder `real` hold fifteen), scroll to the last and raise its quantity until the
instances number more than 150 together; on the Layout step, drag one instance onto another,
then away again, several times. The refusal of a twenty-sixth part needs 25 different part
files added first, more than the repository holds, so only the pictures "parts-holds" show it.
Pictures: [panel-1](orchestration/phase-2-feedback/look/panel-1/README.md), the pairs
"parts-holds", "layout-holds" and "layout-beside", taken before the final review's change, and
[wizard-r1](orchestration/phase-2-feedback/look/wizard-r1/README.md) for the screens as they
are now; [final-slice](orchestration/phase-2-feedback/look/final-slice/README.md) for
Arrange's offer, which says "print the rest later", two of the Preview step's failures, which
say "print them later", and the Layout step with an instance beside the plate, whose words
did not change. Records: [panel-1](orchestration/phase-2-feedback/records/panel-1.md) (three review
rounds), [join](orchestration/phase-2-feedback/records/join.md) and
[the final review's](orchestration/phase-2-feedback/records/final-review.md).

**Falls short:** on the Layout step the full red messages are under the 3D view, not at the
top; the top holds their one-line summary in the same style. At 680 px on a short panel the
messages can be below the fold; a click on the red line brings them into sight.

### 3. The Parts step: one column at every width

The list of parts is one column at every panel width, at most 480 px wide and held at the
left. The whole step is held to that column, so the upload area and the messages line up with
the list.

**Try:** widen the panel past 680 px with four parts on the plate.
Pictures: [panel-1](orchestration/phase-2-feedback/look/panel-1/README.md), the 680 px
pictures of "parts-holds" and "remove-all". Record:
[panel-1](orchestration/phase-2-feedback/records/panel-1.md).

### 4. The Settings step: one column, 480 px at most

Filament, Profile and the four quick changes sit one below the other at every width, in a
column at most 480 px wide held at the left. Advanced settings keeps its setting groups to the
same 480 px. The 3D views and the cards that hold them keep the panel's full width.

**Try:** the Settings step and advanced settings at a wide panel.
Pictures: [panel-1](orchestration/phase-2-feedback/look/panel-1/README.md), the pair
"settings-step". Record: [panel-1](orchestration/phase-2-feedback/records/panel-1.md).

### 5. The menus' chevron: more room before the edge

Every menu of the panel now draws its own chevron, 12 px in from its right edge (8 px in
advanced settings' smaller menus), with the menu's text kept clear of it. When the computer is
set to high-contrast colours, the menus go back to the browser's own chevron, so the arrow
never disappears against a dark background.

**Try:** any menu on the Settings step and in advanced settings.
Pictures: [panel-1](orchestration/phase-2-feedback/look/panel-1/README.md), the pair
"settings-step". Record: [panel-1](orchestration/phase-2-feedback/records/panel-1.md).

### 6. The values of the Infill and Walls menus

Infill offers 10, 15, 20, 30, 40, 50, 90 and 100 percent; Walls offers 2, 3, 4, 5 and 6. A
value set in advanced settings that is not on a list still shows as one more entry at the top
of its menu, as before.

**Try:** open each menu on the Settings step.
Pictures: [panel-1](orchestration/phase-2-feedback/look/panel-1/README.md), the pair
"settings-changed" (Infill at 20 percent, Walls at 5). Record:
[panel-1](orchestration/phase-2-feedback/records/panel-1.md).

### 7. Advanced settings: every control on one right edge

Every value box and menu in advanced settings now ends at the same right edge. The unit after
a control has one width; a unit that may also be a percentage is written on two lines, the
unit and then "or %".

**Try:** advanced settings, the scarf seam settings and the Speed section.
Pictures: [panel-1](orchestration/phase-2-feedback/look/panel-1/README.md), the pair
"advanced-scrolled". Record: [panel-1](orchestration/phase-2-feedback/records/panel-1.md).

### 8. Advanced settings: three levels that read as three

Built as the owner chose, ideas 1, 2, 4 and 6. Below 480 px a section's heading is a tinted
band across its card, and it stays pinned at the top of the list while its rows scroll; from
480 px, where the sections are a rail at the left, the column's own heading is pinned the same
way. A setting group's heading is small capitals in grey, semi-bold, with its "· 1 changed"
beside it, no rule under it, and more space above it than below. The group's chevron and the
rows' indent are unchanged. A setting reached with the keyboard is scrolled clear of the pinned
heading.

**Try:** advanced settings at 320 px, scrolling deep into Speed; then the same with the panel
wide.
Pictures: [panel-1](orchestration/phase-2-feedback/look/panel-1/README.md), the pairs
"advanced-top" and "advanced-scrolled". Record:
[panel-1](orchestration/phase-2-feedback/records/panel-1.md).

### 9. The view of every setting is called "Advanced settings"

The button, the view's header, the changes box and every tooltip say "Advanced settings", in
place of the mockup's name. The term is changed the same way in the plan, the architecture, the four guides and their details
files, the contracts and the comments of the code. The names the code stores are unchanged, so
no plate stored in a browser is lost. The panel's style sheet still holds the old name in
three comments, because it is kept byte for byte equal to the mockup's.

**Try:** the Settings step's button, and the tooltip of a quick change.
Pictures: [panel-1](orchestration/phase-2-feedback/look/panel-1/README.md), the pair
"settings-step". Records: [panel-1](orchestration/phase-2-feedback/records/panel-1.md) and
[rename-and-documents](orchestration/phase-2-feedback/records/rename-and-documents.md).

### 10. The Layout step on the MacBook Air

Nothing to build. The wizard's guide now records, beside the unmeasured figure, that the owner
found the Layout step "very good" on a MacBook Air in first testing on Wed 2026-12-02. No frame
rate was given, so the target of 30 frames a second at 150 instances is still unmeasured on a
machine with a graphics card. Record:
[rename-and-documents](orchestration/phase-2-feedback/records/rename-and-documents.md).

### 11. The rotation handle turns the part itself

Everything about the handle now belongs to the selected instances. The dashed box round the
selection is gone; the selection is drawn as each instance's own outline, which turns with
it. One instance turns about the centre of the box that holds it as it lies, which a turn does
not move; several turn about the middle of their centres, which a turn keeps. The handle sits
a fixed distance outside the selection's outline in a direction fixed to the selection, so
after a turn it is where the pointer left it, and the distance never changes. The part turns
through the angle the pointer sweeps round that centre, in whole degrees during the drag, so
nothing jumps at the release; ten turns of 9 degrees end exactly as one of 90. The handle moves
off the blue face patches once, when they first show, and never again by itself.

While building this, a fault was found that may be part of what felt wrong: a press on the 3D
view made the panel scroll, so the plate slid from under the pointer and the first movement of
a turn jumped by tens of degrees. It is fixed. The final review found a second such fault: at the
release of a turn or a drag that made, changed or ended a problem, the red messages then above
the view pushed it down or up the page by 18 to 105 px, so the handle was no longer under the
pointer. The view now never moves on the page (item 2 says how).

**Try:** turn one real part several times in a row with small and large turns, then several
parts at once. Whether it feels right is the owner's to judge.
Pictures: [layout-1](orchestration/phase-2-feedback/look/layout-1/README.md), the "turn-one"
and "turn-group" pictures before, during and after, taken again after the final review's
change, so they show the screen as it is now. Record:
[layout-1](orchestration/phase-2-feedback/records/layout-1.md).

**Falls short:** the dashed outline is hard to see under a flat part seen from above.

### 12. A rotation surviving New plate

Reproduced first: turn an instance, remove all parts, add the same file again, and the turn
came back. The cause: the Layout step kept its instances and matched them to the parts only
when the Layout step was shown, so a part removed on the Parts step and added again found its
old instances waiting. Now removing a part, or all of them, forgets at once every instance of
that part, its turn, its face, its place and the way it was laid, whatever step the user is
on. Changing a quantity, or adding a different part, keeps the existing instances' turn and
place, as the owner asked.

**Try:** turn an instance, go to the Parts step, remove its part, add the same file, open the
Layout step; then the same with Remove all parts; then change a quantity and see the turn
stay. Record: [layout-1](orchestration/phase-2-feedback/records/layout-1.md).

### 13. Red while dragging

During a drag, the instances turn red at the moment the problem appears and go back the
moment it is gone, while the pointer is still held, and the same during a turn by the handle.
The one-line status at the top turns red in its own place at the same time and names the
problem, and the red messages under the view change with it, whatever showed at the press, so
the words and the colours always agree. A green note of what the wizard did ("Arranged 4
instances.") goes at the first move or turn, so it never stands beside a problem the user has
just made. The line at the top of the panel that says why a tab is held ("Layout first: …")
is drawn over the top of the step, hanging from the tabs, so its coming and going never moves
the view either; a press on what it covers reaches what is under it.

**Try:** drag an instance onto its neighbour and back without letting go; then, with one
problem showing, drag a third instance onto them, and press the Preview tab.
Pictures: [layout-1](orchestration/phase-2-feedback/look/layout-1/README.md), the "drag-red"
pictures, and [join](orchestration/phase-2-feedback/look/join/README.md), both taken again
after the final review's change, so they show the screens as they are now,
[wizard-r1](orchestration/phase-2-feedback/look/wizard-r1/README.md), and
[wizard-r3](orchestration/phase-2-feedback/look/wizard-r3/README.md) for the line over the
step. Records:
[layout-1](orchestration/phase-2-feedback/records/layout-1.md),
[join](orchestration/phase-2-feedback/records/join.md) and
[the final review's](orchestration/phase-2-feedback/records/final-review.md).

### 14. The spacing rule follows the printed shape, so parts nest

Before anything changed, nested parts were sliced with the real Orca to learn what the item
listed as not known. Orca slices nested parts with supports off at every gap tried, down to
half a millimetre. With supports on, 12 mm between the parts' shadows (defined below) keeps
every support clear of the other part, while 8.5 mm lets two parts' supports cross. So the
figures stay 5 mm with supports off and 12 mm with supports on.

Two shapes of an instance seen from above carry the rules. Its **shadow** is the shape the
whole part would cast on the plate in light from straight overhead, its hollows and holes
kept open; its **footprint** is the shadow with its hollows filled in, the shape a rubber
band stretched round it would take. The spacing is now measured between shadows, in the
wizard and in the slice service alike: a row of L-shaped parts nested 5.01 mm apart passes,
and at 4.99 mm the pair is named with its distance. The margin at the plate's edge is
measured on the footprint, which gives the same answer there. Arrange is not changed: it
still packs footprints and never nests, as the owner decided; packing shadows is in the plan
as future work. A shared set of plates (nested
corners, a part in a ring's hole, parts overhanging towards each other) holds the two checks to
the same answers, and the joined suite slices hand-nested corners through the real slice
service.

**Try:** add the L-shaped part `contracts/examples/parts/corner.stl` from the repository (an
L 60 by 60 mm with arms 10 mm wide; on GitHub, its page's download button saves it) with a
quantity of three, nest them by hand on the Layout step, slice, and look at the warnings
with the result.
Pictures: [layout-2](orchestration/phase-2-feedback/look/layout-2/README.md). Records:
[measure-nesting](orchestration/phase-2-feedback/records/measure-nesting.md),
[contracts](orchestration/phase-2-feedback/records/contracts.md),
[slice-2](orchestration/phase-2-feedback/records/slice-2.md) (three review rounds),
[layout-2](orchestration/phase-2-feedback/records/layout-2.md) and
[join](orchestration/phase-2-feedback/records/join.md).

**Falls short:**

- Nested plates that print well can carry Orca's own warning "… is too close to others, and
  collisions may be caused." in the result (a part in a ring's hole always does). It is Orca's
  warning and is shown as it comes.
- A part tucked wholly under another's overhang is refused, though nothing of the two is near
  at any one height: seen from above their shadows overlap.
- A plate made only to defeat the check (many large parts whose footprints all overlap
  while the parts stay apart) is refused as too close once the check's work passes a fixed
  bound, without its shadows being measured. Every plate of real parts stays at least
  about 800 times under each bound.

### 15. The slicing card: no expected time

The slicing card shows the percentage, the stage and the time taken ("0:31 elapsed"), and
nothing else about time: no time left, no "finishing", no "taking longer than the expected".
The slice service still sends and logs its seconds expected, so the estimate can be fitted
again later; that is in the plan as future work. The amber line "no news since …", which says
the figures have stopped arriving, stays.

**Try:** slice a plate and watch the card.
Pictures: [panel-2](orchestration/phase-2-feedback/look/panel-2/README.md), the pairs
"slicing-late" and "slicing-news". Records:
[panel-2](orchestration/phase-2-feedback/records/panel-2.md) and
[slice-1](orchestration/phase-2-feedback/records/slice-1.md).

### 16. "It seems object …"

Nothing to build: the sentence is Orca's own, and by the owner's condition it stays.

### 17. The Send step with no printer paired

The Send step says "Sliced file cannot be sent directly to printer." and one sentence, "Follow
these instructions to pair a printer with PenguinSlicer.", the whole sentence a link to the
page of instructions on GitHub, opened in a new tab. Download stays beside it. The sentence
about Orca Slicer and Bambu Studio and the "Pair a printer" button are gone. Pairing itself
stays in the printer details, opened from the printer-status icon at the top right of every
step. The page of instructions is [How to pair a printer](guides/how-to-pair-a-printer.md),
which already existed. It now opens with what pairing does and a paragraph for a reader
arriving from the Send step, gives the program's install as one command, and keeps what has
not been tried at a real printer in one section at its end. The wizard's link opens the copy
on `main` on GitHub, which has none of these changes until this branch is merged; until
then, read the page here.

**Try:** with no printer paired, slice a plate and open the Send step; follow the link (it
opens `main`'s copy, as above).
Pictures: [panel-2](orchestration/phase-2-feedback/look/panel-2/README.md), the pair
"no-printer". Record: [panel-2](orchestration/phase-2-feedback/records/panel-2.md).

### 18. Four slice jobs may wait

One slice runs and four may wait behind it; the fifth to arrive is told the slicer is busy.
Every figure that assumed two was checked: no time limit of the wizard or the front server is
met by the longer wait, which behind four of the slowest measured plates is about two and a
quarter minutes, during which the slicing card says how many are ahead.

**Try:** nothing to see unless five plates are sliced at once; the joined suite does it.
Records: [slice-1](orchestration/phase-2-feedback/records/slice-1.md),
[front-1](orchestration/phase-2-feedback/records/front-1.md) and
[join](orchestration/phase-2-feedback/records/join.md).

### 19. No line of the slice service lost at a deploy

Both halves are built. The front server gathers the slice service's lines every 5 seconds, and
asks again at once when a stopping slice service says it still has lines. A slice service asked
to stop finishes its work, writes its last line, and waits until the front server has gathered
everything before it exits, for at most 10 seconds; past that it says so in the host's own log
view. So a deploy of the slice service loses no line from the log bucket, and a crash of it at
most the last 5 seconds. The architecture states this as decided. The tests on the hosted
service that a deploy of both servers loses no line in practice are entered in the plan for
phase 3.

**Try:** nothing to see on the screen. The joined suite stops a slice service just after it
writes lines and finds every line in the front server's log folder.
Records: [slice-1](orchestration/phase-2-feedback/records/slice-1.md),
[front-1](orchestration/phase-2-feedback/records/front-1.md),
[contracts](orchestration/phase-2-feedback/records/contracts.md) and
[join](orchestration/phase-2-feedback/records/join.md).

**Falls short:** whether the 10 seconds fit inside the time the host allows a stopping
service is measured in phase 3, as is whether the host stops the old service before the new
one takes its address (if not, the old one waits its full 10 seconds and its last lines reach
only the host's log view).

### 20. A megabyte is 1,024 × 1,024 bytes

Every size a user reads, in the wizard, the front server and the slice service alike, counts a
kilobyte as 1,024 bytes and a megabyte as 1,048,576, by one rule: rounded up to a tenth, so a
file over a limit never reads as the limit. A part may be 7.5 MB (7,864,320 bytes) and 157,284
triangles, the most a binary STL can hold in that size, so the two limits meet again. The
sliced file's limit reads "50 MB". The refusal of a part over the limit names only sizes, with
no triangle count: the wizard says "bracket.stl is 7.6 MB. PenguinSlicer takes parts up to
7.5 MB, so it was not added.", and the front server and the slice service say "larger than
7.5 MB". The measurements made with parts of 150,000 triangles were not run again,
as the owner ordered, and each still names the figure it was measured at.

**Try:** add a file just over 7.5 MB, and download a sliced file to see its size. No such
part is in the repository; the wizard reads a file's size before its contents, so any file
named `.stl` will do. In a terminal on the Mac,
`dd if=/dev/zero of=$HOME/Desktop/big.stl bs=1024 count=7700` makes one of 7,884,800 bytes,
which the wizard refuses as "big.stl is 7.6 MB.".
Pictures: [panel-2](orchestration/phase-2-feedback/look/panel-2/README.md), the pairs
"over-size" and "downloaded", and [front-1](orchestration/phase-2-feedback/look/front-1/README.md),
the pairs "part-over-size" and "sliced-file-too-large". Records:
[contracts](orchestration/phase-2-feedback/records/contracts.md),
[slice-1](orchestration/phase-2-feedback/records/slice-1.md),
[front-1](orchestration/phase-2-feedback/records/front-1.md) and
[panel-2](orchestration/phase-2-feedback/records/panel-2.md).

### 21. Failure sentences that say nothing of the inside

Failures are now of two kinds. Where the user can do something about the plate, the sentence
says what to change, without figures of the inside: "This plate is too large to slice." Where
the fault is the service's, every component says the same two sentences, the service's words:
"Something went wrong inside PenguinSlicer." and "Tell the PenguinSlicer team what you were
doing when it happened." They give no means of contact, as the owner ruled. The full reason,
with the component's own sentence first, goes to the log, so support can still tell every
failure apart. Such a failure offers Slice again only where trying again may help, and no
Details. A check shared by every component walks every sentence a user can read for the words
of the inside (disk, files and folders, memory, crashes, "needs fixing", requests and the like)
and for "student", "mentor" and "team" but in "the PenguinSlicer team".

**Try:** nothing in ordinary use shows a failure of the service; the pictures do.
Pictures: [panel-2](orchestration/phase-2-feedback/look/panel-2/README.md), the pair
"service-failure", and [front-1](orchestration/phase-2-feedback/look/front-1/README.md), the
pair "service-failure". Records:
[contracts](orchestration/phase-2-feedback/records/contracts.md),
[slice-1](orchestration/phase-2-feedback/records/slice-1.md),
[front-1](orchestration/phase-2-feedback/records/front-1.md),
[panel-2](orchestration/phase-2-feedback/records/panel-2.md) and
[join](orchestration/phase-2-feedback/records/join.md).

**Falls short:** a failure of the service that cannot be tried again shows its two sentences
with no button at all on the Preview step; the user moves on with Back or the step tabs.

### 22. No old sliced file on offer

A reviewer who did not write the wizard listed every input of a slice and every way each can
change, and tried 45 cases, each by a test of every place a sliced file is used: the layer
preview, the figures of the result, Download and Send (the final review added a 46th, the
Brim quick change, which held). Eight were broken; every one is fixed
with a test that failed before the fix. The two a user could meet in ordinary use: changing the
layout while a slice ran and then taking the Send tab downloaded the old file; and moving on
while a part was still uploading sliced the plate without it.

The rule is now true by construction: the wizard offers a sliced file only while the plate as
it stands now is exactly the plate that was sliced, the same plate, the same instances and the
same settings, checked each time the file is about to be used. A change put back offers the
same sliced file again without slicing. The Preview step waits for parts still arriving, its
card saying "Waiting for your parts to arrive". When the configuration is read again and
changes the plate, the page slices again by itself, moving from the Send step to the Preview
step if need be. The front server never answers one slice job's request with another's file.
It does still answer each earlier slice job of a plate, by that slice job's id, with that slice
job's own sliced file for its two hours, a slice job whose plate changed while it ran included;
the wizard never offers such a file, so only a request made by hand with an id only the user's
own page held reaches it (decision 28).

**Try:** slice a plate; while it slices, move an instance on the Layout step, then take the
Send tab. Then add a large part and go straight to the Preview step.
Pictures: [invalidation-review](orchestration/phase-2-feedback/look/invalidation-review/README.md).
Record: [invalidation-review](orchestration/phase-2-feedback/records/invalidation-review.md).

### 23. The five proposals of the slice service's guide

No code changed. The slice service's guide states proposals 1 to 4 as decided, and 6,000 MB as
the accepted figure to start the hosted memory ceiling from, still measured in phase 3. The
architecture and the plate configuration's contract say the same. Record:
[slice-1](orchestration/phase-2-feedback/records/slice-1.md).

### 24. A user in very many groups

The front server keeps a user's groups, in the order Onshape gives them, for as long as the
sign-in cookie stays under 3,800 bytes, drops the rest, and writes a line in the log saying how
many it dropped. The first group is always kept, so a sign-in never ends with no group. A user
in 2 or 3 groups is never touched; a user in sixty groups with long names keeps about twenty.
How long Onshape's tokens are, and so how many groups fit, is learned in phase 3.

**Try:** nothing to see with one group; the front server's tests sign in users of 30 to 200
groups. Record: [front-1](orchestration/phase-2-feedback/records/front-1.md).

### 25. The front server's fast suite: accepted

The front server's guide and details state the target "finishes in seconds" as met, by the
owner's ruling on 7 to 10 seconds on one worker. That figure was measured at about 1,000
tests; the suite now holds 2,040, and on one worker it took 17 and 19 seconds on Wed
2026-12-02 at 22:40, Pacific time, on a machine lightly shared with other builds (about 11
seconds on two workers). So the time the owner accepted is now about doubled, with the suite;
nothing is built to make it faster. Record:
[front-1](orchestration/phase-2-feedback/records/front-1.md).

### 26. The layer preview's memory: accepted

The wizard's guide and details state the memory at the heaviest plate, 992 to 1,016 MB against
1,024 MB, as accepted by the owner on Wed 2026-12-02, to be looked at again only if users report a
problem. Record:
[rename-and-documents](orchestration/phase-2-feedback/records/rename-and-documents.md).

### 27. The four text settings: left out

Notes, extra solid infill layers and the two infill rotation templates are not offered, each
with its reason, and the slice service refuses a plate that sets one of them, as it refuses the
other settings not offered. Advanced settings shows 334 settings. A setting kept from before in
a browser is dropped, as any change the table no longer holds.

**Try:** advanced settings: no section holds a row for any of the four.
Pictures: [panel-1](orchestration/phase-2-feedback/look/panel-1/README.md), the pair
"advanced-top". Records: [slice-1](orchestration/phase-2-feedback/records/slice-1.md) and
[panel-1](orchestration/phase-2-feedback/records/panel-1.md).

### 28. The High Flow speeds

Nothing built. The plan's future work now has an item for the profiles of the real printer,
which names the High Flow speeds as a matter it must settle, and the item for taking Orca 2.5
says to check them by slicing. Record:
[contracts](orchestration/phase-2-feedback/records/contracts.md).

### 29. The selection: one strong blue

Given on Thu 2026-12-03 after the build above, and built on its own branch with item 30.
Every selected instance is now drawn in the one strong blue of the rotation handle, whatever its
part, lit and shaded so that its shape still reads, with one selected or many; the others keep
their parts' own pale colours. An instance that breaks a rule is red, and one that breaks a rule
while selected a darker red, its dashed outline and handle saying it is selected. The face
patches, which lie on the selected instance, are white so that they show on the blue. Three part
colours close to the blue, the slate blue, lavender and sky blue, became a sage, a mauve and a
peach, on the Parts step's pictures as in the view. Both changes are listed as departures from
the mockup on the owner's order in the wizard's guide.

**Try:** add three or four parts with two or three instances each; click one instance, then
Shift-click one of each part; drag one onto another while it is selected; Escape to clear.
Pictures: [layout-selection-and-shared-orientation](orchestration/phase-2-feedback/look/layout-selection-and-shared-orientation/README.md),
"one-selected", "several-selected" and "selected-breaks-rule". Record:
[layout-selection-and-shared-orientation](orchestration/phase-2-feedback/records/layout-selection-and-shared-orientation.md).

**Falls short:** a selected instance that breaks a rule reads as a darker, greyer red under its
white face patches; told from the plain red of the others mostly by that and by its handle and
outline.

### 30. The same face down for every instance of a part

A click on a face patch now lays every instance of that part on that face; a double-click on a
flat face and the selection line's link do the same. Auto-orient lays the selected instances and
every other instance of their parts their best way, or every instance when none is selected, as
before. Holding Alt (Option on a Mac) while clicking, or while pressing Auto-orient, changes only
the selected instance or instances. Each other instance is laid where it stands, about its own
centre, keeping its own turn; nothing moves and nothing is arranged by itself, and any instance
then too close or off the plate is red with the usual message and Arrange. The instance clicked
follows the usual rule of a lay-down (moved to the nearest free spot if it no longer fits). An
instance of the part waiting beside the plate is laid the new way and waits there still, so the
next Arrange places it that way. The whole change is one change: stored once, and a sliced plate
counts as changed. The pointer line over a patch says "Lay all 3 on this face: … · Alt-click:
only this one", and the Auto-orient tooltip and the list of gestures behind "?" say the same.
From the keyboard, Alt with Enter on Auto-orient, or on a too-tall message's Auto-orient, changes
only the selected instance or the one named. Alt counts if it is down when the mouse button is
let go. Auto-orient arranges the plate only with nothing selected or with Alt held; with a
selection and no Alt it moves nothing. New instances added later by raising a quantity arrive
with the face down that the part's instances all share (the orchestrator's ruling, for the
owner to overrule); when those lie on different faces, or for a part added again after being
removed, they arrive lying the part's best way.

**Try:** a part with three instances: turn one with the handle, then click a patch of another:
all three take that face, each where it was and the turned one still turned. Then Alt-click a
patch: only that one changes. Select one instance and press Auto-orient, then Alt-click it. Raise the part's quantity on the
Parts step and see the new instances take the same face.
Pictures: [layout-selection-and-shared-orientation](orchestration/phase-2-feedback/look/layout-selection-and-shared-orientation/README.md),
"lay-all-before" and "lay-all-after". Record:
[layout-selection-and-shared-orientation](orchestration/phase-2-feedback/records/layout-selection-and-shared-orientation.md).

### The Layout step after a reload (a fault, fixed)

Found while item 30 was built, on Thu 2026-12-03, and fixed on its own branch. A refresh of the
page, a sign-in or the page's own reload that landed on the Layout step showed the plate with no
instance on it until the next change, and the placement check was not run on the stored plate:
no red instances and no messages, a green status line ("No instances yet: add parts on the Parts
step."), and Next not held,
so a plate that broke a rule could go on to the Preview step and be sent to slice (the slice
service then refused it as too close, or off the plate, before Orca ran). The fault had been there
since the Layout step was first built. Now the page checks the stored plate before the step says
anything about it. Until the check answers (under a tenth of a second to a third of a second on
two parts, about 0.7 s on all eight of the robot's parts, measured on a machine without a
graphics card) the status line says "Checking the layout…" in grey, nothing else is said, and Next
and the tabs past the step are held ("Layout first: the layout is being checked."); the view
draws each stored instance where it was, lying and turned as it was, as its part is read. Then a
plate that broke a rule before the refresh shows it after, with Next and the tabs still held.
The wait always ends: an empty plate is not waited for, a part that can no longer be read leaves
the plate, and a failure of the geometry says so. A page opened on another step checks the
stored plate there too.

Fixed with it: a check that answered after Remove all parts (or after a part was removed) could
leave a message about instances no longer on the plate, which then held the Preview tab with
"Layout first:" and names of parts that were gone. An answer about a plate that has changed is
now never taken, and a plate with no instance holds nothing.

**Try:** at http://localhost:6238/, once the running copy has this fix, add two or three parts,
go to the Layout step and drag one instance onto another until it turns red; refresh the page.
"Checking the layout…" shows for a moment (longer with many or large parts), then the two are
red with their message, and Next stays held. Drag them apart and refresh again: the status line
is green once the check has answered.
Record: [layout-step-after-reload](orchestration/phase-2-feedback/records/layout-step-after-reload.md).

## What falls short or was not done

- **The Layout step's hold at the start of a drag** on the robot's real parts stays about 0.28
  seconds against the target of a quarter of a second, as before this build; nothing in it
  changed that.
- **The frame rates on a Mac**, of the Layout step and the layer preview, are still unmeasured
  (item 10).
- **The front server's fast suite on one worker** took 17 and 19 seconds at its present 2,040
  tests (Wed 2026-12-02, 22:40 Pacific, a machine lightly shared with other builds), against
  the 7 to 10 seconds the owner accepted at about 1,000 tests; on two workers it takes about
  11 seconds. On a machine with nothing else running it is not measured.
- **The Layout step's full red messages are under the 3D view** (item 2): the top of the step
  holds their one-line summary, the status line, in the same style (decision 3).
- **Nested parts** (item 14): Orca's own warning on some nested plates that print well; a part
  under another's overhang refused; a plate built to defeat the check refused past its bound.
- **The deploy of the slice service** (item 19): what the host allows at a stop is learned in
  phase 3.
- **"on one plate"** stays in the line under the Parts step's list ("2 parts, 5 instances on one
  plate."): items 1 and 2 named the button, the confirmation and the limit sentences only.
- **What a quick change's menu shows for a value not on it** stays an open item of the
  wizard's guide, though the build keeps its present behaviour (one more entry at the top).
- **The phase 2 picture scripts** that draw the old slicing card, the old Send step message
  and the old Settings step were not run again: they write into the phase 2 record, which is
  kept as it was. The new pictures are under each item. Three of them were already broken
  before this build.
- **No pictures of printer delivery's reworded sentences** (decision 23 gives their words):
  they were the contracts' example files already, which the wizard's browser suite answers
  with.
- **An earlier slice job's sliced file is still served by its id** (item 22): the owner asked
  that there be "no way we're serving up an old slice file after the user's made changes to
  the inputs", and the item's statement of what is asked says an out-of-date sliced file is
  "neither shown as current nor served". The wizard never shows or offers one, but the front server answers a request naming an earlier slice job
  of the plate with that slice job's file for its two hours (decision 28).
- **Two tabs on one stored plate without the browser's locks** (a page served over plain HTTP
  from another machine) are not tested; each tab still offers only the slice of its own plate.

## Decisions the builders made that the owner may want to overrule

Each says what was decided, why, and what overruling takes. The records hold the rest of the
decisions, each numbered.

1. **The words of item 1: "Remove all parts", "Remove all parts?", "Remove all" and
   "Cancel"; and "printed together" in the limit messages of item 2.** Short, and free of
   "plate". The same words run through the Layout step, Arrange's offer, the slice service and
   the front server: every remedy that asks the user to print some instances another time says
   "print the rest later" or "print them later" (item 2;
   [the pictures](orchestration/phase-2-feedback/look/final-slice/README.md)). Overruling: new
   words in the wizard's, the slice service's and the front server's sentences and their tests.
2. **The one style of item 2 is the red message, under the step's title.** The guide already
   defined a red message as what holds the user, and two of the three were already in it.
   Overruling to the notification's card, or above the title: a change of the panel's styles.
3. **On the Layout step, the top of the step says what holds Next in one red line, and the
   full red messages sit under the 3D view.** The status line above the view has the red
   message's look and a height that never changes; the messages, which grow and shrink, are
   under the view, as in the mockup, and the step never grows shorter while the user is on it.
   So the view never moves on the page while the user drags or turns, which item 11's feel
   requires ("after a turn it is where the pointer left it, with no jump"), and everything is
   written at every movement, so the words always agree with the red instances (item 13).
   Messages above the view moved it by up to 105 px at each release. The one line is cut
   with "…" when its sentence is longer, which at the narrowest panel, 320 px, is most
   problems' ("3 instances are closer than 5 mm with s…  Fix ↓"); the whole sentence is the
   line's tooltip and the red message under the view, and the line's "Fix ↓" brings that
   message into sight. Overruling to full
   messages at the top: the view moves down whenever a message comes, grows or goes, or the
   space for the largest message is kept empty above the view at all times.
4. **The whole Parts and Settings steps are held to 480 px**, not only the list and the menus,
   so the upload area, the messages and the changes box line up with their column.
   Overruling: a change of the steps' styles.
5. **A unit that may be a percentage takes two lines** in advanced settings, rather than every
   unit taking the widest one's room, which would cost each name 20 px at 320 px.
6. **The pivot of a turn** is the centre of the box that holds one instance as it lies, and for
   several the middle of their centres, which a turn keeps exactly; a turn moves in whole
   degrees. Overruling to a centre of area: a change of the Layout step's turning, with its
   tests.
7. **The handle moves off the face patches once only**, when they first show; afterwards it is
   drawn over them. Overruling: it would hop by itself, which the owner's statement of the feel
   forbids.
8. **The spacing is measured on the whole part's shadow**, not each layer's outline,
   because supports stand on the plate under every overhang; and the figures stay 5 mm and
   12 mm. Overruling to a per-layer measure with supports off: a change of both checks and the
   contract; the measurement says it would be safe only with supports off.
9. **Past a fixed bound on the check's work, near pairs are judged by their footprints and
   refused as too close**, so the check's time is bounded on any plate. Overruling: a hostile
   plate could hold the slice service for minutes.
10. **The service's words are "Something went wrong inside PenguinSlicer." and "Tell the
    PenguinSlicer team what you were doing when it happened."** Neither offers to try again,
    since a button does that where it may help, nor names a component or blames the user.
    Overruling: new
    words in the contract, its examples and the three components' sentences.
11. **A crash of Orca counts as a failure of the service**, as the owner named "what crashed";
    so a crash Orca meets on one part's shape suggests no other orientation or settings. Three
    more failures are counted as the service's for the same reason, that nothing the user
    changes on the plate fixes them: a plate configuration the page made malformed or too
    large, a plate configuration without its units, and a profile the slice service cannot
    read. Each therefore shows the service's two sentences with no Back to Layout or Back to
    Settings button. Overruling: the kind of each code in the contract and the components,
    with the button it then offers.
12. **"The server could not be reached." and "PenguinSlicer needs to be paired with a printer."
    stay.** The first may be the user's own connection and names no part of the service; the
    second asks the user to do something. Overruling: new words in the wizard.
13. **The whole sentence of item 17 is the link**, which reads aloud well and is a larger
    target at 320 px; the link goes to the existing page of instructions, not a new one.
14. **Sizes are rounded up**, so a file over a limit never reads as the limit; the part's limit
    is exactly 7,864,320 bytes, 36 bytes above the largest binary STL. Overruling to rounding to
    the nearest: one rule in the contract and three components.
15. **Item 22 is made true by one check each time the sliced file is used**, rather than by
    clearing it at each change; a change put back offers the same file again; removing all
    parts begins a new plate, whose earlier slice is never offered even for the same parts.
    The page moves by itself from the Send step to the Preview step when the configuration
    read again changes the plate.
16. **The cookie always keeps the user's first group**, even when that one alone passes the
    line, and "under 3,800 bytes" is strict. The cap applies whenever the cookie is set, not only
    at sign-in, and its log line also carries the count kept and the cookie's size.
17. **The four text settings are also refused by the slice service**, as the other settings not
    offered are.
18. **The panel's style sheet keeps the mockup's name for advanced settings in three
    comments**, because the wizard's tests hold it byte for byte equal to the mockup's, which is
    never edited. Overruling: drop that test, or let the copy differ from the mockup.
19. **The anchor of the heading's former name is kept** in the wizard's guide and details,
    so links from the records of earlier batches, which are not edited, still land.
20. **"The slicer is restarting" stays** as the stage line while the slice service stops for
    a deploy and the user's plate waits for the next one. It tells the user why the slice
    waits, names no part of the service, and is the one exception the error report's contract
    allows. The slicing card's line after a slice began again for that reason names no part
    of the service: "This slice began again from the start." Overruling: new words in the
    slice service's answer, the wizard's stage line, the contract's example and the guides
    that quote them. That line shows only for a slice the page knows had begun. A plate that
    was still waiting gets no such line, since it never began; nor does a page closed and
    opened again that comes back to a slice the front server no longer knows, since the page
    cannot tell whether it had begun. Overruling that: the front server would keep, for an
    ended slice job, whether it had begun, and tell the page, a change of the front server, of
    [the contract of the wizard and the front server](../contracts/wizard-front-server.md) and
    of the wizard, with their tests.
21. **Entering the Preview step waits for the Layout step's check and does not slice a plate
    it holds**; it goes to the Layout step with "Not sliced: the layout needs a change first."
    A tab click straight after turning Supports on could otherwise send a plate the slice
    service refuses as too close.
22. **A setting the slice service does not take is named by Orca's own name, not a label**:
    "The setting post_process cannot be changed here." The slice service has no label at hand
    for a setting outside the table of settings, and the contract allows the name when there
    is no label. Only a plate made outside the wizard can meet it, since the wizard offers
    only settings the table holds. Overruling: the slice service looks the label up in Orca's
    own list, a change of its sentence and its tests.
23. **Printer delivery's new words**, written to lose "requests" and the inside of the
    service: "Too many questions reached PenguinSlicer in a short time.", "Too many questions
    about the printer.", "Too many questions about your print." and "The computer beside the
    printer has not checked in yet." Overruling: new words in the contract's example files,
    printer delivery's relay and their tests.
24. **A failure of the service from an answer the page could not read offers Slice again**,
    since the same request may well be read next time; the page never retries it by itself.
    Overruling: it shows the two sentences with no button, as the failures of the service
    that cannot be tried again do.
25. **While the Preview step waits for parts still arriving**, the card's list of stages marks
    "Waiting for the slicer" as the current stage under the line "Waiting for your parts to
    arrive" ([the pictures](orchestration/phase-2-feedback/look/invalidation-review/README.md)).
    Overruling: a stage of its own for the parts, a change of the card and its tests.
26. **A Send already pressed is not recalled** by a change of the plate made while its request
    travels: it sends the sliced file the user pressed Send beside, which was the plate's at
    that moment. Overruling: the page would cancel the delivery job when the plate changes, a
    change of the Send step and its tests.
27. **The configuration's sentences about a broken rule keep the configuration's field
    paths**, such as `filaments[0].colour`: they are read by the administrator, who wrote the
    configuration, and are not the inside of the service. Overruling: each rule's sentence
    names its field in words, a change of the front server's sentences and tests.
28. **An earlier slice job of a plate still answers by its id for its two hours** (item 22).
    The front server answers a request for a slice job's sliced file or its details with that
    slice job's own, never another's, and keeps every finished slice job's file for its two
    hours, a slice job whose plate changed while it ran included; only a slice job replaced
    while it waited has no file. The wizard offers a sliced file only beside the plate it was
    made of, and no way round that from the page was found, so an earlier file is reached only
    by a request made by hand with an id that only the user's own page held, for the user's own
    file. Why not retire them: the front server's records hold the slice job, the group and the
    description, not the plate, so it cannot tell which slice jobs belong to one plate.
    Overruling: the plate's id in every slice job's record, a search of the user's records
    each time a sliced file is stored, and a rule for an earlier slice job whose file a print in
    progress still keeps, since a print keeps its file past the two hours; a change of the
    front server and of [the contract of the wizard and the front
    server](../contracts/wizard-front-server.md), with their tests.

## How it was built and checked

The build ran in batches, each with its own record, from about 13:37 to 21:40 on Wed
2026-12-02, Pacific time; the final review's fixes followed in three rounds, from 22:09 that
evening to 02:29 on Thu 2026-12-03
([the final review's record](orchestration/phase-2-feedback/records/final-review.md); the
wizard's rounds have their own records, [wizard-r1](orchestration/phase-2-feedback/records/wizard-r1.md),
[wizard-r2](orchestration/phase-2-feedback/records/wizard-r2.md) and
[wizard-r3](orchestration/phase-2-feedback/records/wizard-r3.md), and pictures,
[wizard-r1](orchestration/phase-2-feedback/look/wizard-r1/README.md),
[wizard-r2](orchestration/phase-2-feedback/look/wizard-r2/README.md) and
[wizard-r3](orchestration/phase-2-feedback/look/wizard-r3/README.md)). First a measurement and the contracts: the nested parts sliced with the real
Orca ([measure-nesting](orchestration/phase-2-feedback/records/measure-nesting.md)), then the
shared figures, words and plates every lane would build to
([contracts](orchestration/phase-2-feedback/records/contracts.md)). Then four lanes at once:
the slice service ([slice-1](orchestration/phase-2-feedback/records/slice-1.md),
[slice-2](orchestration/phase-2-feedback/records/slice-2.md)), the front server
([front-1](orchestration/phase-2-feedback/records/front-1.md)), the wizard's panel
([panel-1](orchestration/phase-2-feedback/records/panel-1.md),
[panel-2](orchestration/phase-2-feedback/records/panel-2.md)) and the wizard's Layout step
([layout-1](orchestration/phase-2-feedback/records/layout-1.md),
[layout-2](orchestration/phase-2-feedback/records/layout-2.md)). Each batch was reviewed by an
agent that did not write it, in up to three rounds; each real finding was fixed with a test
that failed first. The four lanes were then joined through pull requests
[#82](https://github.com/6238/PenguinSlicer/pull/82) to
[#85](https://github.com/6238/PenguinSlicer/pull/85) into this branch, and what joining found
was fixed ([join](orchestration/phase-2-feedback/records/join.md)). Then the review of item 22
([invalidation-review](orchestration/phase-2-feedback/records/invalidation-review.md)), and
last the term and the documents as a set
([rename-and-documents](orchestration/phase-2-feedback/records/rename-and-documents.md)).
After the final review's three rounds, every suite was run again on the final code before the
pull request into `main` was opened ([ship](orchestration/phase-2-feedback/records/ship.md)).

Every suite was run once more on the final code, the branch's last commit before this table
(`f1fd072`), each passing (Pacific time, with how long each took):

| Suite | Tests | When | Took |
|---|---|---|---|
| The slice service's fast suite, two workers | 2,098 | Thu 12-03 02:30 | 34 s |
| The front server's fast suite, two workers | 2,040 | Thu 12-03 02:30 | 31 s |
| Printer delivery's fast suite, two workers | 1,936 | Thu 12-03 02:31 | 20 s |
| The wizard's page tests and tools' tests | 1,392 and 320 | Thu 12-03 02:30 | 36 s |
| The wizard's browser suite | 349 | Thu 12-03 02:31 to 02:35 | 3 min 37 s |
| The joined suite | 92 | Thu 12-03 02:41 to 02:59 | 17 min 58 s |
| The slice service with the real Orca | 128 | Thu 12-03 02:30 to 02:34 | 4 min 10 s |
| The joined walks with the real Orca | 3 | Thu 12-03 03:01 to 03:02 | 39 s |
| The contracts' two checks (the words a user reads, the shared plates) | ok | Thu 12-03 02:31 | under 1 s |

After these runs only this table and the build's records changed.

How to run them again:

```
make -C slice test-parallel WORKERS=2
make -C front test-parallel WORKERS=2
make -C delivery test-parallel WORKERS=2
make -C wizard test
make -C wizard test-browser
make -C together test
make -C slice test-upstream
make -C together test-orca
python3 contracts/scripts/check_user_words.py
python3 contracts/scripts/make_nesting_plates.py --check
```

Each fast suite runs on half the machine's processors unless `WORKERS` is set. The two runs with the real Orca
are run one after the other, never together; `make -C together test-orca` takes the
real-Orca lock itself.
