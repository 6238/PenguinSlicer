# Errors and warnings

Look up a message here when PenguinSlicer shows one and you want to know what it means and what to
do. The page is ordered by where on the screen the message appears. Each entry starts with the
words you see, the message first and then its remedy, and says what PenguinSlicer already does by
itself. The page gives the error, refusal and warning messages of each place, and every one that
another page of this documentation quotes. A sentence that only informs, such as a progress line, is left
out.

- [Adding parts](errors.md#adding-parts)
- [The Settings step and advanced settings](errors.md#the-settings-step-and-advanced-settings)
- [The Layout step](errors.md#the-layout-step)
- [A slice that fails](errors.md#a-slice-that-fails)
- [The Send step and a print](errors.md#the-send-step-and-a-print)
- [Not connected](errors.md#not-connected)
- [The configuration area](errors.md#the-configuration-area)
- [Signing in and Onshape](errors.md#signing-in-and-onshape)
- [When Claude prints for you](errors.md#when-claude-prints-for-you)
- [The printer connector's window](errors.md#the-printer-connectors-window)
- [Warnings in amber](errors.md#warnings-in-amber)
- [Something went wrong inside PenguinSlicer](errors.md#something-went-wrong-inside-penguinslicer)
- [The line under the step tabs](errors.md#the-line-under-the-step-tabs)

A message's colour says how serious it is. Red says something failed or was refused: a red message
in the step holds you there until it is fixed, while a red
[notification](glossary.md#notification) at the top of the step only tells you. Amber is a caution:
you can go on, but read it. Blue informs, and green says something was done. Some lines are grey,
for something worth knowing that needs nothing from you.
[When something goes wrong](when-something-goes-wrong.md#message-colours) says more about how
PenguinSlicer handles problems.

The [print card](glossary.md#print-card) is the card on the Send step that follows a print, and the
[last-print card](glossary.md#last-print-card) takes its place once the print is over; several
sections below quote them.

Names inside a message are your own. Here they are examples: Bracket for a part, Shop H2S for a
printer, Shop for a [printer connector](glossary.md#printer-connector), Alex Chen for another user
and Quillmont Makers for an [Onshape group](glossary.md#onshape-group). When a message sends you to
the printer's screen, it means the printer's touchscreen, on the printer itself. PenguinSlicer's page
for a printer is called the printer's screen in the
[configuration area](glossary.md#configuration-area) wherever it is meant.

A few messages are words of the slicer or of the printer connector's window that PenguinSlicer
passes on as they are. They are quoted here like every other message.

## Adding parts

<!-- covers: codes wizard.file_unreadable wizard.part_not_drawable wizard.part_over_size wizard.too_many_parts wizard.too_many_instances slice.part_unreadable slice.part_not_binary slice.part_too_small slice.part_no_volume slice.part_too_detailed slice.part_missing front.too_many_requests onshape.export_failed onshape.not_a_solid onshape.standard_content onshape.part_too_detailed onshape.document_not_readable onshape.pick_unreadable onshape.path_not_followed onshape.unreachable onshape.asked_too_often onshape.took_too_long -->

These show on the Parts step. Most are a notification at the top of the step: a part that is
refused is not added, and the other parts stay as they were. A few show on the part's own row or
hold Next, as their rows below say. While the list holds other parts, the remedy starts with "Your other
parts are fine."

### A file you chose or dropped

| What you see | What it means and what to do |
|---|---|
| "bracket.stl could not be read, so it was not added." with "Check that the file is still there, then add it again." | Your browser could not read the file: it was moved, deleted or locked after you chose it. Add it again. |
| "bracket.stl is 7.6 MB. PenguinSlicer takes parts up to 7.5 MB, so it was not added." with "Export it again from your CAD program at a coarser resolution." | The file is over the size limit, so nothing was sent. A coarser export is almost always fine for printing. |
| "PenguinSlicer could not read this part's shape and did not add it." with "Export the part again as a binary STL and add it again." | Your browser could not read the file as a binary STL: it is a text STL, it has no volume (it is flat or a line), or it is over a part's limits. Export it again from your CAD program as a binary STL. |
| "Up to 25 different parts can be printed together, so Bracket was not added." with "Remove a part to make room, or print it later." | You reached the limit of different parts. See [Limits and figures](limits.md). |
| "160 instances are too many to print together." with "Up to 150 can be printed together. Lower some quantities and print the rest later." | You raised the quantities past the limit. Next is held on the Parts step until you lower them. |
| "This part is not watertight: its mesh has 14 open edges in 2 places. It may still slice and print. If the slice fails, look in your CAD program for faces that do not meet, then add the repaired part again." (amber) | A caution only: the part is added, but its surface has holes. Slice it, and mend it in CAD only if the slice fails. |
| "This part could not be saved in this browser, so a refresh will lose it." | The part is on the list, but your browser had no room to keep a copy. It prints as usual; a reload of the page loses it. Free some space in the browser, or add the part again after a reload. |

PenguinSlicer's server checks each part too. A part it refuses shows the part's name, then the
slicer's sentence, which calls the file this part, then the remedy. The slicer's sentences are passed on as they
are:

| What you see | What it means and what to do |
|---|---|
| `"Bracket: The file for this part could not be read as a part."` (or `"is empty."`, `"is not an STL file."`, `"has no triangles in it."`) with `"Export the part again as an STL and add it again."` | The file is damaged or is not an STL. Export it again. |
| `"Bracket: The file for this part is a text STL; the slicer needs a binary STL."` with "Export the part again as a binary STL and add it again." | Export it again as a binary STL. |
| `"Bracket: this part is too small to print (0.1 x 0.2 x 0.3 mm)."` or `"Bracket: this part is flat: it is 0 mm thick, too thin to print."` with `"Check the part's units and size, and add it again."` | Often millimetres were read as inches or the other way round. Check the units switch above the upload area. |
| `"Bracket: this part has no surface: every triangle in its file is a line or a point."` or `"Bracket: this part is loose triangles that enclose nothing, so there is nothing to print."` with `"Make the part a closed solid in CAD, export it again and add it again."` | The part has no inside: it is a surface, not a solid. |
| `"Bracket: this part is 900 x 40 x 20 mm, larger than any printer here can print in any orientation (the largest prints 360 x 360 x 360 mm)."` with `"Check the part's units, or split the part in CAD so each piece fits, and add the pieces."` | The part fits no printer, however it is turned. If the file was read in inches, the remedy adds "STL files are being read in inches." |
| "This part is too detailed to print here: it is larger than 7.5 MB." with `"Export the part again at a coarser resolution, or simplify it, and add it again."` | The file is over the size limit. |

"This browser sent parts or plates faster than the server takes them." with "Your work is kept; it
is sent again by itself in a moment." means the server asked the page to slow down. Nothing is
needed from you: the page sends the parts again by itself.

When you slice, the server may say it no longer has some of your parts. PenguinSlicer then sends
them again by itself and shows nothing.

### A click in Onshape

In Onshape's right panel you add a part by clicking it. While Onshape prepares the part, its row
says "Still waiting for Onshape…" or "Taking longer than usual; still trying…", and PenguinSlicer
asks again by itself. These are the refusals. A sentence names the part when PenguinSlicer found
its name.

| What you see | What it means and what to do |
|---|---|
| "PenguinSlicer was opened without a document." with "Close this panel and open it from a Part Studio or an Assembly in Onshape." | The panel was opened outside a document, so no click can reach it. Open it again from a Part Studio or an Assembly. |
| "Hood Surface is not a solid part, so it was not added." with "Only a solid part can be printed. Click a solid part in Onshape." | You clicked a surface, a sketch or something else that is not a solid. |
| "Socket Head Cap Screw is from Onshape's standard content, so it was not added." with "Parts from Onshape's standard content cannot be added. Click a part of your own." | Standard hardware such as screws cannot be exported. Print your own parts, and buy the hardware. |
| "Onshape could not export Bracket, so it was not added." with "Check in Onshape that it is one closed solid, not a surface and not several bodies, and that its Part Studio rebuilds with no red features." | Onshape itself failed to make the STL. Mend the part in Onshape, then click it again. |
| "Bracket is too detailed to print here: it is larger than 7.5 MB, so it was not added." with "Simplify the part in Onshape, then click it again." | The export is over the size limit. |
| "Onshape did not let PenguinSlicer read this document." with "Check that the document is shared with you in Onshape, then click the part again." | Your Onshape account cannot read the document the part is in. |
| "PenguinSlicer could not tell which part was clicked in Onshape." with "Click the part again." | The click did not name a part PenguinSlicer could read. If it keeps happening, PenguinSlicer's log shows its developers what came in. |
| "PenguinSlicer cannot yet read this kind of part in an assembly." with "Open the part's own Part Studio in Onshape and click the part there." | Clicking in the assembly again does not help. Click the part in its Part Studio. |
| "Onshape did not answer while exporting Bracket." with "Wait a moment, then click the part again." | Onshape was slow or could not be reached. PenguinSlicer had already asked again before it showed this. |
| "Onshape did not answer about the part you clicked, so it was not added." with "Click the part again later." | PenguinSlicer asked Onshape three times without an answer, and the row went. Click the part again later. |
| "Onshape asked PenguinSlicer to wait." with "Click the part again after 3:45 pm." or "Wait a moment, then try again." | Onshape limits how fast PenguinSlicer may ask it. PenguinSlicer waited as long as Onshape said and asked three times, and Onshape asked it to wait again. Click the part again after the time shown. |
| "Onshape took too long to export Bracket, so it was not added." with "Click the part again." | A large or slow part. PenguinSlicer does not ask again by itself here, so click it again. |

## The Settings step and advanced settings

These show on the Settings step, and in [advanced settings](glossary.md#advanced-settings) as you
type.

| What you see | What it means and what to do |
|---|---|
| "Can no longer be sliced" beside a filament | PenguinSlicer can no longer slice with that filament. Choose another one. |
| "Not for this printer" beside a filament, and "PETG-CF cannot be printed on a Bambu Lab A1." | The filament has no profile for the printer chosen. Choose another filament or printer. |
| "None of the filaments in this configuration fits Shop H2S. Add one with Add a filament in the configuration." | Add a filament that fits the printer, in the configuration area's filaments. See [Filaments and profiles](filaments-section.md). |
| "Nozzle not known", or "Shop H2S has not reported its nozzle yet." | The printer has not told PenguinSlicer which nozzle is fitted. Choose the nozzle yourself, or wait for the printer to report it. |
| "Structural sets Outer wall to 20000 mm/s². A Bambu Lab A1 takes at most 12000 mm/s². Choose another nozzle or profile." | A change the profile makes is past what that printer takes. Choose another nozzle or profile. |
| "Changing the filament or the profile clears your 2 changes." | A caution before you change: the settings you changed by hand go back to the new profile's. |
| "Warm sets the nozzle temperature for a High Flow nozzle only. On a 0.6 mm standard nozzle it prints Generic PETG's." | The profile sets the value for one kind of nozzle only, so on the other kind the filament's value is printed. |
| "Orca has nothing thinner for a 0.2 mm nozzle. Thin prints as Medium here." | Orca Slicer has no thinner layers for that nozzle, so the profile prints Medium layers. |
| "Generic PETG is no longer in the configuration." with "The parts now use PLA · Standard." | Another user removed the filament you had chosen, and PenguinSlicer chose the first one left. Check the choice before you slice. |
| "Nozzle temperature must be at most 350, not 2400." with "Type a value that fits." | A value you typed in advanced settings does not fit. It is refused where you type it, before anything is sent. When the row had a value before, the remedy says which one it keeps. See [Advanced settings](advanced-settings.md#a-value-the-printer-cannot-take). |
| "280 °C is outside the 230 to 260 °C that Generic PETG recommends." | A caution only: the value is allowed, but it is outside the filament maker's range. |
| "PETG already has a profile named Strong. Choose another name." | Save as profile needs a name no other profile of that filament has. |
| "PETG is no longer in the configuration, so the profile cannot be saved." with "Your changes stay in advanced settings." | Another user removed the filament while you worked. Your changes are kept, so choose another filament and save again. |
| "Save again to add your change to it, or leave without saving." or "Save again to replace that change with yours, or leave without saving." | Another user saved the profile while you were changing it. The first line of the message says who and when. |

## The Layout step

The Layout step checks every instance as you move it. Its messages are worked out in your browser,
so they come at once. The status line at the top says whether everything fits, as in "✓ All 4
instances fit the plate." or "2 instances do not fit on the plate." Under the view, red messages
list what to fix before Next, headed for example "Fix these 2 before Next:".

| What you see | What it means and what to do |
|---|---|
| "Bracket #1 and Bracket #2 are 3.1 mm apart; instances need 12 mm between them with supports on." with "Drag one away, or press Arrange." | Two instances are too close. The gap is 12 mm with supports on, which every built-in profile has, and 5 mm with them off. |
| "5 instances are closer than 12 mm with supports on." with "Press Arrange, or drag them apart." | The same, for several instances. |
| "Bracket #1 is not fully on the plate: it crosses the left and back edges." with "Drag it inward, or press Arrange." | An instance hangs over the edge. |
| "Bracket #1 is too close to the plate's front left corner, which must stay empty on this printer." with "Drag it away, or press Arrange." | The Bambu Lab P1P, P1S, X1, X1 Carbon and X1E keep that corner of the plate empty. |
| "Bracket #1 does not fit as it is turned: the plate's front left corner must stay empty on this printer." with "Press Turn it to fit to turn it and arrange the plate again." or "Lay it down another way." | The part reaches that corner wherever it lies at this angle. |
| "Bracket #1 is 352.7 mm from left to right as it is turned; the plate takes 334 mm." with "Press Turn it to fit to turn it and arrange the plate again." or "Lay it down another way." | The part does not fit at this angle. **Turn it to fit** is offered when a turn helps. When the instance also crosses an edge, the message starts "Bracket #1 is not fully on the plate:". |
| "Bracket #1 stands 270.0 mm tall; the printer prints up to 256 mm." with "Lay it down another way, or press Auto-orient." | The instance is too tall for the printer. |
| "Bracket #3 waits beside the plate: no spot on the plate is free for it." with "Press Arrange to make room, or lower some quantities and print the rest later." | There is no room for it. |
| "Arrange placed 10 of 12 instances; 2 instances do not fit and wait beside the plate." with "Lower some quantities and print the rest later, or turn or lay instances another way to make room." | Arrange could not fit everything. When laying some instances another way would help, the message instead says so, as in "Arrange keeps how each instance lies. With 5 instances laid the best way, everything would fit. Or lower some quantities and print the rest later." |
| "Bracket #1 no longer fits on the plate and waits beside it." with "No spot on the plate is free for it lying this way. The other instances stay where you put them; press Arrange to make room." | You laid an instance on a face, and it no longer fits anywhere. |
| "Alex Chen removed Shop H2S. The parts are now laid out for Lab P1S." | Another user removed the printer the parts were laid out for. Check the layout on the new printer's plate. |

Laying an instance on a face lays every instance of that part the same way, and never moves another
part's instances. An instance of that part that no longer fits where it stood moves to the nearest
free spot, and a green message says so, as in "Bracket #2 no longer fitted where it stood, so it was
moved to the nearest free spot." See
[The Layout step](layout-step.md#placement-rules) for every rule.

## A slice that fails

![A slice that failed, with the button that fixes it and Back to Layout](picture:preview-failure)

<!-- covers: codes slice.too_many_instances slice.too_many_parts slice.unknown_printer slice.profiles_not_offered slice.bad_overrides slice.bad_filament_overrides slice.unknown_filament slice.setting_past_printer_limit slice.part_too_large slice.placement_off_plate slice.placement_too_tall slice.placement_too_close slice.busy slice.stopping slice.timeout slice.out_of_memory slice.orca_too_close slice.crosses_edge slice.empty_layers slice.empty_layers_with_supports slice.no_layers slice.print_empty slice.nothing_on_plate slice.rests_on_an_edge slice.left_off_plate slice.orca_failed slice.output_too_large front.slice_unknown front.sliced_file_expired front.sliced_file_too_large front.too_many_streams wizard.plate_not_ready wizard.setting_refused wizard.preview_not_drawable -->

These show on the Preview step, where the slice runs. A failed slice says what went wrong and what
to change, with a button that takes you to the step that fixes it: **Back to Layout**,
**Back to Settings** or **Back to Parts**. Where slicing again could help, it also offers
**Slice again**, and for a gap with nothing under it **Turn on Supports and slice again**. Your
parts, layout and settings stay as they were.

Before it sends anything, the Preview step refuses a layout that the Layout step would hold:
"Not sliced: the layout needs a change first." or "Not sliced: with Supports on, instances need
12 mm between them." Go back to the Layout step and fix what it lists.

A slice that succeeds can still list warnings under its result: the first three, then the rest
folded behind a line that counts them. They come from Orca Slicer, as in:

Orca Slicer: "The precise wall option will be ignored for outer-inner or inner-outer-inner wall sequences."

The [sliced file](glossary.md#sliced-file) prints, so read the warnings and decide before you
send.

Most failures below are the slicer's own sentences, which name the part or instance.

### The layout

| What you see | What it means | Button |
|---|---|---|
| `"A part crosses the edge of the plate."` with "Move the instance fully onto the plate, or press Arrange, and slice again." | An instance crosses the edge of the printer's plate. | Back to Layout |
| `"A part was left off the plate."` with "Move every instance fully onto the plate, or press Arrange, and slice again." | Orca Slicer left an instance off the plate. | Back to Layout |
| `"No part is fully on the plate."` with "Move the instances onto the plate, or press Arrange, and slice again." | Nothing was on the plate to print. | Back to Layout |
| `"Bracket #1 is not fully on the plate."` with "Move the instance fully onto the plate, or press Arrange, and slice again." | The slicer's check found an instance over the edge. | Back to Layout |
| `"Bracket #1 is too close to the plate's front left corner, which must stay empty on this printer."` with "Move the instance away from that corner, or press Arrange, and slice again." | The slicer's check found an instance at the corner the printer keeps empty. | Back to Layout |
| `"Bracket #1 is taller than the printer can print (256 mm)."` with "Lay the part on another face so it is lower, and slice again." | An instance is taller than the printer takes. With a [raft](settings-step.md#bed-adhesion) the height is a little less, and the sentence says so. | Back to Layout |
| `"Bracket #1 and Bracket #2 are closer than 12 mm, the room supports need between instances."` or `"Bracket #1 and Bracket #2 are too close together: the slicer found that their paths would meet."` with `"Spread the instances out (or press Arrange), or remove some and print them later; then slice again."` | Two instances are closer than Orca Slicer allows. With supports on, the remedy also offers to turn supports off. With a raft and supports off the distance is 8 mm, and the remedy also offers another Bed adhesion. | Back to Layout |
| "Bracket #1 touches the plate only along an edge or at a point, so the slicer can give it no first layer." with "Lay the part on one of its own flat faces, or turn Supports on and set Bed adhesion to Raft, and slice again." | The part rests on an edge or a point, not a face, so its first layer would not hold. With supports already on, or a raft, the remedy names only the one that is missing. The same layout fails the same way, so there is no Slice again. | Back to Layout |
| `"Bracket is 400 x 300 x 20 mm, larger than the printer can print in any orientation (340 x 320 x 340 mm)."` with "Check the part's units, or split the part in CAD so each piece fits, and slice again." | A part is larger than the printer in every direction. | Back to Layout |
| `"This plate has 160 instances; up to 150 can be printed together."` with "Lower some quantities and print the rest later." | Too many instances for one slice. | Back to Layout |
| `"This plate uses 26 different parts; up to 25 can be printed together."` with "Use fewer different parts and print the rest later." | Too many different parts. | Back to Layout |

### The part

| What you see | What it means | Button |
|---|---|---|
| "Tower #1 has nothing to print between 9.9 and 11.34 mm high, so the layers above would start in mid-air." with "Turn Supports on, or repair the part in CAD so it has no gap, and slice again." | Part of the model hangs in the air with nothing under it at some height. Under **Details**, Orca Slicer's sentence gives the same heights, as in Orca Slicer: "Object can't be printed for empty layer between 9.9 and 11.34." | Turn on Supports and slice again, Back to Layout |
| The same first sentence with "Repair the part in CAD so it has no gap or loose surfaces, export it again and slice again." | The same gap with supports already on: the model itself has a gap or loose surfaces. | Back to Parts |
| `"The slicer found no layers to print: a part's surface may have holes, or a part may be too thin to slice."` with "Repair the part in CAD so it is a closed solid, check its size and thickness, export it again and slice again." | Orca Slicer found no layers to print. | Back to Parts |
| `"The slicer found nothing it can print with these settings: a part may be thinner than the nozzle can print."` with "Check the part's size and units, make thin features thicker than the nozzle, and slice again." | The slice came out empty, because the part's features are thinner than the nozzle can print. | Back to Parts |
| `"The slicer could not slice this plate."` with "Try another orientation or other print settings, and slice again." | Orca Slicer refused the slice for another reason. | Slice again, Back to Layout |
| `"One of this plate's parts must be sent again."` | You never see this: PenguinSlicer sends the part again by itself and slices. | None needed |

### The settings

| What you see | What it means | Button |
|---|---|---|
| `"The printer 'Bambu Lab X1 Carbon' is not one the slicer knows."` with "Choose a printer from the list, and slice again." | The [printer type](glossary.md#printer-type) is not one PenguinSlicer slices for. | Back to Settings |
| `"This plate's filament or print settings cannot be used with this printer."` with "Choose a filament and print settings from the lists and slice again." | The filament or profile is not offered any more. | Back to Settings |
| `"This printer does not take the build plate chosen."` with `"Choose another build plate and slice again."` | Your printer cannot use that [build plate](settings-step.md#build-plate). | Back to Settings |
| `"The filament cannot be printed on the build plate chosen."` with `"Choose another build plate and slice again."` | The filament's temperature for that build plate is 0, which means that it does not support it. | Back to Settings |
| "The setting Brim width cannot be changed here." or "The filament setting filament_start_gcode cannot be changed here." with "Change that setting to a value it takes, or back to the profile's, and slice again." | A setting you changed is not one PenguinSlicer passes to Orca Slicer, or its value does not fit. | Back to Settings |
| `"The slicer cannot use these print settings together on this printer. This plate changes Brim width from the profile."` with `"Put that setting back to the profile's value, and slice again."` | Orca Slicer refused a mix of settings on this printer. The second sentence names the settings you changed; with none changed, the remedy is `"Choose other print settings, and slice again."` | Back to Settings |
| "PenguinSlicer does not have the filament Generic ABS for this printer." with "Choose a filament from the list." | The filament has no profile on this printer type. | Back to Settings |
| "Nozzle temperature must be at most 300 on a Bambu Lab A1 with a 0.4 mm nozzle, not 320." with "Change that setting, or choose another printer." | A profile's change is past what that printer can take. | Back to Settings |
| "This plate cannot be sliced: its filament or profile is not one the configuration offers." with "Choose the filament and the profile on the Settings step, and slice again." | Someone removed the filament or profile from the configuration. Nothing was sent. Choose again on the Settings step. | Back to Settings |
| "Strong holds pressure_advance, a setting PenguinSlicer no longer has." or "Strong sets Nozzle temperature to 400, a value PenguinSlicer no longer takes." with "Choose another profile, or drop the setting on Strong's screen in the configuration." | A profile someone saved in the configuration holds a change PenguinSlicer can no longer pass on. Strong's screen here is the profile's page in the configuration area. Nothing was sent. See [Filaments and profiles](filaments-section.md#a-setting-penguinslicer-no-longer-has). | Back to Settings |

### The H2S's 0.8 mm nozzle

Every built-in profile fails at the Preview step on the Bambu Lab H2S with a 0.8 mm nozzle, because
Orca Slicer refuses their supports on that nozzle. The failure reads as a mix of settings that Orca
Slicer refused. Set the **Supports** menu on the Settings step to Off, and slice again. See
[Printer models and nozzles](printer-models.md#the-h2ss-08-mm-nozzle).

### Size and time

| What you see | What it means | Button |
|---|---|---|
| "This plate is too large to slice." with "Remove some instances or the largest part and print them later." | The slice needed more memory than the slicer can give one slice. The same parts fail the same way, so there is no Slice again. For a single instance the remedy is `"Split the part in CAD into smaller pieces, or simplify it, and slice again."` | Back to Parts |
| "This plate's sliced file would be larger than 50 MB." with "Remove some instances, print them later, and slice again." | The result is over the size limit. | Back to Parts |
| `"The slicer took too long on this plate."` with "Try again, or slice fewer instances at once." | The slice ran past its time limit. For a single instance the remedy is `"Try again; if it is too slow again, simplify the part or split it in CAD."` | Slice again, Back to Parts |

### Waiting and expired slices

| What you see | What it means and what to do |
|---|---|
| "The slicer is busy with other plates." with "Wait a minute and slice again." (amber) | The slicer's queue is full. PenguinSlicer does not slice again by itself, so press **Slice again** in a minute. |
| "The slicer is restarting; your plate will start when it is back." | PenguinSlicer is being updated. Your slice is sent again by itself for up to 5 minutes, and nothing is needed from you. If the slicer is still not back after 5 minutes, the line under the step tabs takes over, with **Try again**. |
| "no news since 0:41" in amber beside the time taken | The page cannot reach PenguinSlicer's server for now. The slice keeps running there, and the page catches up when it reaches the server again. |
| "This slice began again from the start." | The slicer lost the slice, and PenguinSlicer started it again by itself. |
| "This plate's slice has expired." with "A sliced plate is kept for two hours after it is sliced or after its last print ends. Slice it again to print it; your parts, layout and settings are unchanged." | Two hours passed since the slice or its last print ended. Press **Slice again**. |
| "PenguinSlicer has no record of this slice." with "Slice the plate again." | The slice is gone from the server. Slice again. |
| "The configuration changed after these parts were sliced." with **Slice again**, in a grey line on the Preview and Send steps | Another user saved a change to the configuration after you sliced. The sliced file still prints the settings it was sliced with. Press **Slice again** when you want the new ones. |
| "You are following more slices and prints at once than the server allows: four." with "Close another tab that is slicing or printing, or wait for one of them to finish." | Too many tabs are slicing or following a print at once. |
| "This browser cannot draw the layer preview: its 3D drawing is turned off or missing." with "Turn on hardware acceleration in the browser's settings, or use a current Chrome; the sliced file can still be downloaded on the Send step." | The sliced file is fine. Only the preview cannot be drawn. |

## The Send step and a print

<!-- covers: codes front.delivery_unknown delivery.not_paired delivery.connector_never_reported delivery.no_printer_status delivery.connector_silent delivery.printer_busy delivery.printer_paused delivery.printer_unreachable delivery.printer_state_unrecognised delivery.job_in_flight delivery.nozzle_mismatch delivery.filament_source_gone delivery.filament_source_empty delivery.filament_source_unnamable delivery.rate_limited delivery.printer_not_named delivery.model_cannot_be_sent_to delivery.plate_for_another_model delivery.storage_card_missing delivery.storage_card_problem delivery.printer_was_removed delivery.connector_needs_restart delivery.connector_lacks_kind delivery.cancel_too_late delivery.start_being_sent delivery.start_not_shown_yet delivery.already_finished delivery.not_started delivery.still_reporting delivery.nothing_printing delivery.print_stop_unavailable delivery.print_stop_lapsed delivery.warning_gone delivery.warning_answer_lapsed delivery.warning_closed delivery.printer_refused_answer delivery.printer_ignored_answer delivery.printer_did_not_stop delivery.printer_refused_stop delivery.stop_after_removal delivery.start_without_instance delivery.job_not_picked_up delivery.job_not_confirmed delivery.cancelled delivery.printer_unreachable_at_start delivery.printer_busy_at_start delivery.printer_state_unrecognised_at_start delivery.earlier_start_unsettled delivery.start_not_recorded delivery.printer_error_at_start delivery.filament_source_empty_at_start delivery.download_failed delivery.download_corrupt delivery.upload_failed delivery.start_refused delivery.start_timeout delivery.start_other_file delivery.start_refused_unverified delivery.job_failed delivery.printer_removed delivery.printer_moved delivery.print_failed delivery.print_ended_while_waiting delivery.print_vanished delivery.outcome_unknown -->

These show on the Send step: in its lines before you press Send, when you press Send, and on the
print card while a print goes. A print that ended shows how it ended on the last-print card, with
the same sentences.

### Choosing a printer and its nozzle

These lines show before you press Send. Each one keeps Send off until it is resolved, or says what
Send will do.

| What you see | What it means and what to do |
|---|---|
| "Sliced file cannot be sent directly to printer." with "Follow these instructions to pair a printer with PenguinSlicer." | You have no printer yet. Download the file, or set up a printer: see [Set up a printer](set-up-a-printer.md). The [printer details](glossary.md#printer-details) say the same with "PenguinSlicer needs to be paired with a printer." |
| "You have no printer yet." with "To add one, press No printer at the top of the panel." | The same, where a printer is chosen. |
| "PenguinSlicer cannot send to your printers yet." with "Each printer's line in the configuration says why." | Every printer you can use is a model PenguinSlicer does not send to. See [Warnings in amber](errors.md#warnings-in-amber). |
| "Waiting to hear from Shop H2S." | PenguinSlicer has no report of the printer's status yet. Wait a moment. If the icon then says Not connected, see [Not connected](errors.md#not-connected). |
| "PenguinSlicer does not recognise the status Shop H2S is reporting, so you cannot send yet." with "Look at the printer's screen; your sliced plate stays ready. Or download the file." | PenguinSlicer will not send to a printer it cannot read as free. Look at the printer's touchscreen. |
| "Shop H2S has a 0.4 mm standard nozzle. Fit the 0.6 mm High Flow nozzle." with **Slice for the 0.4 mm standard nozzle instead** | Fit the nozzle the parts were sliced for, or slice for the one fitted. |
| "PenguinSlicer cannot check the nozzle until Shop H2S reports it." with "Send turns on when it does. You can download the file now." | The printer has not reported its nozzle yet. |
| "Shop H2S does not report its nozzle flow. Check that it has a 0.6 mm High Flow nozzle." | The printer reports the nozzle size but not its [nozzle flow](glossary.md#nozzle-flow), standard or [High Flow](glossary.md#high-flow). Look at the nozzle yourself before you send. |
| "A Bambu Lab A1 has no High Flow nozzle. Choose a nozzle for Bench A1 on the Settings step." | The printer chosen cannot take the nozzle the parts are sliced for. Choose a nozzle for it on the Settings step. |
| "Lab P1S is a Bambu Lab P1S. The parts are sliced again for it." | You chose a printer of another printer type, so PenguinSlicer slices again for it. |
| "Home P1P has no PLA set up." with "Choose a filament on the Settings step.", or "Home P1P has no Structural profile for PETG." with "Choose a profile on the Settings step." | The parts must be sliced again for the printer you chose, and its [configuration](glossary.md#configuration) lacks the filament or the profile you had. Press **Change settings** and choose there. |
| "1 of 1 instances do not fit on Bambu Lab X1 Carbon (256 × 256 mm) as they are laid out." | The layout does not fit the printer chosen. Lay the parts out again for it. |
| "Alex Chen removed Shop H2S. Lab P1S is chosen in its place." | Another user removed the printer you had chosen. Check the new choice before you send. |
| "Shop H2S is no longer among your printers. Home P1P is chosen in its place." or "Shop H2S is no longer among your printers. The parts are now laid out for Home P1P." | The printer you had chosen is in a configuration that is no longer yours, for example because someone moved its printer connector. Check the new choice, and the layout, before you send. |

### Send refused at once

Nothing was sent. Your sliced file stays ready, and Download still works.

| What you see | What it means and what to do |
|---|---|
| "The configuration has no printer yet." with "Pair a printer in the printer details, then send the print again." | Add a printer first: see [Set up a printer](set-up-a-printer.md). |
| "The printer connector has not connected to PenguinSlicer yet." with "Check that the printer connector is running and that its computer is on and online." | The printer connector was paired but has not run since. Start it. |
| "The printer has not reported its status yet." with "Wait a moment, then send the print again." | The printer connector is running but has no report from the printer yet. |
| "The printer connector has been offline for 7 minutes." with "Check that the computer running the printer connector is on and online, then send the print again." | See [Not connected](errors.md#not-connected). |
| "The printer is busy printing L_Bracket-20261128-1625, 38 percent done." with "Wait for that print to finish, then send this one." | PenguinSlicer does not queue prints. Send comes back when the printer is free. |
| "The printer has a paused print, Gusset_Plate-20261128-1758, waiting for someone." with "Ask someone at the printer to resume or cancel the paused print, then send this one." | Clear the printer first. |
| "Cannot reach the printer. The printer connector is running, but the printer is not responding to it." with "Check that the printer is on and connected to the same network as the computer running the printer connector, then send the print again." | The printer is off or off the network. |
| "PenguinSlicer does not recognise the status the printer is reporting. It cannot tell whether the printer is free." with "Look at the printer's screen, then send the print again in a moment." | PenguinSlicer will not send to a printer it cannot read as free. |
| "Another print is already on its way to the printer." with "Wait until that print has started, then send this one." | Someone sent a print a moment ago. |
| "This plate was sliced for a 0.6 mm High Flow nozzle; the printer reports a 0.4 mm standard nozzle." with "Fit a 0.6 mm High Flow nozzle to the printer, then send the print again." | The Send step's nozzle line says so before you press Send. Fit the nozzle, or slice for the one fitted. |
| "The printer connector Shop needs a restart before it can print on the build plate these parts were sliced for." with "Restart it on its computer, then send again." | The printer connector was started before PenguinSlicer could slice for a build plate other than Textured PEI. See [Restart it](run-the-printer-connector.md#restart-it). |
| "The printer no longer reports the filament source chosen to print from." with "Choose a filament source again, then send the print." | The AMS slot you chose under **Print from** is gone. |
| "The slot chosen to print from holds no spool." with "Load a spool into that slot or choose another filament source, then send the print again." | The [filament source](glossary.md#filament-source) you chose is empty. |
| "The printer connector cannot start a print from the filament source chosen." with "Choose another filament source, then send the print again." | An older printer connector, or a unit it cannot name. |
| "Too many questions reached PenguinSlicer in a short time." with "Wait a minute, then try again." | Send stays off for up to a minute. |
| "The configuration has several printers, and this page did not say which." with "Reload the page to choose a printer." | The page was open since before PenguinSlicer was updated for several printers. Reload it. |
| "Shop H2S has not told PenguinSlicer which Bambu Lab model it is." with "Choose another printer." | PenguinSlicer sends only to a printer whose model it knows. See the table under [Warnings in amber](errors.md#warnings-in-amber). |
| "These parts were sliced for a Bambu Lab H2S, and Lab P1S is a Bambu Lab P1S." with "Slice them again for Lab P1S, then send." | Choosing the printer on the Send step slices again for its type. |
| "Lab P1S has no storage card in it." with "Put a microSD card in the printer, then send again." | P1 and A1 printers print from a microSD card. |
| "Lab P1S reports a problem with its storage card." with "Check the card in the printer, then send again." | Check the card in the printer, or put in another one. |
| "Sam Rivera removed Garage H2S." with "Choose another printer, then send." | Another user removed the printer from PenguinSlicer. |
| "The print did not start, because the printer connector needs a restart to take PenguinSlicer's update." with "Restart the printer connector on its computer, then send again." | See [After the update](run-the-printer-connector.md#after-the-update-getting-your-printer-back). |
| "The printer connector Shop cannot use a Prusa printer yet." or "The print did not start, because the printer connector Shop cannot use a Prusa printer yet." | The second sentence says what to do. "Restart it on its computer, then send again." means that a restart brings the version that can. "The printer connector for a Mac that can is not out yet. Choose another printer until it is." means that a restart does not help: wait. "Restart it on its computer. If that does not help, the printer connector that can is not out yet for that computer." means that PenguinSlicer cannot tell which of these it is. See [Restart it](run-the-printer-connector.md#restart-it). |
| "PenguinSlicer has no record of this print." with "Look at the printer's status at the top of the panel." | The print card asked about a print the server no longer knows. |

### While the print is being sent and started

The print card moves through Sending, Starting, Preparing and Printing. A send that ends before the
print starts shows Print not started with one of these. PenguinSlicer never starts a print twice:
where it cannot tell whether a print started, it says so and leaves the decision to you.

| What you see | What it means and what to do |
|---|---|
| "The printer connector did not pick up the print in time." with "Check that the printer connector is running and that its computer is on and online, then send the print again." | The printer connector is offline or stopped. |
| "The printer connector picked up the print and then went offline for 12 minutes. The print was cancelled before it started." with the same remedy | Check that the printer connector is running, then send again. |
| "The print was cancelled before it started." with "Send the print again when you are ready." | You or another user pressed **Cancel sending**. |
| "The printer did not respond to the printer connector for 5 minutes. The printer connector did not start the print." with "Check that the printer is on and connected to the same network as the computer running the printer connector, then send the print again." | The printer is off or off the network. |
| "The printer was busy with another print, 40 percent done, when this one arrived." with "Wait for that print to finish, then send this one." | Someone started another print at the printer. |
| "When the print arrived, PenguinSlicer did not recognise the status the printer was reporting. The printer connector did not start the print." with "Look at the printer's screen, then send the print again." | Look at the printer's touchscreen first. |
| "An earlier print sent to this printer may have started, and the printer has not shown within 10 minutes whether it did. PenguinSlicer did not start this print." with "Look at the printer, then send this print again." | PenguinSlicer would rather not start two prints. Look at the printer. |
| "The printer connector could not save a file on its computer. It did not start the print." with "Check that the computer running the printer connector has free space and lets the printer connector save its files, then send the print again." | The computer's disk is full, or the printer connector's folder cannot be written. |
| "The printer showed an error when the print was sent." with "Ask someone at the printer to clear the error on its screen, then send the print again." | Clear the error on the printer's touchscreen. |
| "The slot chosen to print from held no spool when the print was about to start, so the print was not started." with "Load a spool into that slot or choose another filament source, then send the print again." | The spool ran out or was taken out after you pressed Send. |
| "The printer connector could not download the sliced file." or "The sliced file was damaged when the printer connector downloaded it." with "Send the print again. If it fails twice, check that the computer running the printer connector is online." | The download from PenguinSlicer to the printer connector's computer failed. |
| "The printer connector could not send the file to the printer. The printer's storage may be full." with "Check that the printer is on and connected to the same network as the computer running the printer connector, that its storage has room, and that LAN Only Mode and Developer Mode are on, then send the print again." | The upload to the printer failed. [LAN Only Mode](glossary.md#lan-only-mode) and [Developer Mode](glossary.md#developer-mode) must both be on. For a Prusa, the message names neither, and asks you to check that the printer and its Raspberry Pi are on, on the same network as the computer running the printer connector, and have room. |
| "The printer refused to start the print." with "Check the printer screen for a message, then send the print again." | The printer's touchscreen usually says why. |
| "Shop H2S refused to start the print. It answered that it could not verify where the command came from." with "Check that LAN Only Mode and Developer Mode are on, then send again." | See [If a print does not start](printer-models.md#if-a-print-does-not-start). |
| "The printer did not show the print as started within 60 seconds." with "Look at the printer before sending again, because the part may be printing already. If it is not, check that LAN Only Mode and Developer Mode are on." | The part may be printing already, so look before you send again. For a Prusa, the message leaves the two modes out. |
| "The printer started a different file instead of this print." with "Look at the printer: stop the other print if nobody meant to start it, then send this one again." | Another file started on the printer instead of this one. |
| "The printer could not store the file." with "Check that a USB drive is in the printer and has room, then send the print again." | A Prusa with its own PrusaLink has no USB drive in it, or the drive is full. |
| "The printer could not store the file." with "Check that a microSD card is in the printer and has room, then send the print again." | A P1 or A1 printer did not take the file. It keeps files on its microSD card. |
| "The printer's storage is full." with "Delete files from the printer, then send the print again." | The printer answered that it has no room for the file. |
| "The printer connector could not send the print to the printer." with "Send the print again. If it fails twice, check the computer running the printer connector." | The printer connector failed for a reason it did not name. |
| "This printer connector is out of date. PenguinSlicer did not let it start the print." with "Restart the printer connector to update it, then send the print again." | The printer connector takes PenguinSlicer's update when it restarts. |
| "Alex Chen removed Shop H2S before the print started." with "Choose another printer, then send again." | Another user removed the printer. |
| "Alex Chen removed Shop H2S as the print was starting." with "Check the printer's screen to see whether it started." | The print may have started. Look at the printer's touchscreen. |
| "Alex Chen moved Shop H2S to another configuration before the print started." with "Send it again." | Another user moved the printer's printer connector. |
| "Alex Chen moved Shop H2S to another configuration as the print was starting." with "Check the printer's screen to see whether it started." | The print may have started. Look at the printer's touchscreen. |

### Cancel sending, Stop following and Stop print

| What you see | What it means and what to do |
|---|---|
| "Sending cancelled. Nothing reached Shop H2S and nothing will print." with "Your sliced plate is still here." | Your cancel worked. Send again when you are ready. |
| "The start command for this print has already been sent to the printer, so it can no longer be cancelled from here." with "Press Stop print, or stop the print on the printer's screen, if it should not go on." | It is too late to cancel the send. |
| "The printer connector may already have told the printer to start this print. You can no longer cancel it here." with "Look at the printer. If this print starts, press Stop print or stop it on the printer's screen. If it does not, send it again once PenguinSlicer shows how this print ended." | Look at the printer. |
| "The printer has not shown yet whether this print started. PenguinSlicer is still waiting to see." with "Wait for the printer to show the print, or look at the printer's screen." | Wait a moment. |
| "This print has already ended, so there is nothing to cancel, stop or stop following." with "Look at the print's last report to see how it ended." | The print is over. |
| "This print has not been started on the printer yet, so it can still be cancelled." with "Cancel the print instead if it should not go ahead." | Use **Cancel sending** instead. |
| "The printer is still reporting this print, so it is running and can only be stopped at the printer." with "Stop the print on the printer's own screen if it should not go on." | Stop following is refused while the printer reports the print. |
| "Stopped following your print on Shop H2S." with "How it ended is not known." | You pressed Stop following. The print itself goes on. |
| "Nothing is printing now, so there is nothing to stop." with "Look at the printer's status at the top of the panel." | PenguinSlicer sees no print running on the printer. |
| "This printer connector is out of date and cannot stop a print from PenguinSlicer." with "Stop the print on the printer's screen. Restart the printer connector to update it, so that later prints can be stopped from PenguinSlicer." | Stop it on the printer's touchscreen this time. |
| "The print could not be stopped from here." with "Stop it on the printer's screen." | The printer connector did not pass the stop on within a minute. |
| "The printer did not stop." with "Stop the print on the printer's screen." | Stop it on the printer's touchscreen. |
| "The printer refused to stop the print." with "The print can be stopped on the printer's screen." | Stop it at the printer. A Prusa MK3S+ refuses while it waits for a person, such as for a change of filament. |
| "Alex Chen removed Shop H2S before the stop reached it." with "Stop the print on the printer's screen." | Another user removed the printer. |
| "The printer is no longer waiting on this warning." with "Look at what the printer shows now." | Someone answered the warning first, or the printer moved on. Your answer was not sent. |
| "The answer did not reach the printer." with "Answer again, or answer the warning on the printer's screen." | The printer connector could not pass the answer on, or had no recent word from the printer. Nothing was sent. |
| "This warning can no longer be answered from PenguinSlicer." with "Answer it on the printer's screen." | An earlier answer may have reached the printer, or the printer was told to stop. Answer it on the printer's touchscreen. |
| "The printer did not accept the answer." with "Answer the warning on the printer's screen." | Answer it on the printer's touchscreen. |
| "The printer did not act on the answer." with "Answer the warning on the printer's screen." | Answer it on the printer's touchscreen. |

Look at the printer's touchscreen after you press **Stop print**.

### The camera

<!-- covers: codes delivery.camera_none delivery.camera_off delivery.picture_unknown delivery.picture_failed delivery.picture_format -->

These show where the picture would be, after you press **Show the camera** or **Take a new picture** in
the [printer details](glossary.md#printer-details) or on the Send step, or **Take a picture** on
the print card. None of them affects a print, an answer to a warning or Send.
Where the text here says to try again, the print card says "Take a new picture." See [The camera](printer-status.md#the-camera).

| What you see | What it means and what to do |
|---|---|
| "Shop H2S is not sharing its camera." with "On the printer's touchscreen, turn on LAN Only Liveview." | [LAN Only Liveview](glossary.md#lan-only-liveview) is off. Someone at the printer turns it on, then you press **Try again**. |
| "The printer connector could not get a picture from Shop H2S." with "Try again in a moment." | The printer connector tried the printer's camera and no picture came in time. If it happens again, check that the printer is on and that LAN Only Liveview is on. |
| "The printer connector Shop needs a restart before it can take pictures." with "Restart it on its computer, then try again." | The printer connector was started before PenguinSlicer could show the camera. See [Restart it](run-the-printer-connector.md#restart-it). |
| "This picture is no longer kept." with "Take a new picture." | PenguinSlicer keeps a picture only until your page has it. Press **Try again**. |
| "PenguinSlicer cannot show the camera of Lab P1S." with "Check the printer in person." | PenguinSlicer cannot read this model's camera, or the printer has just gone offline. |
| "The camera of Shop H2S sends pictures PenguinSlicer cannot show yet." with "Check the printer in person." | The printer's camera sends another kind of video than PenguinSlicer can read. Nothing you change will fix it. |
| "This browser cannot show the picture." | The picture arrived, and your browser cannot read the camera's video. Open PenguinSlicer in Chrome. |
| "The picture arrived damaged." | The picture arrived, and your browser could not read it. Press **Try again**. |
| "The printer's light is off, so the picture may be dark." | The printer connector could not turn the light on. Turn it on at the printer if you cannot see enough. |

### How a print ended

| What you see | What it means and what to do |
|---|---|
| "The print failed." with "Look at the printer and clear its screen, then send the print again." | The printer's own words follow, such as The printer says: "No print plate detected. Please make sure it is placed correctly." (0500-8061). On an X1, P1 or A1 printer only the error code shows, as in "The printer reports 0500-8061 and gives no description of it.", and with no reason at all, "The printer gave no reason." |
| "The print ended while the printer was waiting for someone." with "Look at the printer and clear its screen, then send the print again." | The printer had paused for a fault, and the print was then ended. |
| "Fix the error showing on the printer's screen, then resume the print from the printer's screen." | Shown while a print waits for a person. For a warning about the camera or the build plate, it adds "If the same warning comes back and nothing is wrong, ignore it on the printer's screen." When **Stop print** is offered, it adds "To stop the print instead, press Stop print." |
| "Look at the printer's screen." while a Prusa's print waits for a person | PrusaLink does not say what the printer waits for: a pause, a change of filament or something else. Read it on the printer's own screen and answer it there. |
| "No news from Shop H2S since 11:02 am. The print may still be running; these figures are from then." | The printer connector or the printer has gone quiet. The card keeps its last figures. |
| "The printer stopped reporting this print without saying it finished." with "Look at the printer to see whether the part is complete." | Look at the part on the printer. |
| "Contact with the printer was lost after this print was handed over to be started, so PenguinSlicer cannot tell whether it is printing, has finished or never started." with "Check the printer to see whether the part printed, and send it again only if it did not." | Look at the printer before you send again. |
| "Alex Chen removed Shop H2S, and PenguinSlicer no longer follows this print." with "Check the printer's screen to see how it ends." | The print itself goes on. |
| "Alex Chen moved Shop H2S to another configuration, and PenguinSlicer no longer follows this print." with "Check the printer's screen to see how it ends." | The print itself goes on. |
| "PenguinSlicer stopped following Alex Chen's print after 24 hours without news. PenguinSlicer does not know how it ended." | Look at the printer. |
| "The print failed at 3:12 pm." on the last-print card, "Last print failed Sat 3:12 pm (Alex Chen)." in the printer details, or "A print someone started on the printer's screen failed at 3:12 pm." | The ending of the last print. For 12 hours it is news, with a badge on the icon; after that the printer details still show it, in a grey line. |
| "The printer reports that its last print did not finish. PenguinSlicer does not know when it ended." | The printer said so itself, with no time. |

## Not connected

![The printer details: Not connected, the access code rejected](picture:printer-not-connected)

<!-- covers: cases connector_offline connector_needs_restart access_code_rejected connected_no_status connector_computer_moved other_device blocked_on_computer printer_not_accepting no_answer not_known -->

When PenguinSlicer cannot reach a printer, the [printer-status icon](glossary.md#printer-status-icon)
says Not connected, a screen reader hears "PenguinSlicer is not connected to Shop H2S.", and the Send
step says one of these:

- "Send is off until the printer is connected."
- "Send is off until the printer connector is online again."
- "Send is off until the printer connector is restarted on its computer."

They come with "Open the printer details to see what to do.", "Your sliced plate is kept until
4:15 pm." and "You can download the file now." Open the printer details to see which case it is.
Each case starts with one sentence and gives numbered steps, which end with how you know it
worked. The printer connector keeps trying by itself the whole time, and when the cause goes away
the printer comes back without you pressing anything.

The last step's line depends on where the cause is. When it is on the printer connector's computer
(the printer connector offline, needing a restart, or blocked by macOS), the line is "When it works,
the printer's status appears here within 1 minute." For the cases at the printer it is "When it
works, the printer's status appears here within 2 minutes." A rejected
[access code](glossary.md#access-code) and a different printer at the address say instead what a
line beside the value on the printer's screen in the
[configuration area](glossary.md#configuration-area) will show.

The printer details hold no field to type a value into. Wherever a step asks you to type a new
access code or IP address, it sends you to the printer's screen in the configuration area: open the
configuration area with the gear, choose **Printers**, then the printer, and press **Change** beside
the access code or the IP address. This is the one place to change either, whether you
have one printer or several.

PenguinSlicer tells these cases apart from what the printer connector can test on its network.

| First sentence in the printer details | The case, and what to do |
|---|---|
| The printer connector's name and is offline, as in Shop is offline. | PenguinSlicer has not heard from the printer connector for 2 minutes. Check that its computer is on, awake and online, and that the printer connector is running. Start it if it is not. See [Check that it is running](run-the-printer-connector.md#check-that-it-is-running). |
| "The printer connector Shop needs a restart to take PenguinSlicer's update." | The printer connector keeps its pairing and printers, but until it restarts PenguinSlicer cannot send to the printer or show its state. Restart it on its computer. |
| "Shop H2S rejected the access code." | The printer's access code changed. Read it on the printer's touchscreen (Settings, then LAN Only). Then, on Shop H2S's screen in the configuration area, press **Change** beside the access code, type it and press **Save**. A line beside the access code then says that Shop H2S accepted the new access code. |
| "PenguinSlicer connected to the printer, but the printer is not reporting what it is doing." | Check that LAN Only Mode and Developer Mode are on. Wait for a firmware update to finish. Otherwise turn the printer off and on. |
| "The computer running the printer connector changed networks." | Connect the computer to the printer's network, and turn off a VPN if it uses one. |
| "A different printer is at IP address 192.0.2.41." or "A different device is now at IP address 192.0.2.41." | The printer has a new IP address. The printer connector searches its network for the printer by its [serial number](glossary.md#serial-number) and follows it when found, saying "The printer's IP address changed from 192.0.2.40 to 192.0.2.41 at 2:15 pm. PenguinSlicer found the printer by its serial number and reconnected." If it does not find it, read the IP address on the printer's touchscreen. Then, on the printer's screen in the configuration area, press **Change** beside the IP address, type it and press **Save**. |
| "macOS is blocking the printer connector from the local network." | On the Mac, open System Settings, then Privacy & Security, then Local Network, and turn on the app that runs the printer connector. Then restart the printer connector. |
| "The printer is on the network at IP address 192.0.2.41, but PenguinSlicer cannot connect to it." or "A device responds at IP address 192.0.2.41, but PenguinSlicer cannot connect to it. It may be the printer or another device." | The printer may be updating, on a guest network kept apart, or have LAN Only Mode or Developer Mode off. Follow the steps. |
| "PenguinSlicer cannot connect to Shop H2S." with "Nothing responds at its IP address, 192.0.2.41." | Check that the printer is on and on the same Wi-Fi network as the computer, and that its IP address has not changed. |
| "PenguinSlicer cannot connect to Shop H2S." alone | PenguinSlicer cannot tell the cause. Follow the same steps. |

The sentences name your own printer and printer connector where the table shows Shop H2S and Shop.

A Prusa has these of its own. The other cases read as in the table above, but their steps name the
Prusa's own screen, and on an MK3S+ its Raspberry Pi. In the examples the printer is an MK3S+ named Bench MK3S. The
other models have no Raspberry Pi, and their steps name the printer alone. Its IP address, username and password are
changed on [its screen in the configuration area](printers-section.md#changing-a-prusas-ip-address-username-or-password).

| First sentence in the printer details | The case, and what to do |
|---|---|
| "PrusaLink answers, but the printer does not." | The Raspberry Pi is on and the printer does not answer it. "Check that the printer is on and that its cable to the Raspberry Pi is in place." |
| "PrusaLink answers, but it is not reporting what the printer is doing." | On an MK3S+, check the same two things. On the other models, "Look at the printer's own screen." |
| "PrusaLink rejected the username or the password." | Someone changed them in PrusaLink. Find the ones that open the PrusaLink page of the printer in a browser, or read them on the printer's own screen, under Settings, Network, PrusaLink, on every model but the MK3S+. Then change them in PenguinSlicer. |
| "What answers at the IP address of Bench MK3S is not PrusaLink." | Another device has that IP address now. Read the IP address on the printer's own screen and change it in PenguinSlicer. |
| "PrusaLink did not answer at the IP address of Bench MK3S." | Something is at that IP address, and PrusaLink does not answer there. Check that the printer and its Raspberry Pi are on; on the other models, also that PrusaLink is enabled on the printer's own screen. Then compare the IP address there with the one in PenguinSlicer. |
| "The device at the IP address of Bench MK3S has a different hardware address than before." | Another device may have that IP address now, or the Raspberry Pi was replaced. Compare the IP address on the printer's own screen with the one in PenguinSlicer. |
| "A different printer is at the IP address of Bench MK3S." | Another printer with PrusaLink has that IP address now. Change it the same way. If the printer is gone, or its main board was replaced, remove the printer and add the one you have. |
| "PenguinSlicer cannot connect to Shop H2S.", with your printer's name | Check that the printer and its Raspberry Pi are on. Then compare the IP address on the printer's own screen with the one in PenguinSlicer: the printer connector does not look for a Prusa at a new one. |
| "Shop cannot use a Prusa printer yet. Restart it on its computer: it then brings itself up to date." | The printer connector runs, but this version of it cannot use a Prusa, or not one of that model: then the text names the model. The text says whether a restart helps, or whether the version for that kind of computer is not out yet. Bambu Lab printers on it go on working. |

Under
**Troubleshooting details**, the printer details list what the printer connector tried, such as
each port it tested. A Prusa has no Troubleshooting details. A full walk through is in
[When something goes wrong](when-something-goes-wrong.md#troubleshooting-the-printer-connector).

Two more lines of the printer details concern the printer connector itself. "The printer connector
for Shop H2S is out of date." asks you to restart it so that it fetches its new code. "Pairing is
not finished. The printer connector has not connected yet. Check that it is still running." shows
until a newly paired printer connector reports for the first time.

## The configuration area

<!-- covers: codes front.configuration_changed front.configuration_save_unknown front.configuration_file_invalid delivery.connector_name_taken delivery.printer_name_taken delivery.name_invalid delivery.serial_invalid delivery.connector_unknown delivery.connector_offline delivery.nozzles_invalid delivery.values_no_answer delivery.too_many_printers delivery.too_many_connectors delivery.pairing_code_unknown delivery.printer_unknown delivery.connection_change_unavailable delivery.access_code_invalid delivery.address_invalid delivery.username_invalid delivery.password_invalid -->

### Saving and the History

| What you see | What it means and what to do |
|---|---|
| "Alex Chen saved a change at 4:32 pm, after you opened this screen." with "Save again to add your change to it, or Revert to see it." (amber) | Another user saved a change elsewhere first. Press **Save again** or **Revert**. See [When another user saved first](configuration-area.md#when-another-user-saved-first). |
| "Alex Chen changed PETG at 4:32 pm, after you opened this screen." with "Save again to replace that change with yours, or Revert to see it." (amber) | Another user changed the same thing first. |
| "Alex Chen removed Bambu Lab X1 Carbon at 4:32 pm, after you opened this screen." with "Your change is not saved. The button at the top goes back." or "Your change is not saved. Choose another section." | Another user removed what you were changing. |
| "Another change was saved after you opened this screen." | The same, when PenguinSlicer cannot say who. |
| "The configuration changed before this change was saved, so it was not saved." with "Reload the configuration and make the change again." | The same, on a page that cannot show who. |
| "Shop H2S has changes that are not saved.", "Leave Add a printer? What you typed is not kept." or "Leave Add a filament? What you ticked is not kept." | You are leaving a screen with changes you have not saved. Save them first, or leave and lose them. |
| "The saved configuration of Quillmont Makers cannot be used." with "PenguinSlicer uses its default until a change is saved here." (amber) | PenguinSlicer uses its [built-in default](glossary.md#built-in-default) until someone saves a change. See [A configuration that cannot be used](configuration-area.md#a-configuration-that-cannot-be-used). |
| "Alex Chen saved a change at 4:32 pm, after you opened the History." | The History you see is out of date. Look at it again before you put a save back. |
| "That earlier configuration is no longer kept." with "Choose a newer save from the History." | The History keeps 100 saves. |
| "penguinslicer-backup.json is not a PenguinSlicer configuration, so nothing was put back." or "penguinslicer-backup.json holds a value PenguinSlicer does not accept, so nothing was put back." with "Choose another file, or put back a save from the History." | The file chosen for **Put back from a file** was refused. |
| "PenguinSlicer could not read penguinslicer-backup.json, so nothing was put back." with "Choose the file again. If it still cannot be read, open PenguinSlicer in a browser tab and put the file back from there." | The browser could not open the file. |

### Printers and printer connectors

In these sentences, the configuration is the
[configuration shown](configuration-area.md#the-configuration-shown), or the one you are moving a
printer connector to.

| What you see | What it means and what to do |
|---|---|
| "The configuration already has a printer connector named Shop." or "The configuration already has a printer named Shop H2S." with "Choose another name." | Names are unique in a configuration. |
| "A name has 1 to 40 characters.", "A name cannot be empty." or "A name cannot hold that character." | Type a shorter name, a name, or the name without that character. |
| "A serial number has 8 to 32 letters and digits." with "Copy it again from the printer's screen." | Read the serial number again on the printer's touchscreen. |
| "No printer connector is showing that code right now." with "Check the code and try again in a moment." | The pairing code was mistyped or has run out. |
| "The configuration already has 20 printer connectors." with "Remove one before pairing another." | Remove a printer connector first. |
| "The printer connector Shop already serves 10 printers." with "Remove one before adding another." | Remove one of its printers first. |
| "The printer connector Shop is offline." with "Start it, then press Add printer again." | A printer can be added only while its printer connector runs. |
| "This printer connector is no longer in the configuration." or "This printer is no longer in the configuration." | Another user removed it, or moved it to another configuration. Look at the list of printers again. |
| "PenguinSlicer is being updated. Open this screen again in a minute." | Open the Printers section again in a minute. |
| "Shop H2S and Lab H2S are both Bambu Lab H2S printers with serial numbers ending 4F2A. If they are one printer, remove one of them." | One printer was added twice, under two printer connectors. |
| "Shop did not answer." with "Try again in a moment." | Asking the printer connector for a printer's values took too long. Press **Try again**. |
| "These cannot be shown while Shop is not connected." | The printer's IP address, access code and serial number are kept only by the printer connector, which is offline. |
| "Shop needs a restart to take PenguinSlicer's update. Restart it on its computer, then try again." | Restart the printer connector before you look at the values. |
| "A printer has at least one nozzle." or "A printer has at least one nozzle, each of a size and flow PenguinSlicer slices for." with "Look at the list of nozzles again." | Keep at least one nozzle in the list. |
| "Shop H2S already has a 0.4 mm standard nozzle." | That nozzle is in the list already. |
| "Shop H2S reports a 0.8 mm standard nozzle fitted now. It is not in this list." or "Shop H2S last reported a 0.8 mm standard nozzle. It is not in this list." | Add the nozzle the printer reports, so that you can slice for it. |
| "Shop H2S has not reported the nozzle fitted now. PenguinSlicer reads it when Shop reaches the printer." | The printer connector has not reached the printer yet. |
| "Sam Rivera's print on it keeps printing, but PenguinSlicer stops following it." | Shown when you remove a printer that is printing. The print goes on, but PenguinSlicer no longer shows it. |

When you change the access code or the IP address on the printer's screen in the configuration area,
the field reports the result:

| What you see | What it means and what to do |
|---|---|
| "That is not an access code." or "That is not an IP address." with "Read the access code on the printer's screen under Settings, then LAN Only, and enter it again." | Read the value again on the printer's touchscreen. |
| "Shop H2S rejected that access code. Read the access code on the printer's screen again and enter it." | The printer refused the access code you typed. |
| "PenguinSlicer cannot connect to Shop H2S right now. It will try the new access code as soon as the printer responds." | Nothing is needed from you. |
| "Shop is offline. PenguinSlicer will keep trying to send the new access code for 10 minutes. Start Shop on its computer to send it sooner." | Start the printer connector. |
| "Shop stayed offline, and the new access code was not sent. Start Shop on its computer. Then enter the access code again." | Start the printer connector, then type the access code again. |
| "Shop restarted before it could try the new access code. Enter the access code again." | Type the access code again. |
| "PenguinSlicer could not find a printer at 192.0.2.99." with "It is still using 192.0.2.41." and "Read the IP address on the printer's screen again and enter it." | Nothing answered at the address you typed. |
| "The printer at 192.0.2.99 has a different serial number, ending in 7C1D." | Another printer is at that address. Read the IP address on the touchscreen of the right printer. |
| "This printer connector is too old to take changes from this page. Restart it on its computer, then enter the change again." | Restart the printer connector so that it takes PenguinSlicer's update. |
| "Alex Chen entered a new access code at 4:32 pm, after yours. Yours was not sent." | Another user's change replaced yours. |
| "That is not a username PrusaLink can have." with "Type the username that opens the PrusaLink page of the printer." | Look for a character too many or too few. PrusaLink's usernames have at least 3 characters. |
| "That is not a password PrusaLink can have." with "Type the password that opens the PrusaLink page of the printer." | The same, for the password. |
| "PrusaLink rejected the username or the password. Type the ones that open the PrusaLink page of the printer." | PrusaLink refused what you typed, or it refused the old ones at the new IP address. |
| "What answered at 192.0.2.99 is not PrusaLink." | Another device has the IP address you typed. |

For a Prusa, the other lines read the same with username or password in place of access code.

### Add a printer

**Add printer** checks the printer before it is added. These are its results:

| What you see | What it means and what to do |
|---|---|
| "The printer rejected the access code." with "Check the access code on the printer's screen, then press Add printer again." | Read the access code again on the printer's touchscreen (Settings, then LAN Only). |
| "Nothing answered at that IP address within 15 seconds." with "Check the IP address on the printer's screen, and that the printer is on." | The printer is off, or the address is wrong. |
| "The printer at that IP address has another serial number." with "Check the serial number and the IP address on the printer's screen." | Another printer is at that address. |
| "The printer answered, but the printer connector could not connect to it." with "Check that LAN Only Mode and Developer Mode are on." | Turn both modes on, on the printer's touchscreen. |
| "The printer connector Shop already has this printer, as Shop H2S." | The printer is in the list already. |
| "The printer connector Shop did not finish adding Bench H2S within 10 minutes." with "Press Add printer again." | The printer connector did not report a result in time. Check that it is running, then try again. |
| "Alex Chen removed Bench H2S before it was added." with "Add it again to send to it." | Another user removed the printer while it was being added. |

And for a Prusa:

| What you see | What it means and what to do |
|---|---|
| "PrusaLink rejected the username or the password." with "Type the ones that open the PrusaLink page of the printer, then press Add printer again." | See where to find them on [an MK3S+](set-up-a-printer.md#a-prusa-mk3s) and on [the other models](set-up-a-printer.md#a-prusa-with-its-own-prusalink), where the second sentence is "Type the ones the printer's screen shows under Settings, Network, PrusaLink, then press Add printer again." |
| "Nothing answered at that IP address within 15 seconds." with "Check the IP address on the printer's screen, and that the printer and its Raspberry Pi are on." | The Raspberry Pi is off, or the address is wrong. On the other models the second sentence is "Check the IP address on the printer's screen, that the printer is on, and that PrusaLink is enabled there under Settings, Network, PrusaLink." |
| "What answered at that IP address is not PrusaLink." with "Check the IP address on the printer's screen." | Another device has that IP address. |
| "The printer at that IP address is not a Prusa MK3S+." with "Choose the right one under Model." | You chose MK3S+ under **Model**, and the printer is another Prusa. An older printer connector says this. |
| "PrusaLink answered, but it has not reached its printer." with "Check that the printer is on and that its cable to the Raspberry Pi is in place, then press Add printer again." | The Raspberry Pi is on and the printer does not answer it. |
| "PrusaLink answered, but it did not say which printer it is." with "Check that the printer has finished starting, then press Add printer again." | The same on a Prusa with its own PrusaLink. |
| "This PrusaLink is too old for PenguinSlicer." with "Update PrusaLink to version 0.7 or later, then press Add printer again." | Prusa's instructions for PrusaLink say how to update it. |
| "The printer connector Shop cannot add a Prusa printer yet." with "Restart it on its computer, then add the printer again.", or a line in place of the fields such as "Shop cannot add a Prusa printer yet. Restart it on its computer: it then brings itself up to date." | The printer connector is a version that cannot use a Prusa, or not one of the model it names. [When the printer connector cannot add a Prusa](printers-section.md#when-the-printer-connector-cannot-add-a-prusa) gives every form of the message. |

See [Add a printer](printers-section.md#add-a-printer) for the whole task.

### Filaments and profiles

| What you see | What it means and what to do |
|---|---|
| "PenguinSlicer can no longer slice with this filament. Add another filament and remove this one." (amber) | The filament has left PenguinSlicer's catalog. |
| "No longer offered. It still slices." | The catalog no longer offers the filament to add, but it still slices. |
| "Standard nozzle values on a High Flow nozzle." | The catalog has no High Flow form of that filament, so its standard values are used. |
| "Another filament is already named orange petg." | Choose another name. |
| "The configuration needs at least one filament." or "PETG needs at least one profile." | You cannot remove the last filament, or a filament's last profile. |
| "The configuration holds at most 20 filaments." | Remove a filament before you add another. |
| "What it is for has 1 to 120 characters." | Type a shorter description, or one at all. |
| "pressure_advance 0.02 (filament): a setting PenguinSlicer no longer has." with "pressure_advance is dropped when you save." | The setting is dropped when you save the profile. |
| "Nozzle temperature 400 °C: a value PenguinSlicer no longer takes." | Change the value before you save the profile. |
| "270 °C is outside the 230 to 260 °C that Generic PETG recommends." | A caution only. |

### For download

| What you see | What it means and what to do |
|---|---|
| "PenguinSlicer can no longer slice for this printer type. Remove it and add another." (amber) | The printer type has left PenguinSlicer's catalog. |
| "Bambu Lab X1 Carbon is already under For download." | That printer type is in the list already. |
| "For download already holds every printer type PenguinSlicer offers." | There is nothing left to add. |

## Signing in and Onshape

<!-- covers: codes front.not_signed_in front.sign_in_refused front.sign_in_failed front.sign_in_limited front.onshape_unreachable front.sign_in_renewing front.group_not_allowed -->

A failed sign-in shows "PenguinSlicer could not sign you in with Onshape." with the reason, then
"Your parts, layout and settings are kept in this browser." and **Sign in with Onshape**. In these
sentences, your CAD program means Onshape.

| What you see | What it means and what to do |
|---|---|
| "You are not signed in to PenguinSlicer in this browser." with "Sign in again; your parts, layout and settings are kept in this browser." | Your sign-in ran out, or you signed out in another tab. |
| "You did not allow PenguinSlicer to read your account in your CAD program. It reads your name, the companies and classrooms you belong to, and your documents, and it never changes anything there." with "Sign in again, and allow PenguinSlicer when you are asked." | You declined on Onshape's page. |
| "Your sign-in could not be finished." with "Sign in again." | The way to Onshape and back did not complete. |
| "Too many sign-ins failed in the last minute." with "Wait a minute, then sign in again." | Wait a minute. |
| "Your CAD program did not answer when PenguinSlicer asked who you are." with "Wait a moment, then sign in again." | Onshape was slow or down. |
| "Onshape asked PenguinSlicer to wait." with "Sign in again after 3:45 pm." | Onshape limits how fast PenguinSlicer may ask it. Signing in works again from the time shown, in your time zone. |
| "Your sign-in is being renewed." with "It is tried again by itself in a moment." | Nothing is needed from you. |
| "That configuration is not one of yours." with "Reload the page, then try again." | You may have left its Onshape group. Once reloaded, the page shows the printers you can use now. |
| "Your browser blocked the sign-in window." with "Allow pop-ups for Onshape in your browser and press Connect again." | Inside Onshape, **Connect** opens a small window, which the browser stopped. |
| "PenguinSlicer did not answer." with "Wait a moment, then press Connect again." | After the small window closed, PenguinSlicer could not say who signed in. |
| "Your browser keeps this panel signed out." with "Press Connect again, and press Allow if your browser asks." | Some browsers let a panel inside Onshape use your sign-in only when you allow it. See [Connect in Safari, Firefox and Brave](signing-in.md#connect-in-safari-firefox-and-brave). |
| "Your browser does not let PenguinSlicer sign in inside Onshape." with "Open PenguinSlicer in its own tab and upload your parts there. Or allow cookies from other sites for Onshape in your browser's settings, then open this panel again." | The browser refused. The link under the message opens the tab. |
| "You are not signed in to PenguinSlicer." with "Press Connect again." | Your sign-in ran out, or the browser took its permission back. |
| "PenguinSlicer does not work in this browser. Use a current version of Chrome, Edge, Firefox, Safari or Brave." | The browser is Internet Explorer or too old. See [Browsers](signing-in.md#browsers). |

## When Claude prints for you

<!-- covers: codes claude.not_found claude.not_let_in claude.open_penguinslicer claude.busy claude.took_too_long claude.engine_stopped claude.plate_changed claude.no_upload claude.part_too_heavy claude.bad_input claude.ambiguous_name claude.no_such_name claude.choose_source claude.design_unreadable claude.design_too_large claude.design_empty claude.units_needed claude.slice_not_current claude.cannot_print_now claude.print_not_there claude.print_cannot_stop claude.print_not_followed claude.person_answers_warning claude.not_connected claude.bad_code claude.too_many_codes claude.connected_to_another -->

If you have connected [Claude](claude.md), PenguinSlicer gives its messages to Claude, and Claude tells you
in its own words. It gets the same ones you would see in the panel, and these besides. Claude sorts out most of
them by itself.

| What Claude tells you | What it means and what to do |
|---|---|
| You are not let in | Claude can be used only by the people PenguinSlicer has let in, and your account is not among them, or no longer. |
| It is not connected | Nobody has given this Claude a code, or you pressed **End**. Press **Show a connection code** on the Claude screen and give Claude the code. |
| The code is not good | It was mistyped, used already, older than 15 minutes, or replaced by a newer one. Show a new one and give it to Claude. |
| Too many codes were tried | Wait a few minutes, then give Claude a new code. |
| It is connected to somebody else | That person presses **End** on their own Claude screen. Then give Claude a new code of yours. |
| Open PenguinSlicer | Open PenguinSlicer once, so that it asks Onshape again which Onshape groups you belong to. Then Claude can go on. |
| The design did not arrive | Claude may not be allowed to reach PenguinSlicer's website yet. See [Let Claude send its designs](claude.md#let-claude-send-its-designs). If it is allowed, ask Claude to send the design again: an address for a file is good for 30 minutes and for one file. |
| The design cannot be read, is empty, or is too large | Ask Claude for a 3MF file of at most 7.5 MB. |
| The units of the design are needed | An STL file does not say them. Tell Claude whether it is in millimeters or inches. |
| A part is too heavy to work on | Its shape has so much detail that PenguinSlicer stopped. Ask for a simpler one. |
| Several printers, filaments or profiles have that name, or none has | Tell Claude which one you mean. |
| No filament to print with was chosen | The printer reports the material the parts were sliced for in none of its slots. Load the filament and tell Claude, say which slot does hold it, or have Claude slice for a filament that is loaded. |
| The parts changed since they were sliced, or changed while Claude worked on them | Claude slices again, or looks again at what there is now. |
| The printer cannot print now | The reason is the one the Send step shows. If it is the nozzle, change it and tell Claude, or have Claude slice for the nozzle on the printer. See [The Send step and a print](errors.md#the-send-step-and-a-print). |
| The print is not on the printer now, cannot be stopped from PenguinSlicer, or is not followed | It ended, or was started at the printer. Look at the printer's screen. |
| Only a person can choose Ignore and continue | The printer waits on a warning. Go and look at it, then answer in PenguinSlicer or on the printer's screen. |
| PenguinSlicer is busy, took too long or stopped in the middle | Ask Claude to try again. If it was starting a print, have it look first whether the print has started. |
| Something is not there, or Claude asked in a way PenguinSlicer does not take | Claude's work is kept for 7 days and a sliced file for 2 hours. Ask Claude to look at what there is, or to begin again. |

## The printer connector's window

<!-- covers: codes delivery.check_unreachable delivery.check_system_in_the_way delivery.check_secure_connection delivery.check_access_code delivery.check_no_message delivery.check_file_port -->

The printer connector's window, on its computer, shows its
[connection check](glossary.md#connection-check) when you run `status`. The check
stops at the first step that fails and says what it found in one line; PenguinSlicer's screens never
show these lines. The words in brackets in each line are the detail of what failed.

| The step that failed | Its line, and what to do |
|---|---|
| reach the printer's two ports | `"This computer cannot reach the printer at that address: the printer is off, the address is wrong or has changed, or this computer is on a network other than the printer's (…)."` Check each. If the IP address changed, change it on the printer's screen in the configuration area. |
| nothing on this computer in the way | On a Mac: `"macOS is keeping the printer connector from reaching the printer."` Allow the terminal app under Local Network in System Settings, and start the printer connector from a new window. |
| the secure connection | `"The device at that address is not the printer with that serial number: …."` Check the serial number on the printer's touchscreen, under Settings, then Device and Serial Number. Any other failure reads `"The secure connection to the printer failed: …."`: turn the printer off and on, then run the check again. |
| the login | "The printer refused the access code. Read the access code on the printer's touchscreen. Then, in PenguinSlicer, open the printer's screen in the configuration area, press Change beside Access code and type it there." On an H2S the access code is under Settings, then LAN Only. Press **Save** once it is typed. Another failure here reads `"The printer did not complete the login (…)."` with `"Run .\penguinslicer-connector.exe status again; if it goes on, turn the printer off and on."` |
| the first printer message | `"The printer accepted the access code and sent nothing under this serial number: …"`. Check the serial number, then that LAN Only Mode and Developer Mode are on. |
| the file port | `"The printer's file port refused the same login: a send would fail at the upload (…)."` Check Developer Mode, and turn the printer off and on. |

[The printer connector](printer-connector.md#the-connection-check) gives every other line its
window shows.

## Warnings in amber

<!-- covers: codes delivery.signed_commands_possible -->
<!-- covers: standings seen believed slicing_only two_nozzles not_in_catalog model_not_known -->

An amber message does not stop you, but says something you should know. Each amber message is
listed under the place where it shows, with that place's other messages: a part with holes in its
surface under [Adding parts](errors.md#adding-parts), a profile's value past the printer's limit
under [The Settings step and advanced settings](errors.md#the-settings-step-and-advanced-settings),
an instance waiting beside the plate under [The Layout step](errors.md#the-layout-step), a busy
slicer under [Waiting and expired slices](errors.md#waiting-and-expired-slices), the Send step's
lines under [Choosing a printer and its nozzle](errors.md#choosing-a-printer-and-its-nozzle), a
print that has gone quiet under [How a print ended](errors.md#how-a-print-ended), and a save that
met another user's under [Saving and the History](errors.md#saving-and-the-history). This section
holds two amber messages about the printer itself, a notification that can show on any step, and
then the lines about printer models.

| What you see | Where | What it means |
|---|---|---|
| "The printer's screen shows a message for a person." with "Do what the printer's screen asks before you send a print." | Printer details, Send step | The printer is free but waiting for someone, such as after a failed print. Send stays on, but clear the printer's touchscreen first. |
| "Shop P1S may not take commands from PenguinSlicer." with "If the print does not start, check that LAN Only Mode and Developer Mode are on." | Send step | The printer's report suggests it may want signed commands, which PenguinSlicer cannot send. See [What PenguinSlicer needs](printer-models.md#what-penguinslicer-needs). |
| "Generic PETG is no longer in the configuration." with "The parts now use PLA · Standard." | A notification | Another user removed the filament you had chosen. |

### Which models PenguinSlicer sends to

PenguinSlicer decides by a printer's model whether it sends to the printer, and what it says about
it:

| What you see | Models | Can PenguinSlicer send to it? |
|---|---|---|
| Nothing extra | The H2S | Yes |
| "Watch the printer's own screen during the first prints." | The X1, P1 and A1 families, and every Prusa | Yes. Watch the first prints. See [First prints on a new model](printer-models.md#first-prints-on-a-new-model). |
| "PenguinSlicer cannot send to a Bambu Lab P2S yet. To slice for it, add a Bambu Lab P2S under For download." | The P2S | No. Slice for it under For download and download the file. |
| "PenguinSlicer cannot slice for or send to a printer with two nozzles yet." | The H2D, H2D Pro and X2D | No |
| "PenguinSlicer cannot slice for a Bambu Lab H2C." or "PenguinSlicer does not slice for a Bambu Lab H2C yet." | The H2C, the A2L and newer models | No |
| "Shop H2S has not told PenguinSlicer which Bambu Lab model it is." or "PenguinSlicer cannot tell which Bambu Lab model Shop H2S is." | A printer that has not answered | No, until the printer answers |

A nozzle PenguinSlicer does not slice for says so the same way, as in "PenguinSlicer does not slice
for a Bambu Lab A1 mini with a 0.2 mm High Flow nozzle yet." See
[Which models PenguinSlicer sends to](printer-models.md#which-models-penguinslicer-sends-to).

## Something went wrong inside PenguinSlicer

<!-- covers: service-codes -->

Some failures are PenguinSlicer's own: something broke on its server, in its slicer or in the page,
and nothing you change can fix it. All of them show the same two sentences:

"Something went wrong inside PenguinSlicer." and "Tell PenguinSlicer developers what you were doing
when it happened."

There is no error code to copy, because PenguinSlicer's log keeps what is needed to tell one failure
from another. [Reporting a problem](when-something-goes-wrong.md#reporting-a-problem) says what to send and to
whom. Where trying again can help, the screen offers it: **Slice again** on the Preview step, or a
quiet retry by the page. Where it cannot, there is no button. A failure of this kind never has
Details. Your parts, layout and settings are kept, and reloading the page keeps them too.

"PenguinSlicer stopped something that was repeating." with "Reload the page to go on. Your plate is
kept." means the page stopped a request it was sending again and again, so that it does no harm.
Reload the page.

## The line under the step tabs

The [line under the step tabs](glossary.md#line-under-the-step-tabs) can show on any step. Its
messages are these:

| What you see | What it means and what to do |
|---|---|
| A step's name, the word first and the reason, as in Layout first: 23 instances are closer than 12 mm with supports on. | A later step's tab will not open until the step named is fixed. The reason is that step's own message, listed under its place on this page. |
| "The server is being slow. Your browser is retrying in 8 s." in amber, with **Try now** and **Stop** when the wait is longer than 15 seconds | PenguinSlicer's server has not answered for 20 seconds. Nothing is needed from you: the page tries again by itself, waiting from 1 second up to a minute between tries. |
| "Onshape asked PenguinSlicer to wait. PenguinSlicer asks again in 12 s.", or "PenguinSlicer asks again by itself at 3:45 pm.", in amber | Onshape said how long to wait. Nothing is needed from you: PenguinSlicer asks again then. |
| "The server could not be reached." in red, with **Try again** | The page tried for 5 minutes, or you pressed **Stop**. Check your own network, then press **Try again**. Your parts, layout and settings are kept in the browser. |

Neither server message is a failure inside PenguinSlicer: most are a restart of its server while
it is updated, over within seconds. [The line under the step tabs](when-something-goes-wrong.md#the-line-under-the-step-tabs)
says more.
