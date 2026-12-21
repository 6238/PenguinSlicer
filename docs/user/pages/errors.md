# Errors and warnings

This page lists every message PenguinSlicer can show you about a problem, grouped by where you see
it. Find the place on the screen, then the message. Each entry says what the message means, what
PenguinSlicer already does about it by itself, and what you can do.

Two things help when you read a message:

- A message has two parts: what happened, then what to do. The second part is the one to act on.
  Names in a message, such as a printer's or a part's, are your own, so they differ from the
  examples here.
- The colour tells you how serious it is. Red holds you on the step until it is fixed. Amber is a
  caution: you can go on, but read it. Grey informs. Green says something was done. For how
  PenguinSlicer handles problems in general, read
  [When something goes wrong](when-something-goes-wrong.md).

Words used on this page:

- An [Onshape group](glossary.md#onshape-group) is the Onshape company or classroom whose users
  share one PenguinSlicer configuration and its printers.
- The [printer connector](glossary.md#printer-connector) is the small program, on a computer on
  the same network as your printers, that passes prints from PenguinSlicer to them. Its own window
  shows messages too; they are listed below.
- The [configuration area](glossary.md#configuration-area) is the view behind the gear at the top
  of the panel, where printers, filaments and profiles are edited.
- The [printer-status icon](glossary.md#printer-status-icon) is the word at the top right of the
  panel, such as Free; it opens the [printer details](glossary.md#printer-details).
- A printer's [access code](glossary.md#access-code) and [serial number](glossary.md#serial-number)
  are shown on its own screen. [LAN Only Mode](glossary.md#lan-only-mode) and
  [Developer Mode](glossary.md#developer-mode) are two switches there that PenguinSlicer needs on.
- A [printer type](glossary.md#printer-type) is a printer model with one nozzle size and
  [nozzle flow](glossary.md#nozzle-flow): standard or [High Flow](glossary.md#high-flow).
- A [sliced file](glossary.md#sliced-file) is the result of a slice, the file the printer prints.
- A [filament source](glossary.md#filament-source) is the external spool or an AMS slot a print
  feeds from.
- [Advanced settings](glossary.md#advanced-settings) is the view listing every setting you can
  change, and the [built-in default](glossary.md#built-in-default) is the configuration
  PenguinSlicer ships.

## Adding parts

<!-- covers: codes wizard.file_unreadable wizard.part_not_drawable wizard.part_over_size wizard.too_many_parts wizard.too_many_instances slice.part_unreadable slice.part_not_binary slice.part_too_small slice.part_no_volume slice.part_too_detailed slice.part_missing front.too_many_requests onshape.export_failed onshape.not_a_solid onshape.standard_content onshape.part_too_detailed onshape.document_not_readable onshape.pick_unreadable onshape.path_not_followed onshape.unreachable onshape.asked_too_often onshape.took_too_long -->

These show on the Parts step, as a notification that names the part, while the other parts stay
as they were. While the list holds other parts, PenguinSlicer adds "Your other parts are fine." A
part that is refused is not added; nothing else changes.

### A file you chose or dropped

| What you see | What it means and what to do |
|---|---|
| "bracket.stl could not be read, so it was not added." with "Check that the file is still there, then add it again." | Your browser could not read the file: it was moved, deleted or locked after you chose it. Add it again. |
| "bracket.stl is 7.6 MB. PenguinSlicer takes parts up to 7.5 MB, so it was not added." with "Export it again from your CAD program at a coarser resolution." | The file is over the size limit. Nothing was sent. A coarser export is almost always enough for printing. |
| PenguinSlicer could not read the part's shape and did not add it, and asks you to export it again as a binary STL. | The file is not a binary STL that PenguinSlicer can read, it has no volume (flat, a line), or it is over the part's limits. Export it again from your CAD program as a binary STL. |
| "Up to 25 different parts can be printed together, so bracket was not added." with "Remove a part to make room, or print it later." | You reached the limit of different parts. See [Limits and figures](limits.md). |
| "160 instances are too many to print together." with "Up to 150 can be printed together. Lower some quantities and print the rest later." | You raised quantities past the limit. Next is held on the Parts step until you lower them. |

When PenguinSlicer's server checks a part, it can refuse it too. The notification then gives the
server's words and one of these remedies:

| The remedy you see | What it means |
|---|---|
| "Export the part again and send a new slice." | The file could not be read as a part. |
| "Export the part again as a binary STL and send a new slice." | The file is a text STL, not a binary one. |
| "Check the part's units and size, then slice again." | The part is too small to print, often because millimetres were read as inches or the other way round. Check the units switch above the upload area. |
| "Make the part a closed solid in CAD, export it again and send a new slice." | The part has no inside: it is a surface, not a solid. |
| "Export the part again at a coarser resolution, or simplify it, and slice again." | "This part is too detailed to print here: it is larger than 7.5 MB." |

A file read in inches and refused as too large adds a reminder such as "STL files are being read in
inches."

When the server is busy and asks the page to slow down, you may see "This browser sent parts or
plates faster than the server takes them." with "Your work is kept; it is sent again by itself in a
moment." Nothing to do: the page sends the parts again by itself.

Your parts are kept for you: if the server says it no longer has some of them when you slice,
PenguinSlicer sends them again by itself and shows nothing.

### A click in Onshape

In Onshape's right panel you add a part by clicking it. Onshape's answers come through PenguinSlicer's
server, and these are the refusals. A sentence names the part when PenguinSlicer found its name.

| What you see | What it means and what to do |
|---|---|
| "bracket is not a solid part, so it was not added." with "Only a solid part can be printed. Click a solid part in Onshape." | You clicked a surface, a sketch or something else that is not a solid. |
| "bolt is from Onshape's standard content, so it was not added." with "Parts from Onshape's standard content cannot be added. Click a part of your own." | Standard hardware such as screws cannot be exported. Print your own parts; buy the hardware. |
| "Onshape could not export bracket, so it was not added." with "Check in Onshape that it is one closed solid, not a surface and not several bodies, and that its Part Studio rebuilds with no red features." | Onshape itself failed to make the STL. Mend the part in Onshape, then click it again. |
| "bracket is too detailed to print here: it is larger than 7.5 MB, so it was not added." with "Simplify the part in Onshape, then click it again." | The export is over the size limit. |
| "Onshape did not let PenguinSlicer read this document." with "Check that the document is shared with you in Onshape, then click the part again." | Your Onshape account cannot read the document the part is in. |
| "PenguinSlicer could not tell which part was clicked in Onshape." with "Click the part again." | The click did not name a part PenguinSlicer could read. If it keeps happening, the log shows PenguinSlicer developers what came in. |
| "PenguinSlicer cannot yet read this kind of part in an assembly." with "Open the part's own Part Studio in Onshape and click the part there." | Clicking in the assembly again will not help; click the part in its Part Studio. |
| "Onshape did not answer while exporting bracket." with "Wait a moment, then click the part again." | Onshape was slow or unreachable. PenguinSlicer already tried again quietly before showing this. |
| "Onshape asked PenguinSlicer to wait before it exports more parts." with "The part is asked for again by itself in a moment." | Onshape limits how fast parts are exported. Nothing to do. |
| "Onshape took too long to export bracket, so it was not added." with "Click the part again." | A large or slow part. Click it again; PenguinSlicer does not repeat this by itself. |

While Onshape is still preparing a part, PenguinSlicer asks again by itself and shows nothing.

## The Layout step

The Layout step checks every instance as you move it. Its messages are PenguinSlicer's own, worked
out in your browser, so they come at once and need no server. The status line at the top says
whether everything fits, as in "✓ All 4 instances fit the plate." or "2 instances do not fit on the
plate." Under the view, red messages list what to fix before Next, headed for example "Fix these 2
before Next:".

| What you see | What it means and what to do |
|---|---|
| "bracket #1 and bracket #2 are 3.1 mm apart; instances need 12 mm between them with supports on." with "Drag one away, or press Arrange." | Instances too close. The gap is 12 mm with supports on, which every built-in profile has, and 5 mm with them off. |
| "5 instances are closer than 12 mm with supports on." with "Press Arrange, or drag them apart." | The same, for several instances. |
| "bracket #1 is not fully on the plate: it crosses the left and back edges." with "Drag it inward, or press Arrange." | An instance hangs over the edge. |
| An instance longer or wider than the printer's plate as it is turned, with Turn it to fit when a turn helps, else "Lay it down another way." | The part does not fit at this angle. |
| "bracket #1 stands 270.0 mm tall; the printer prints up to 256 mm." with "Lay it down another way, or press Auto-orient." | Too tall for the printer. |
| "bracket #3 waits beside the plate: no spot on the plate is free for it." with "Press Arrange to make room, or lower some quantities and print the rest later." | There is no room for it. |
| "Arrange placed 10 of 12 instances; 2 instances do not fit and wait beside the plate." | Arrange could not fit everything. Lower quantities, or lay parts another way. |

After you lay an instance on a face, others it now overlaps are moved: "bracket #2 no longer fitted
where it stood, so it was moved to the nearest free spot." See
[The Layout step](layout-step.md#placement-rules) for every rule.

## A slice that fails

![A slice that failed, with the button that fixes it and Details](picture:preview-failure)

<!-- covers: codes slice.too_many_instances slice.too_many_parts slice.unknown_printer slice.profiles_not_offered slice.bad_overrides slice.bad_filament_overrides slice.unknown_filament slice.setting_past_printer_limit slice.part_too_large slice.placement_off_plate slice.placement_too_tall slice.placement_too_close slice.busy slice.stopping slice.timeout slice.out_of_memory slice.orca_too_close slice.crosses_edge slice.empty_layers slice.empty_layers_with_supports slice.no_layers slice.print_empty slice.nothing_on_plate slice.rests_on_an_edge slice.left_off_plate slice.orca_failed slice.output_too_large front.slice_unknown front.sliced_file_expired front.sliced_file_too_large front.too_many_streams wizard.plate_not_ready wizard.setting_refused wizard.preview_not_drawable -->

These show on the Preview step, where the slice runs. A failed slice shows what went wrong and what
to change, with a button that takes you to the step that fixes it: **Back to Layout**,
**Back to Settings** or **Back to Parts**. Where slicing again could help it also offers
**Slice again**, and for a gap with nothing under it **Turn on Supports and slice again**. Your
parts, layout and settings stay as they were.

The first part of each message is Orca Slicer's verdict in PenguinSlicer's words, naming the part or
instance. The remedy, quoted below, says what to change.

### The layout

| The remedy you see | What it means | Button |
|---|---|---|
| "Move the instance fully onto the plate, or press Arrange, and slice again." | An instance crosses the edge of the printer's plate. | Back to Layout |
| "Move every instance fully onto the plate, or press Arrange, and slice again." | Orca Slicer left an instance off the plate. | Back to Layout |
| "Move the instances onto the plate, or press Arrange, and slice again." | Nothing was on the plate to print. | Back to Layout |
| "Lay the part on another face so it is lower, and slice again." | An instance is taller than the printer takes. | Back to Layout |
| Instances too close, with the distance they need | Two instances are closer than Orca Slicer allows. | Back to Layout |
| "Lay the part on one of its own flat faces, or turn on supports with a raft, and slice again." | The part rests on an edge or a point, not a face, so its first layer would not hold. Slicing it again unchanged fails the same way, so there is no Slice again. | Back to Layout |
| "Check the part's units, or split the part in CAD so each piece fits, and slice again." | A part is larger than the printer in every direction. | Back to Layout |
| "Lower some quantities and print the rest later." | Too many instances for one slice (more than 150). | Back to Layout |
| "Use fewer different parts and print the rest later." | Too many different parts (more than 25). | Back to Layout |

### The part

| The remedy you see | What it means | Button |
|---|---|---|
| "Turn Supports on, or repair the part in CAD so it has no gap, and slice again." | Part of the model hangs in the air with nothing under it at some height. Under **Details**, Orca Slicer's own sentence, marked as Orca Slicer's, gives the heights between which the layers are empty. | Turn on Supports and slice again, Back to Layout |
| "Repair the part in CAD so it has no gap or loose surfaces, export it again and slice again." | The same gap, with supports already on: the model itself has a gap or loose surfaces. | Back to Parts |
| "Repair the part in CAD so it is a closed solid, check its size and thickness, export it again and slice again." | Orca Slicer found no layers to print. | Back to Parts |
| "Check the part's size and units, make thin features thicker than the nozzle, and slice again." | The slice came out empty: features are thinner than the nozzle can print. | Back to Parts |
| "Try another orientation or other print settings, and slice again." | Orca Slicer refused the slice for another reason. | Slice again, Back to Layout |

### The settings

| What you see | What it means | Button |
|---|---|---|
| "Choose a printer from the list, and slice again." | The printer type is not one PenguinSlicer slices for. | Back to Settings |
| "Choose a filament and print settings from the lists and slice again." | The filament or profile is not offered any more. | Back to Settings |
| "The setting Brim width cannot be changed here." with "Change that setting to a value it takes, or back to the profile's, and slice again." | A setting you changed is not one PenguinSlicer passes to Orca Slicer, or its value does not fit. | Back to Settings |
| "PenguinSlicer does not have the filament Generic ABS for this printer." with "Choose a filament from the list." | The filament has no profile on this printer type. | Back to Settings |
| "Nozzle temperature must be at most 300 on a Bambu Lab A1 with a 0.4 mm nozzle, not 320." with "Change that setting, or choose another printer." | A profile's change is past what that printer can take. | Back to Settings |
| "This plate cannot be sliced: its filament or profile is not one the configuration offers." with "Choose the filament and the profile on the Settings step, and slice again." | Someone removed the filament or profile from the configuration. Nothing was sent. | |
| "Strong holds pressure_advance, a setting PenguinSlicer no longer has." with "Choose another profile, or drop the setting on Strong's screen in the configuration." | A profile your Onshape group made holds a change PenguinSlicer can no longer pass on. See [Filaments and profiles](filaments-section.md#a-setting-penguinslicer-no-longer-has). Nothing was sent. | |

A value typed in advanced settings that does not fit is refused where you type it, before anything
is sent: the row says what is wrong, such as "Nozzle temperature must be at most 350, not 2400.",
and keeps the value it had. See [Advanced settings](advanced-settings.md#a-value-the-printer-cannot-take).

### The H2S's 0.8 mm nozzle

Every built-in profile fails at the Preview step on the Bambu Lab H2S
with a 0.8 mm nozzle, because Orca Slicer refuses their supports on that nozzle. The failure reads
as a slice that Orca Slicer refused. Choose another nozzle on the Settings step, or a profile with
supports off. See [Printer models and nozzles](printer-models.md#the-h2ss-08-mm-nozzle).

### Size and time

| What you see | What it means | Button |
|---|---|---|
| "This plate is too large to slice." with "Remove some instances or the largest part and print them later." | The slice needed more than the slicer can give one job. The same parts fail the same way, so there is no Slice again. | Back to Parts |
| "This plate's sliced file would be larger than 50 MB." with "Remove some instances, print them later, and slice again." | The result is over the size limit. | Back to Parts |
| "Try again, or slice fewer instances at once." | The slice ran past its time limit. | Slice again, Back to Parts |

### Waiting and expired slices

| What you see | What it means and what to do |
|---|---|
| "The slicer is busy with other plates." with "Wait a minute and slice again." (amber) | The slicer's queue is full. PenguinSlicer does not slice again by itself; press **Slice again** in a minute. |
| "The slicer is restarting; your plate will start when it is back." | A new version of PenguinSlicer is being deployed. Your slice is sent again by itself, for up to 5 minutes. Nothing to do. |
| "This slice began again from the start." | The slicer lost the slice and PenguinSlicer started it again by itself. |
| "This plate's slice has expired." with "A sliced plate is kept for two hours after it is sliced or after its last print ends. Slice it again to print it; your parts, layout and settings are unchanged." | Two hours passed. Press **Slice again**. |
| "PenguinSlicer has no record of this slice." with "Slice the plate again." | The slice is gone from the server. Slice again. |
| "You are following more slices and prints at once than the server allows: four." with "Close another tab that is slicing or printing, or wait for one of them to finish." | Too many tabs at once. |
| This browser cannot draw the layer preview, because its 3D drawing is turned off or missing. | Turn on hardware acceleration in the browser's settings, or use a current Chrome. The sliced file is fine and can still be downloaded on the Send step. |

## The Send step and a print

<!-- covers: codes front.delivery_unknown delivery.not_paired delivery.connector_never_reported delivery.no_printer_status delivery.connector_silent delivery.printer_busy delivery.printer_paused delivery.printer_unreachable delivery.printer_state_unrecognised delivery.job_in_flight delivery.nozzle_mismatch delivery.filament_source_gone delivery.filament_source_empty delivery.filament_source_unnamable delivery.rate_limited delivery.printer_not_named delivery.model_cannot_be_sent_to delivery.plate_for_another_model delivery.storage_card_missing delivery.storage_card_problem delivery.printer_was_removed delivery.connector_needs_restart delivery.cancel_too_late delivery.start_being_sent delivery.start_not_shown_yet delivery.already_finished delivery.not_started delivery.still_reporting delivery.nothing_printing delivery.print_stop_unavailable delivery.print_stop_lapsed delivery.printer_did_not_stop delivery.printer_refused_stop delivery.stop_after_removal delivery.start_without_instance delivery.job_not_picked_up delivery.job_not_confirmed delivery.cancelled delivery.printer_unreachable_at_start delivery.printer_busy_at_start delivery.printer_state_unrecognised_at_start delivery.earlier_start_unsettled delivery.start_not_recorded delivery.printer_error_at_start delivery.filament_source_empty_at_start delivery.download_failed delivery.download_corrupt delivery.upload_failed delivery.start_refused delivery.start_timeout delivery.start_other_file delivery.start_refused_unverified delivery.job_failed delivery.printer_removed delivery.print_failed delivery.print_ended_while_waiting delivery.print_vanished delivery.outcome_unknown -->

These show on the Send step when you press Send, and on the print card while a print goes. A print
that ended shows how it ended where the last-print note stands, with the same sentences.

### Send refused at once

Nothing was sent; your sliced file stays ready, and Download still works.

| What you see | What it means and what to do |
|---|---|
| "No printer is paired with this Onshape group yet." | Add a printer first: see [Set up a printer](set-up-a-printer.md). |
| "The printer connector has not connected to PenguinSlicer yet." with "Check that the printer connector is running and that its computer is on and online." | It was paired but has not run since. Start it. |
| "The printer has not reported its status yet." with "Wait a moment, then send the print again." | The printer connector is running but has no report from the printer yet. |
| The printer connector has been offline for some minutes, with "Check that the computer running the printer connector is on and online, then send the print again." | See [Not connected](errors.md#not-connected). |
| The printer is busy printing another file, with "Wait for that print to finish, then send this one." | PenguinSlicer does not queue prints. Send comes back when the printer is free. |
| The printer has a paused print waiting for someone, with "Ask someone at the printer to resume or cancel the paused print, then send this one." | Clear the printer first. |
| "Cannot reach the printer. The printer connector is running, but the printer is not responding to it." with "Check that the printer is on and connected to the same network as the computer running the printer connector, then send the print again." | The printer is off or off the network. |
| "PenguinSlicer does not recognise the status the printer is reporting. It cannot tell whether the printer is free." with "Look at the printer's screen, then send the print again in a moment." | PenguinSlicer will not send to a printer it cannot read as free. |
| "Another print is already on its way to the printer." with "Wait until that print has started, then send this one." | Someone sent a print a moment ago. |
| The parts were sliced for one nozzle and the printer reports another, with a step to fit the right nozzle. | The Send step's nozzle line also says so before you press Send. Fit the nozzle, or slice for the one fitted. |
| "The printer no longer reports the filament source chosen to print from." with "Choose a filament source again, then send the print." | The AMS slot you chose under Print from is gone. |
| "The slot chosen to print from holds no spool." with "Load a spool into that slot or choose another filament source, then send the print again." | |
| "The printer connector cannot start a print from the filament source chosen." with "Choose another filament source, then send the print again." | An older printer connector, or a unit it cannot name. |
| "Too many questions reached PenguinSlicer in a short time." with "Wait a minute, then try again." | Send stays off for up to a minute. |
| "This Onshape group has several printers, and this page did not say which." with "Reload the page to choose a printer." | The page is from before several printers. Reload it. |
| "Shop H2S has not told PenguinSlicer which Bambu Lab model it is." with "Choose another printer." | PenguinSlicer sends only to a printer whose model it knows. See the standings under [Warnings in amber](errors.md#warnings-in-amber). |
| "These parts were sliced for a Bambu Lab H2S, and Lab P1S is a Bambu Lab P1S." with "Slice them again for Lab P1S, then send." | Choosing the printer on the Send step slices again for its type. |
| "Lab P1S has no storage card in it." with "Put a microSD card in the printer, then send again." | P1 and A1 printers print from a microSD card. |
| "Lab P1S reports a problem with its storage card." with "Check the card in the printer, then send again." | |
| A user removed the printer, named with who removed it, with "Choose another printer, then send." | Another user removed the printer from the Onshape group. |
| "The print did not start, because the printer connector needs a restart to take PenguinSlicer's update." with "Restart the printer connector on its computer, then send again." | See [After the update](run-the-printer-connector.md#after-the-update-getting-your-printer-back). |
| "PenguinSlicer has no record of this print." with "Look at the printer's status at the top of the panel." | The print card asked about a print the server no longer knows. |

### While the print is being sent and started

The print card moves through Sending, Starting, Preparing and Printing. A send that ends before the
print starts shows Print not started with one of these. PenguinSlicer never starts a print twice:
where it cannot tell whether a print started, it says so and leaves the decision to you.

| What you see | What to do |
|---|---|
| "The printer connector did not pick up the print in time." | "Check that the printer connector is running and that its computer is on and online, then send the print again." |
| The printer connector picked up the print and then went offline; the print was cancelled before it started. | Check that it is running, then send again. |
| "The print was cancelled before it started." | "Send the print again when you are ready." You or another user pressed **Cancel sending**. |
| The printer did not respond to the printer connector, which did not start the print. | "Check that the printer is on and connected to the same network as the computer running the printer connector, then send the print again." |
| The printer was busy with another print when this one arrived. | "Wait for that print to finish, then send this one." Someone started another print at the printer. |
| "When the print arrived, PenguinSlicer did not recognise the status the printer was reporting. The printer connector did not start the print." | "Look at the printer's screen, then send the print again." |
| An earlier print may have started and the printer has not shown whether it did; PenguinSlicer did not start this print. | "Look at the printer, then send this print again." |
| "The printer connector could not save a file on its computer. It did not start the print." | "Check that the computer running the printer connector has free space and lets the printer connector save its files, then send the print again." |
| "The printer showed an error when the print was sent." | "Ask someone at the printer to clear the error on its screen, then send the print again." |
| "The slot chosen to print from held no spool when the print was about to start, so the print was not started." | Load a spool or choose another source, then send again. |
| "The printer connector could not download the sliced file." or "The sliced file was damaged when the printer connector downloaded it." | "Send the print again. If it fails twice, check that the computer running the printer connector is online." |
| "The printer connector could not send the file to the printer. The printer's storage may be full." | Check the printer is on the network, that its storage has room, and that LAN Only Mode and Developer Mode are on, then send again. |
| "The printer refused to start the print." | "Check the printer screen for a message, then send the print again." |
| "Shop H2S refused to start the print. It answered that it could not verify where the command came from." | "Check that LAN Only Mode and Developer Mode are on, then send again." See [If a print does not start](printer-models.md#if-a-print-does-not-start). |
| The printer did not show the print as started in time. | "Look at the printer before sending again, because the part may be printing already. If it is not, check that LAN Only Mode and Developer Mode are on." |
| "The printer started a different file instead of this print." | "Look at the printer: stop the other print if nobody meant to start it, then send this one again." |
| "The printer connector could not send the print to the printer." | "Send the print again. If it fails twice, check the computer running the printer connector." |
| "This printer connector is out of date. PenguinSlicer did not let it start the print." | "Restart the printer connector to update it, then send the print again." |
| A user removed the printer before the print started, or as it was starting. | Choose another printer and send again, or check the printer's screen to see whether it started. |

### Cancel sending, Stop following and Stop print

| What you see | What it means and what to do |
|---|---|
| "The start command for this print has already been sent to the printer, so it can no longer be cancelled from here." | "Press Stop print, or stop the print on the printer's screen, if it should not go on." |
| "The printer connector may already have told the printer to start this print. You can no longer cancel it here." | Look at the printer. If it starts, press **Stop print** or stop it on the printer's screen. |
| "The printer has not shown yet whether this print started. PenguinSlicer is still waiting to see." | "Wait for the printer to show the print, or look at the printer's screen." |
| "This print has already ended, so there is nothing to cancel, stop or stop following." | "Look at the print's last report to see how it ended." |
| "This print has not been started on the printer yet, so it can still be cancelled." | Use **Cancel sending** instead. |
| "The printer is still reporting this print, so it is running and can only be stopped at the printer." | Stop following is refused while the printer reports the print. Stop it at the printer if it should not go on. |
| "Nothing is printing now, so there is nothing to stop." | "Look at the printer's status at the top of the panel." |
| "This printer connector is out of date and cannot stop a print from PenguinSlicer." | "Stop the print on the printer's screen. Restart the printer connector to update it, so that later prints can be stopped from PenguinSlicer." |
| "The print could not be stopped from here." | "Stop it on the printer's screen." The printer connector did not pass the stop on within a minute. |
| "The printer did not stop." | "Stop the print on the printer's screen." |
| "The printer refused to stop the print." | "The print can be stopped on the printer's screen." |
| A user removed the printer before the stop reached it. | "Stop the print on the printer's screen." |

A stop while the printer prepares, or waits for a person, has not yet been seen at a real printer.
Check the printer's screen after you press **Stop print**.

### How a print ended

| What you see | What it means and what to do |
|---|---|
| "The print failed." | "Look at the printer and clear its screen, then send the print again." The printer's own words follow, such as The printer says: "No print plate detected. Please make sure it is placed correctly." (0500-8061). On an X1, P1 or A1 printer only the code shows, as in "The printer reports 0500-8061 and gives no description of it." |
| "The print ended while the printer was waiting for someone." | The same remedy. The printer had paused for a fault and the print was then ended. |
| "The printer stopped reporting this print without saying it finished." | "Look at the printer to see whether the part is complete." |
| "Contact with the printer was lost after this print was handed over to be started, so PenguinSlicer cannot tell whether it is printing, has finished or never started." | "Check the printer to see whether the part printed, and send it again only if it did not." |
| A user removed the printer, and PenguinSlicer no longer follows the print. | "Check the printer's screen to see how it ends." The print itself goes on. |

A print that fails by itself has not yet been seen at a real printer, and neither have the forms of
a last print's ending; PenguinSlicer reads them from what Bambu Lab printers are believed to report.

## Not connected

![The printer details: Not connected, the access code rejected](picture:printer-not-connected)

<!-- covers: cases connector_offline connector_needs_restart access_code_rejected connected_no_status connector_computer_moved other_device blocked_on_computer printer_not_accepting no_answer not_known -->

When PenguinSlicer cannot reach a printer, the printer-status icon says Not connected and the Send
step says Send is off until the printer is connected. Open the printer details to see which case it
is: each starts with one sentence and gives numbered steps, ending with how you know it worked,
usually "When it works, the printer's status appears here within 2 minutes." The printer connector
keeps trying by itself the whole time; when the cause goes away, the printer comes back without you
pressing anything.

These cases have not yet been seen at a real printer; PenguinSlicer tells them apart from what the
printer connector can test on its network.

| First sentence in the printer details | The case, and what to do |
|---|---|
| "The printer connector is offline." | PenguinSlicer has not heard from the printer connector for 2 minutes. Check that its computer is on, awake and online, and that it is running; start it if not. See [Check that it is running](run-the-printer-connector.md#check-that-it-is-running). |
| "The printer connector needs a restart to take PenguinSlicer's update." | It keeps its pairing and printers, but until it restarts PenguinSlicer cannot send to the printer or show its state. Restart it at its computer. |
| "The printer rejected the access code." | The printer's access code changed. Read it on the printer's screen (Settings, then LAN Only) and enter it on the printer's screen in the Printers section with Change. |
| "PenguinSlicer connected to the printer, but the printer is not reporting what it is doing." | Check that LAN Only Mode and Developer Mode are on; wait out a firmware update; otherwise turn the printer off and on. |
| "The computer running the printer connector changed networks." | Connect the computer to the printer's network, and turn off a VPN if it uses one. |
| "A different printer is at IP address 192.0.2.41." or "A different device is now at IP address 192.0.2.41." | The printer has a new IP address. The printer connector searches its network for the printer by its serial number and follows it when found ("The printer's IP address changed from 192.0.2.40 to 192.0.2.41 at 2:15 pm. PenguinSlicer found the printer by its serial number and reconnected."). If it does not, read the IP address on the printer's screen and enter it in the Printers section. |
| "macOS is blocking the printer connector from the local network." | On the Mac, open System Settings, then Privacy & Security, then Local Network, and turn on the app that runs the printer connector. Then restart it. |
| "The printer is on the network at IP address 192.0.2.41, but PenguinSlicer cannot connect to it." (or a device responds there) | The printer may be updating, on a guest network kept apart, or have LAN Only Mode or Developer Mode off. Follow the steps. |
| "PenguinSlicer cannot connect to the printer." with "Nothing responds at its IP address, 192.0.2.41." | Check that the printer is on and on the same Wi-Fi network as the computer, and that its IP address has not changed. |
| "PenguinSlicer cannot connect to the printer." alone | PenguinSlicer cannot tell the cause. Follow the same steps. |

With several printers, a sentence names the printer and its printer connector, as in "Shop H2S
rejected the access code.", and the steps send you to the printer's screen in the configuration
area's Printers section to change a value. Under **Troubleshooting details**, the printer details
list what the printer connector tried, such as each port it tested. A full walk through is in
[When something goes wrong](when-something-goes-wrong.md#troubleshooting-the-printer-connector).

## The configuration area

<!-- covers: codes front.configuration_changed front.configuration_save_unknown front.configuration_file_invalid delivery.connector_name_taken delivery.printer_name_taken delivery.name_invalid delivery.serial_invalid delivery.connector_unknown delivery.connector_offline delivery.nozzles_invalid delivery.values_no_answer delivery.too_many_printers delivery.too_many_connectors delivery.pairing_code_unknown delivery.printer_unknown delivery.connection_change_unavailable delivery.access_code_invalid delivery.address_invalid -->

| What you see | What it means and what to do |
|---|---|
| "Alex Chen saved a change at 4:32 pm, after you opened this screen." and the other two messages of a conflict (amber) | Another user saved first. Press **Save again** or **Revert**. See [When another user saved first](configuration-area.md#when-another-user-saved-first). |
| "Someone else changed the configuration before this change was saved, so it was not saved." with "Reload the configuration and make the change again." | The same, on a page that cannot show who. |
| "That earlier configuration is no longer kept." with "Choose a newer save from the History." | The History keeps 100 saves. |
| "penguinslicer-backup.json is not a PenguinSlicer configuration, so nothing was put back." or "penguinslicer-backup.json holds a value PenguinSlicer does not accept, so nothing was put back." with "Choose another file, or put back a save from the History." | The file chosen for Put back from a file was refused. |
| "The saved configuration of Quillmont Makers cannot be used." with "PenguinSlicer uses its default until a change is saved here." (amber) | See [A configuration that cannot be used](configuration-area.md#a-configuration-that-cannot-be-used). |
| "Another printer connector of this Onshape group is named Shop." or "Another printer of this Onshape group is named Shop H2S." with "Choose another name." | Names are unique in the Onshape group. |
| "A name has 1 to 40 characters.", "A name cannot be empty." or "A name cannot hold that character." | Type a shorter name, a name, or the name without that character. |
| "A serial number has 8 to 32 letters and digits." with "Copy it again from the printer's screen." | |
| "This printer connector is no longer in this Onshape group." or "This printer is no longer in this Onshape group." | Another user removed it. Look at the list of printers again. |
| "The printer connector Shop is offline." with "Start it, then press Add printer again." | A printer can be added only while its printer connector runs. |
| "A printer has at least one nozzle, each of a size and flow PenguinSlicer slices for." with "Look at the list of nozzles again." | |
| "Shop did not answer." with "Try again in a moment." | Asking the printer connector for a printer's values took too long. Press **Try again**. |
| "The printer connector Shop already serves 10 printers." or "This Onshape group already has 20 printer connectors." | Remove one first. |
| "No printer connector is showing that code right now." with "Check the code and try again in a moment." | The pairing code was mistyped or has run out. |
| "This printer connector is too old to take changes from this page." with "Restart it on its computer, then enter the change again." | |
| "That is not an access code." or "That is not an IP address." | Read the value on the printer's screen under Settings, then LAN Only, and enter it again. |

Each result of Add a printer, such as "The printer rejected the access code.", is listed under
[Add a printer](printers-section.md#add-a-printer).

## Signing in and Onshape

<!-- covers: codes front.not_signed_in front.sign_in_refused front.sign_in_failed front.sign_in_limited front.onshape_unreachable front.sign_in_renewing front.group_not_allowed -->

A failed sign-in shows "PenguinSlicer could not sign you in with Onshape." with the reason, then
"Your parts, layout and settings are kept in this browser." and Sign in with Onshape. In these
sentences your CAD program means Onshape.

| What you see | What it means and what to do |
|---|---|
| "You are not signed in to PenguinSlicer in this browser." with "Sign in again; your parts, layout and settings are kept in this browser." | Your sign-in ran out or you signed out in another tab. |
| "You did not allow PenguinSlicer to read your account in your CAD program. It reads your name, the companies and classrooms you belong to, and your documents, and it never changes anything there." with "Sign in again, and allow PenguinSlicer when you are asked." | You declined on Onshape's page. |
| "Your sign-in could not be finished." with "Sign in again." | The trip to Onshape and back did not complete. |
| "Too many sign-ins failed in the last minute." with "Wait a minute, then sign in again." | |
| "Your CAD program did not answer when PenguinSlicer asked who you are." with "Wait a moment, then sign in again." | Onshape was slow or down. |
| "Your sign-in is being renewed." with "It is tried again by itself in a moment." | Nothing to do. |
| "You are not in that Onshape group." with "Choose one of your own Onshape groups and try again." | |
| "PenguinSlicer needs Chrome." | You opened PenguinSlicer in Safari, which it does not support. Use Chrome; Edge works too. See [Browsers](signing-in.md#browsers). |

## The printer connector's screen

<!-- covers: codes delivery.check_unreachable delivery.check_system_in_the_way delivery.check_secure_connection delivery.check_access_code delivery.check_no_message delivery.check_file_port -->

The printer connector's own window shows its connection check when you run `pair` or `status`.
Each failing step says one thing in one sentence; PenguinSlicer's screens never show these.

| The step that failed | What to do |
|---|---|
| reach the printer's two ports | The printer is off, its IP address is wrong or changed, or this computer is on another network. Check each, and fix the address in the Printers section if it changed. |
| nothing on this computer in the way | On a Mac, allow the terminal app under Local Network in System Settings, and start the printer connector from a new window. |
| the secure connection | Turn the printer off and on, then run the check again. |
| the login | The printer refused the access code: check it against the printer's screen and type it again. |
| the first printer message | Check the serial number, then that LAN Only Mode and Developer Mode are on. |
| the file port | A send would fail at the upload. Check Developer Mode, and turn the printer off and on. |

[The printer connector](printer-connector.md#the-connection-check) gives each step's exact words,
and every other line its window shows.

## Warnings in amber

<!-- covers: codes delivery.signed_commands_possible -->
<!-- covers: standings seen believed slicing_only two_nozzles not_in_catalog model_not_known -->

These do not stop you, but say something you should know.

| What you see | Where | What it means |
|---|---|---|
| "The printer's screen shows a message for a person." with "Do what the printer's screen asks before you send a print." | Printer details, Send step | The printer is idle but waiting for someone, such as after a failed print. Send stays on; clear the printer first. |
| "Shop H2S may not take commands from PenguinSlicer." with "If the print does not start, check that LAN Only Mode and Developer Mode are on." | Send step | The printer's report suggests it may want signed commands, which PenguinSlicer cannot send. See [What PenguinSlicer needs](printer-models.md#what-penguinslicer-needs). |
| "The configuration changed after these parts were sliced." with **Slice again** | Preview and Send steps | Someone changed the filament or profile you used. The sliced file still prints the old settings. |
| "Standard nozzle values on a High Flow nozzle." | Configuration area | The catalog has no High Flow form of that filament. |
| "No longer offered. It still slices." | Configuration area | The catalog no longer offers it to add. |
| "PenguinSlicer can no longer slice with this filament. Add another filament and remove this one." | Configuration area | The catalog lost it. |
| "Generic PETG is no longer in the configuration." with "The parts now use PLA · Standard." | A notification | Another user removed the filament you had chosen. |

### A model's standing

PenguinSlicer gives every printer model a standing, which decides whether
it sends to the printer and what it says:

| Standing | What you see | Can PenguinSlicer send to it? |
|---|---|---|
| Printed on (the H2S) | Nothing extra | Yes |
| Believed (the X1, P1 and A1 families) | "PenguinSlicer has not printed on a Bambu Lab X1 Carbon yet. Watch the printer's own screen during its first prints." | Yes, on what is believed of the model. See [First prints on a new model](printer-models.md#first-prints-on-a-new-model). |
| Slicing only (the P2S) | "PenguinSlicer cannot send to a Bambu Lab P2S yet. To slice for it, add a Bambu Lab P2S under For download." | No. Slice for it under For download and download the file. |
| Two nozzles (the H2D, H2D Pro and X2D) | "PenguinSlicer cannot slice for or send to a printer with two nozzles yet." | No |
| Not in the catalog (the H2C, the A2L, newer models) | "PenguinSlicer cannot slice for a Bambu Lab H2C." | No |
| Model not known | "Shop H2S has not told PenguinSlicer which Bambu Lab model it is." or "PenguinSlicer cannot tell which Bambu Lab model Shop H2S is." | No, until the printer answers |

See [Which models PenguinSlicer sends to](printer-models.md#which-models-penguinslicer-sends-to).

## Something went wrong inside PenguinSlicer

<!-- covers: service-codes -->

Some failures are PenguinSlicer's own: something broke on its server, its slicer, or in the page,
and nothing you change can fix it. All of them show the same two sentences:

"Something went wrong inside PenguinSlicer." and "Tell PenguinSlicer developers what you were doing
when it happened."

There is no code to copy: PenguinSlicer's log keeps everything needed to tell one failure from
another, so tell PenguinSlicer developers what you were doing and roughly when. Where trying again
can help, the screen offers it: **Slice again** on the Preview step, or a quiet retry by the page.
Where it cannot, there is no button. A failure of this kind never has Details. Your parts, layout
and settings are kept, and reloading the page keeps them too.

When the server is slow or cannot be reached, the line under the step tabs says so, as in "The
server is being slow. Your browser is retrying in 8 s." or "The server could not be reached." with
**Try again**. That is not a failure of this kind: the page retries by itself, waiting from 1 second
up to a minute between tries.
