# The Parts step

<!-- covers: screens step:parts -->

The Parts step is where the wizard, PenguinSlicer's page of five steps, opens. It is the list of
parts you want to print, each with a quantity. You add parts here, by clicking them in Onshape or by
adding STL files, and PenguinSlicer checks each one the moment it arrives. A part that cannot be
printed is found here, not after you have laid everything out around it. The check is made by the
slicer, PenguinSlicer's server that runs Orca Slicer, which every user of PenguinSlicer shares.

The wizard has five steps, shown as tabs under the header: Parts, Settings, Layout, Preview and
Send. The Next button at the bottom of the step goes on to the Settings step. The Back button is off
on this step, since it is the first.

## The upload area

Outside Onshape, in a browser tab, the step has an upload area that says "Drop STL files here, or
click to choose". Drop files on it, or click it and choose files.

PenguinSlicer takes binary STL files only. An STL file can be written as text or as binary;
PenguinSlicer reads only the binary kind, whose length it can check exactly. No other kind of file
is taken: not a text STL, and not a 3MF.

### The units switch

An STL file does not say whether its numbers are inches or millimetres. So beside the upload area a
switch says how the next files are read: **Read STL files in:** inches or millimetres. It starts at
millimetres, since most STL files are written in millimetres, and your choice is kept in the browser
for next time. A part already added keeps the units it was read in.

A file read in the wrong units arrives 25.4 times too large or too small:

- A file in millimetres read as inches is usually refused as too large on this step, with the
  reminder "STL files are being read in inches." under the refusal. If it is not refused, it fails
  the height or plate-size checks on the Layout step.
- A file in inches read as millimetres arrives tiny. When every side is under 5 mm, PenguinSlicer
  warns on the part's row that it may be a file in inches.

A row has no units switch of its own. To fix a part read in the wrong units, remove it, set the
switch, and add it again.

## A click in Onshape

Inside Onshape's right panel there is no upload area. A prompt above the list says "Click a part in
Onshape." This works in a Part Studio and in an Assembly.

- Click a part in Onshape's graphics area or its list of parts. It is added with quantity 1.
- Click a part already in the list to raise its quantity by one. Its row flashes. To print four,
  click four times.
- In an Assembly, a click on any placed copy of a part adds that part. There is no button that adds
  every part of an assembly.

A second click on the same unchanged part costs nothing: PenguinSlicer remembers what the first click
said and raises the quantity at once, with no call to Onshape. Any difference, including a change
you made to the part in Onshape, counts as a new click, and the part is fetched again. That Onshape
reports every change of a part this way is believed, not seen. If a changed part keeps its old shape
after a click, remove it from the list and click it again.

If the panel was opened without a document, the step says "PenguinSlicer was opened without a
document." and "Close this panel and open it from a Part Studio or an Assembly in Onshape."

## A part's row

![The Parts step with two parts in the list, one of them with quantity 2](picture:parts-rows)

Each part has one row with:

- its picture, drawn from the part itself;
- its name: the part's name in Onshape, or the file's name;
- its size in its own units: inches to three decimal places, millimetres to 0.1 mm. The size's
  tooltip says which units the file was read in;
- its quantity, a number field. One part's quantity cannot go past 150;
- a remove button (×), which removes the part at once.

There is no refresh button on a row. A part you changed in Onshape is removed and clicked again.

