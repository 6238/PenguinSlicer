# The Preview step

<!-- covers: screens step:preview -->

The Preview step is where your parts are sliced and where you look at what will actually be printed.
Entering the step sends your parts, layout and settings to PenguinSlicer's server, which slices them
with Orca Slicer. When the slice is done, the step shows the print time, the filament it takes, and a
3D view of the toolpaths you can go through layer by layer before you send anything to a printer.

The result is a [sliced file](glossary.md#sliced-file), a .gcode.3mf file as Orca Slicer exports
it. PenguinSlicer's server makes it and keeps it; your browser does not hold it. A Prusa prints
from the plain G-code inside that file. PenguinSlicer takes the G-code out when you send or download.

## Submitting and the slicing card

![The slicing card during a slice, with its ring gauge, stage and list of stages](picture:slicing-card)

While the parts are sliced, the step shows the [slicing card](glossary.md#slicing-card):

- a ring gauge with the percentage done;
- the stage in words, and how long the slice has taken so far;
- a bar, and the list of stages with the current one marked;
- one line: "Slicing goes on if you step back; change the plate and it starts again.", where the
  plate means your parts as you laid them out.

The stages and the percentage are Orca's own, passed through as Orca reports them. The card shows no
time left and never says a slice is late. PenguinSlicer's estimate of a slice's time is often off by
a factor of two or more, so it would call normal slices late, and you could do nothing about it
anyway.

### A slice cannot be cancelled by hand

The slicing card has no Cancel button. If you no longer want the slice, go back and change something,
or let it finish.

A slice goes on without its page. Leaving the step, refreshing, losing the network or closing a
laptop lid leaves the slice running on the server. Come back with the same parts and settings and you
find it still going, or finished. The commonest reason to leave is to check something and come back,
and if the slice stopped, you would only wait for it again.

A change to the parts, layout or settings starts a new slice, which replaces the earlier unfinished
slice of the same work. Coming back to work that is already sliced shows the result without slicing
again.

### What counts as a change

A sliced file is offered only with the exact parts, layout and settings it was made from. Change
anything on the Parts, Settings or Layout step and the old sliced file is no longer shown,
downloaded or sent, and the Send step waits until you slice again. Moving one
[instance](glossary.md#instance) counts, and so does pressing Arrange. Put the change back and the
old sliced file is yours again.

### Before the slice starts

The Preview step waits for the Layout step's check of the layout. If the layout breaks a placement
rule, for example because you just turned supports on, the step does not slice. It goes to the Layout
step, which says "Not sliced: the layout needs a change first." with the usual messages.

If a part is still arriving, nothing is sent until it has arrived.

## Waiting for the slicer

Everyone who uses PenguinSlicer shares its slicer. It slices one set of parts at a time and lets
four more wait. Each of your tabs can have its own slice running or waiting, but you can follow at
most four slices and prints at once across your tabs. Past that, PenguinSlicer says "You are
following more slices and prints at once than the server allows: four." with "Close another tab that
is slicing or printing, or wait for one of them to finish."

| What the card shows | What it means |
|---|---|
| "Waiting for the slicer: 2 slices ahead of yours." (or 1 slice), with the time waited counting up | Other slices are ahead of yours. The count falls as they finish. |
| "Waiting for your parts to arrive", with the time waited | A part you added is still uploading or arriving from Onshape. Nothing is sent until every part has arrived. |
| "The slicer is restarting; your plate will start when it is back." | A new version of PenguinSlicer is being started. The page sends your parts again by itself, for up to 5 minutes. |
| "no news since 0:41" in amber beside the time taken, with the figures stopped | The page cannot reach PenguinSlicer's server. The slice keeps running there. |
| "Reconnected at 1:05. The slice kept running; the progress below is up to date." | The page reached the server again. |
| "This slice began again from the start.", the ring and stages back at the start | The slicer was restarted during your slice. The page sent your parts and settings again by itself; you did nothing. |

If the server cannot be reached for long, the line under the step tabs says so, as it does on every
step ([The line under the step tabs](when-something-goes-wrong.md#the-line-under-the-step-tabs)).

### No room to wait

When one slice is running and four are waiting, a sixth is refused. The step shows an amber message in
place of the slicing card: "The slicer is busy with other plates." with "Wait a minute and slice
again.", then "Your plate is unchanged.", and **Slice again**. The page does not try again by itself:
a hidden queue in your browser would hide from you how busy the slicer is. The message is amber, not
red, because nothing is wrong with your parts.

## The result

![The result: print time, filament, and the layer preview of the sliced parts](picture:preview-result)

When the slice is done, the step shows:

- Print time and filament: the two figures you plan around, large, such as 3 h 12 min and 84 g PETG.
  They are Orca's own figures from the sliced file.
- One quiet line under them: the number of instances, the number of layers, and how long the slice
  took.
- Warnings the slicer reported, if any, in amber. Orca often warns once for each instance, so the
  first three show and the rest are folded under a line that counts them.
- The layer preview, described below.

The Next button goes on to the Send step.

### The layer preview

The layer preview is a 3D view of the sliced file itself, so what you look at is what the printer
will run.

- Drag to turn the view, right-drag to slide it, and scroll to zoom. A turn pivots about the point
  under the pointer when the drag begins. This differs from the Layout step, where a
  left-drag moves an instance and a right-drag turns the view.
- The layer bar at the view's right chooses the top layer shown. Drag it, or use the arrow keys. The
  readout under the view gives the layer and its height above the plate, such as 134 / 134 · 40.2 mm.
- The two small buttons beside the readout step one layer down or up; their tooltips are "One layer
  down" and "One layer up".
- **Reset view** puts the camera back where it started.
- The ? button beside it is this view's [view tips](glossary.md#view-tips), labelled "How to move the
  view". It says "Drag to turn, right-drag to pan, scroll to zoom; drag the bar on the right to go
  through the layers."

While the sliced file is being fetched and read, the readout's place says "Reading the sliced file",
with how far through when that is known.

The toolpaths are drawn in four fixed colours, whatever the filament, so a black filament is as
readable as a white one:

| Colour | What it shows |
|---|---|
| Blue | Walls: outer and inner walls |
| Orange | Infill: sparse and solid infill |
| Green | Top and bottom surfaces |
| Violet-grey | Supports, their interface, the brim and the raft |

The four colours stay apart for the three common kinds of colour blindness. A small icon at the
view's top left opens the colour key, with all four rows. No kind of line can be hidden.

Lines are drawn at their real width. Walls are shaded darker where they face away from the light, so
a stack of walls reads as a surface. The current layer is drawn over the ones below, unshaded. Above
the current layer, each instance is a faint grey shape, so you can see what is still to print.

## Two hours, then expired

The server keeps a sliced file for two hours after its slice ends, or two hours after its last print
ends, whichever is later. Then it deletes it.

The two hours run whether or not your page is open, so you can be looking at a result when it expires.
At that moment the result is replaced by a blue message: "This plate's slice has expired." and "A
sliced plate is kept for two hours after it is sliced or after its last print ends. Slice it again to
print it; your parts, layout and settings are unchanged.", with **Slice again**. The same message
takes the place of Send on the Send step.

The page does not slice again by itself: a slice takes a place others may be waiting for, and only you
know whether you still want it. Your parts, layout and settings are kept in your browser for 12 hours
after you last used them, longer than the sliced file, so slicing again is all it takes.

If you are on another step when the sliced file expires, you see nothing; entering the Preview step
later slices again, as for anything not yet sliced.

## Slice again

**Slice again** appears in four places on this step:

- on the expired message;
- on the busy message;
- on a failure that may succeed if the same parts are sent again;
- after "The configuration changed after these parts were sliced."

It slices your parts again as they are now.

## The configuration changed

The [configuration](glossary.md#configuration) of the printer you chose (its filaments, profiles and
printers) can change while you work, when another user saves a change in the
[configuration area](glossary.md#configuration-area). When that happens after your parts were sliced, the result keeps its sliced file,
and ends with one grey line: "The configuration changed after these parts were sliced.", with
**Slice again**.

Slice again takes the new configuration. If the change affects what your parts are sliced with, they
are sliced again. If it does not (another user added a filament you are not using, say), the line goes
and the sliced file stays, since a new slice would make the same file.

The new configuration is also taken when you go back to the Parts, Settings or Layout step, and when
the sliced file goes away for another reason.

## Slice failures

![A slice that failed because a part has a gap with nothing under it, with Turn on Supports and slice again and Back to Layout](picture:preview-failure)

A failed slice is a red message in place of the slicing card: one sentence of what happened and one of
what to do, with buttons. The slicer writes the sentences; the step adds the buttons:

- the button for the one action that fixes it, when there is one, such as **Turn on Supports and slice
  again**;
- **Slice again** when the same parts may succeed if sent again;
- **Back to Layout**, **Back to Parts** or **Back to Settings**, to the step where the fix is.

There are two kinds of failure. A failure you can act on says what is wrong and what to change. A
failure inside PenguinSlicer always reads "Something went wrong inside PenguinSlicer." and "Tell
PenguinSlicer developers what you were doing when it happened.", with **Slice again** when trying
again may help and no button otherwise. It has no Details: what went wrong goes to PenguinSlicer's log,
where its developers read it. [Reporting a problem](when-something-goes-wrong.md#reporting-a-problem) says what to send and to whom.

| What failed | What to do | Buttons |
|---|---|---|
| Part of the model hangs in the air with nothing under it at some height, so some layers would be empty; supports are off | "Turn Supports on, or repair the part in CAD so it has no gap, and slice again." | **Turn on Supports and slice again**, **Back to Layout** |
| The same, with supports already on: the part's mesh is faulty | "Repair the part in CAD so it has no gap or loose surfaces, export it again and slice again." | **Back to Parts** |
| Two instances' paths would meet, often because of supports | Spread them out, turn supports off, or print some later. | **Back to Layout** |
| An instance touches the plate only along an edge or at a point, so it has no first layer | "Lay the part on one of its own flat faces, or turn Supports on and set Bed adhesion to Raft, and slice again." | **Back to Layout** |
| An instance is off the plate or too tall, or two are too close, although the Layout step passed them | Move it, or press Arrange. This is a disagreement between PenguinSlicer's two checks, a fault to report. | **Back to Layout** |
| No layers were found, or the print is empty | "Check the part's size and units, make thin features thicker than the nozzle, and slice again." or repair the part in CAD. | **Back to Parts** |
| The slice took longer than the slicer's time limit, 240 seconds | "Try again, or slice fewer instances at once." | **Slice again**, **Back to Parts** |
| The sliced file would be larger than 50 MB | "This plate's sliced file would be larger than 50 MB." with "Remove some instances, print them later, and slice again." | **Back to Parts** |
| The slice needed more memory than the slicer allows | "Remove some instances or the largest part and print them later." | **Back to Parts** |
| Orca failed and gave only a general reason | "Try another orientation or other print settings, and slice again." | **Slice again**, **Back to Layout** |
| A profile or setting the slicer does not accept | Choose from the lists on the Settings step. | **Back to Settings** |
| A profile someone saved in the configuration holds a setting PenguinSlicer no longer has | "Choose another profile, or drop the setting on Structural's screen in the configuration." | **Back to Settings** |
| The filament or profile is not one the configuration offers | "This plate cannot be sliced: its filament or profile is not one the configuration offers." with "Choose the filament and the profile on the Settings step, and slice again." | **Back to Settings** |

Slice again is not offered where the same parts would fail the same way, such as a sliced file over
50 MB.

On the Bambu Lab H2S with its 0.8 mm nozzle, every built-in profile fails here, because Orca refuses
their supports on that nozzle. Set the **Supports** menu on the Settings step to Off, and slice again
([The H2S's 0.8 mm nozzle](settings-step.md#the-h2ss-08-mm-nozzle)).

### Turn on Supports and slice again

Supports need 12 mm between instances, where the layout may have been arranged at 5 mm. So this button
checks the layout first. If it passes, the parts are sliced with supports on. If not, nothing is sliced:
the step goes to the Layout step, which says "Not sliced: with Supports on, instances need 12 mm
between them." with the usual messages. Nothing moves by itself.

### Details

Only the two failures about part of the model with nothing under it have folded **Details**. Open them to read
where to look on the part, and Orca Slicer's own sentence about the failure, with the heights between
which nothing would be printed. Orca's sentence is in English, in millimetres and in Orca's terms,
marked as Orca's. It is there for anyone who knows Orca or searches for the message. Nothing else
of Orca's output is shown, on any failure.

[Errors and warnings](errors.md#a-slice-that-fails) lists the slice failures with their messages.

## Coming back

A page that comes back to running work (after a refresh, or with the panel opened again) asks the
server what became of the slice and opens where you will want to be:

- A slice still waiting or running: the Preview step with its progress, and "Back where you were. Your
  plate was still slicing when you left; see below."
- A slice that finished: the Preview step with the result, and "Back where you were. Your plate was
  sliced and ready to send when you left."
- A slice that failed: the Preview step with the failure, as if the page had stayed open.
- A slice the server lost, because the slicer restarted: the page sends the parts again by itself and
  the slicing card starts from the beginning.
- A sliced file that expired: the step you were on, with the expired message if that was the Preview or
  Send step.