Each copy of a part is one [instance](glossary.md#instance): a part with quantity 2 is two
instances. Under the list, one line counts the parts and the instances, and how many parts are still
arriving. With no parts it says "No parts yet."

A row may carry a line in amber:

- A warning from the slicer. A part PenguinSlicer can print but has doubts about is added, and the
  warning stays on its row without holding Next. The commonest is a part that is not watertight: the
  warning says how many open edges and separate pieces it has, and to repair it in CAD if the slice
  fails or looks wrong. Another is a part with every side under 5 mm, which may be a file in inches
  read as millimetres.
- "This part could not be saved in this browser, so a refresh will lose it." The browser refused to
  store the part, usually because its storage for the site is full. The part is still added and can
  be sliced, but a refresh loses it. PenguinSlicer keeps your work in the browser, not on its server
  ([What the browser keeps](signing-in.md#what-the-browser-keeps)).

### What the layout remembers

Removing a part forgets everything the Layout step knew about its instances: where each stood and
how it was laid down. Add the same part again and it arrives like a new part, lying its best way.
Changing a quantity keeps the existing instances where they are, and new ones join beside them.
Adding a different part leaves every instance already placed where it is.

## A part still arriving

While a part is on its way, its row shows a thin progress bar and a line saying that it is uploading
or arriving from Onshape. The bar shows that something is happening; it does not promise a time.

- A part still arriving never holds Next. You can go on to the Settings step while it arrives.
- If it arrives after you have left the Parts step, it joins the layout on the Layout step, and a
  notification on the Settings or Send step says so: "Bracket arrived after you left the Parts
  step." and "It joins the plate when you go back to the Layout step."
- The Preview step never slices while a part is still arriving. It waits, saying "Waiting for your
  parts to arrive", so the result always holds every part you added.

When the server is slow, an upload that gets no answer keeps its row, because the part is already in
your browser, and PenguinSlicer keeps trying. After 4 seconds the row says "Taking longer than usual;
still trying…". After 20 seconds the line under the step tabs says the server is being slow and
counts down to the next try. After 300 seconds that line turns red, "The server could not be
reached.", with **Try again**. Nothing you added is lost meanwhile.
[When something goes wrong](when-something-goes-wrong.md#the-line-under-the-step-tabs) explains that
line.

In Onshape, a click shows an arriving row at once, with no name and no picture yet, while the part is
fetched from Onshape. Clicks are fetched one at a time, in the order you made them. The arriving row
is not stored in the browser, since nothing yet identifies the part, so a reload while it arrives
loses only that row. If Onshape does not answer, PenguinSlicer asks again by itself, and the row says
"Taking longer than usual; still trying…". Each try costs calls to Onshape, which counts them against
a yearly allowance, so PenguinSlicer tries a click at most three times. Then the row goes and a
notification says "Onshape did not answer about the part you clicked, so it was not added." (or names
the part) with "Click the part again later."

## Remove all parts

While the list holds parts, a **Remove all parts** button sits under it. It empties the list: the
parts, the layout and any slice go. The filament, the profile and your setting changes stay, since
the next print is usually made the same way.

It asks first: "Remove all parts?", with **Cancel** (first, and focused) and **Remove all**. Pressing
Escape or clicking elsewhere also cancels.

Parts already sent to a printer keep printing. You then follow them as a print, through the
[printer-status icon](glossary.md#printer-status-icon) at the top right of the panel, not on this
step.

## Limits

Three limits apply to what can be printed together. They protect the slicer's memory, disk and time,
which every user of PenguinSlicer shares. The page checks each one itself before sending anything,
so you find out at once.

| Limit | Figure | What you see |
|---|---|---|
| A part's file size | 7.5 MB | The part is not added. A notification such as "bracket.stl is 9.1 MB. PenguinSlicer takes parts up to 7.5 MB, so it was not added." with "Export it again from your CAD program at a coarser resolution." The file is not even read. |
| Different parts | 25 | The 26th part is not added, and a red message at the top of the step says, for example, "Up to 25 different parts can be printed together, so Pulley was not added." with "Remove a part to make room, or print it later." Raising the quantity of a part already listed still works. |
| Instances | 150 | When the quantities add up past 150 (parts still arriving count), a red message at the top of the step says, for example, "163 instances are too many to print together." with "Up to 150 can be printed together. Lower some quantities and print the rest later." Next is off until you are back within 150. |

A megabyte here is 1,048,576 bytes, as Windows counts it, and sizes are rounded up, so a file one
byte over the limit reads 7.6 MB. A Mac's Finder counts a megabyte as a million bytes, so a file the
Finder calls 7.8 MB is still within the limit.

The message about different parts closes with ×, and goes by itself when you remove a part or leave
the step. The message about instances has no ×: it goes when the quantities come back within the
limit. While it shows, a click on a later step's tab is held, and the line under the tabs says that
the Parts step comes first and why.

Uploads also have a time limit: a part must finish uploading within 60 seconds. For the largest part,
7.5 MB, that needs an upload speed of about 1 Mbit/s.

[Limits and figures](limits.md) lists every limit in PenguinSlicer.

## Refusals and notifications

![A part refused for its size, with the red message at the top of the step](picture:parts-refused)

A part that cannot be used is not added: the list never holds a broken row. A notification at the
top of the step names the part, says what is wrong, and says what to do. While the list holds other
parts, PenguinSlicer adds "Your other parts are fine." A second failure of the same part replaces its
notification. Close a notification with ×; it also goes when you leave the step.

The commonest refusals:

| What happened | What to do |
|---|---|
| The file could not be read as a part: it is empty, cut off, or not an STL at all (a picture, a zip, or a 3MF saved under that name). | "Export the part again and send a new slice." |
| The file is a text STL. | "Export the part again as a binary STL and send a new slice." |
| The part is too detailed for the slicer. | "Export the part again at a coarser resolution, or simplify it, and slice again." |
| The part is too small or too flat to print. | "Check the part's units and size, then slice again." |
| The part encloses nothing: it is a surface, not a solid. | "Make the part a closed solid in CAD, export it again and send a new slice." |
| The part is larger than the printer can print in any direction. | "Check the part's units, or split the part in CAD so each piece fits, and slice again." |
| Your browser could not read the file you chose: it was moved, deleted or locked after you chose it. | "Check that the file is still there, then add it again." The other files you chose with it are added as usual. |
| PenguinSlicer accepted the part but could not draw it. | "PenguinSlicer could not read this part's shape and did not add it." with "Export the part again as a binary STL and add it again." This is a fault in PenguinSlicer, and it is reported to PenguinSlicer's log. |

In Onshape's panel, a click that cannot become a part removes its arriving row, and a notification
says why in Onshape's terms. A click on a surface or a sketch gives "Only a solid part can be printed.
Click a solid part in Onshape." A click on a part from Onshape's standard content says that it cannot
be added. A part Onshape cannot export says to check in Onshape that it is one closed solid. There is
no Try again on these: the part has to be changed in Onshape first.

Every refusal and its exact sentences are on [Errors and warnings](errors.md#adding-parts).
