# Print parts from Onshape

Follow one print here from start to end, through the five steps. You need to be signed in
(page 1). To send to a printer, you or someone in your [Onshape group](glossary.md#onshape-group) must
have set one up (page 2); without one you can still go through every step and download the file
at the end.

The example: Sam Rivera of Quillmont Makers prints two brackets and a pulley in PETG on the
printer Shop H2S. Sam works in Onshape's right panel, beside the Part Studio that holds the
parts.

## Parts

The Parts step is the list of what to print, each part with a quantity.

In Onshape's right panel, the step says "Click a part in Onshape." Sam clicks the bracket in the
Part Studio. A row appears at once, saying "Arriving from Onshape…", while PenguinSlicer fetches
the part. A few seconds later the row shows the part's picture, its name and its size in the
units of the Part Studio. Sam clicks the bracket a second time, which raises its quantity to 2,
then clicks the pulley.

- Click a part that is already in the list and its quantity goes up by one. You can also type
  the quantity in the row.
- In an Assembly, click the part wherever it appears in the assembly, and PenguinSlicer adds that
  part.
- In a Chrome tab there are no clicks from Onshape. Drop STL files on the upload area, or click
  it to choose them. An STL file carries no units, so first set the switch beside the area to
  inches or millimetres. A file read in the wrong units arrives 25.4 times too large or too
  small.
- A row has no refresh button. If you change a part in Onshape after adding it, remove its row
  and click the part again.

![The Parts step with two parts, one with quantity 2](picture:parts-rows)

PenguinSlicer checks each part as it arrives. A part that cannot be printed is refused here,
before you lay anything out, with a notification: a card at the top of the step, closed with ×,
that names the part and says why. A part with small faults, such as holes in its surface, is
added with a warning in amber on its row.

Each copy of a part that PenguinSlicer will print is called an instance, so Sam's two brackets
are two instances of one part. Up to 150 instances can be printed together, from up to 25
different parts. [The Parts step](parts-step.md) has every control, limit and refusal.

Sam presses **Next**.

## Settings

On the Settings step you choose how the parts are printed. Its five fields come in this
order:

- **Printer** is where the print goes. The menu lists every printer you can use, under the name of the
  [configuration](glossary.md#configuration) it belongs to, whichever document is open. Each printer
  shows its state and the nozzle fitted now. After them come any
  [printer types](glossary.md#printer-type) added **For download**, for printers PenguinSlicer
  does not send to. A printer type is a printer model as PenguinSlicer slices for it. You slice
  for it and download the file. You can change the printer at any time: a filament
  and profile of the same name stay chosen.
- **Nozzle** is the nozzle to slice for. The one fitted on the printer now is marked. Its size
  sets the line widths and layer heights. Its flow, standard or
  [High Flow](glossary.md#high-flow), sets how fast the printer can push filament.
- **Build plate** is the removable plate on the printer. It sets the bed temperature and the height of
  the first layer. A Prusa does not have this menu.
- **Filament** is the material. The list holds the filaments in the configuration of the printer you
  chose.
- The Profile menu chooses a saved set of settings for one kind of print. Each filament has its
  own profiles, named for what they are for, with what each is for as its tooltip.

New parts start on PETG with the profile Structural. The printer is the one you last sent to, from any
document and any computer; the first time, it is the first connected printer in the menu
([The Settings step](settings-step.md#printer) has the whole rule). Sam keeps PETG · Structural
on Shop H2S with its 0.6 mm High Flow nozzle.

![The Settings step](picture:settings-step)

PETG's four profiles are built-in profiles, the ones PenguinSlicer ships in every configuration.
Structural suits parts that carry load, and Draft is a quick check of shape and fit. The choice
matters: on a large part, one profile can take twice as long to print as another.
[The built-in profiles](built-in-profiles.md) gives the reasons behind each. Look
closely at your first print with each.

Under the menus are four quick changes, for the settings people most often change for one print:
infill, walls, supports and [bed adhesion](settings-step.md#bed-adhesion), which is where you choose
a brim or a raft. Every built-in profile has supports on, so the Supports menu
starts at On. Change two of them, and the summary at the top counts your changes, +2 changes,
and a warning appears under the Profile menu: "Changing the filament or the profile clears your
2 changes." A change is measured from one profile, so it cannot carry over to another.

[Advanced settings](glossary.md#advanced-settings) is the view of every setting Orca Slicer
offers here, and the **Advanced settings** button under the quick changes opens it. Most prints
never need it. Open it when the quick changes do not cover what you want, such as a different
layer height for one print. Page 6 shows how to save such changes as a profile of your own.

On an H2S with a 0.8 mm nozzle, every built-in profile fails at the Preview step, as page 2 said:
set the **Supports** menu on this step to Off. [The Settings step](settings-step.md) covers every field and line of the
step.

## Layout

The Layout step shows the printer's build plate in 3D with every instance on it.

Parts arrive already lying the way PenguinSlicer judges best for printing, and spread over the
build plate. Most parts are modelled the way they sit in an assembly, which is rarely the way
they print, so this saves turning each one by hand. The status line at the top of the step says
whether everything fits, such as "✓ All 3 instances fit the plate."

What you can do here:

- Drag an instance to move it, or its round handle to turn it.
- Select an instance and its flat faces show as white patches. Click one to lay the instance on
  that face. Every instance of the part follows, so the copies print alike.
- Press **Arrange** to place every instance close together in the middle of the build plate. It
  never turns an instance.
- Press **Auto-orient** to lay instances their best way again.

![The Layout step after Arrange](picture:layout-step)

The placement rules are the slicer's own, so a layout the step passes is one that slices. Each
instance must sit at least 3 mm inside the build plate's edge, be no taller than the printer
prints, and keep its distance from every other instance: 12 mm with supports on, 5 mm with them
off, or 8 mm with a raft and supports off. A few printers also keep
[one corner of the plate empty](layout-step.md#placement-rules). When a rule is broken, the instances concerned turn red and the status line says what is
wrong. A message under the view says what to do, usually with a button that fixes it. **Next**
stays off until every rule holds. If there are more instances than fit, the message suggests
lowering some quantities and printing the rest later.

The question-mark button at the right of the toolbar opens the
[view tips](glossary.md#view-tips): how to look around, slide and zoom.
[The Layout step](layout-step.md) lists every control, key and rule.

Sam presses **Arrange**, then **Next**.

## Preview

Entering the Preview step slices the parts. PenguinSlicer sends your layout and settings to its
server, where Orca Slicer slices them. The slicing card shows the progress: a percentage, Orca
Slicer's stage, and the time taken. The card adds: "Slicing goes on if you step back; change the
plate and it starts again." There, the plate means your parts as you laid them out. Leaving the step, or
even closing the tab, does not stop the slice.

When it is done, the step shows the result:

- the print time and the grams of filament, large, as Orca Slicer worked them out;
- a line with the instances, the layers and how long slicing took;
- any warnings from the slicer, in amber;
- the layer preview: the sliced toolpaths in 3D, with a bar on the right to go through the
  layers. Four colours tell walls, infill, top and bottom surfaces, and supports, brim and raft apart;
  [The Preview step](preview-step.md) names them.

![The result with the layer preview](picture:preview-result)

Look through the layers before you send, especially at the first layers and wherever a part
overhangs. What you see is the file the printer will run.

The result is the [sliced file](glossary.md#sliced-file). PenguinSlicer keeps it on its server
for two hours after slicing, or for two hours after the last print of it ends, whichever is
later. After that the step says "This plate's slice has expired." and offers **Slice again**.
Your parts, layout and settings are still in the browser, so slicing again is one press and a
short wait.

If a slice fails, a red message says what went wrong and what to do, usually with a button that
takes you to the step that fixes it. Page 7 explains how PenguinSlicer reports problems.
[The Preview step](preview-step.md) lists every state of the slicing card and every failure.

Sam presses **Next**.

## Send

The Send step is for one decision: send the print to the printer now, or download the file.

![The Send step with a printer chosen](picture:send-printer-choice)

A card at the top lists what will be printed:

- **Printer**: the printer the parts were sliced for. With several printers it is the same menu as on the Settings step. If you
  choose a printer of another model, or one without the nozzle you sliced for, the step says
  what that means before anything happens, and offers the button that deals with it, such as
  slicing again for that printer.
- The instances by part, the print time and the filament.
- **Print from**: the [filament source](glossary.md#filament-source), meaning the spool the
  printer feeds from: the external spool or a slot of an AMS, Bambu Lab's automatic material
  system. PenguinSlicer chooses a spool of the right material when the printer reports one;
  when none matches, Send waits for you to choose. Choosing a spool of another material shows a warning but does not stop you,
  since you may know the label is wrong. A Prusa prints from one spool, so there is nothing to
  choose and this row is not there.

Before it lets you send, PenguinSlicer checks the nozzle the printer reports. Sam left the nozzle
as PenguinSlicer chose it, so it follows the printer: had someone swapped the nozzle since the
slice, PenguinSlicer would have sliced the parts again for the new one. A nozzle you pick yourself
on the **Nozzle** menu stays, and then **Send** stays off until the printer reports that nozzle.
[The Send step](send-step.md#the-nozzle) has the details.

Under the card, the last line asks you to check that the printer's build plate is clear and the
filament is loaded, and says that Send starts the print at once. That line is the only
confirmation. The printer cannot tell whether someone took the last print off its build plate,
so the check is yours.

![The plate-clear line above the Send button](picture:send-plate-clear)

The **Send** button reads Send to Shop H2S. Sam checks the printer, then presses it. The button
turns to Sending…, and a new card appears at the top of the step: the print card, which follows
the print until it ends. The next page is about it.

To download instead, open the menu with the small arrow at the end of the button and choose
**Download the sliced file**. The button then downloads in place of sending; press it to save
the file to your computer, for printing from Bambu Studio or Orca Slicer. For a Prusa the
file ends in `.gcode`, and you can copy it to the printer's SD card or USB drive. For a printer type
under For download, download is the only choice. [The Send step and the print card](send-step.md) covers every case.

## If the tab closes

Your work is kept in the browser as you go. Close the tab, close Onshape's right panel or reload
the page, and when you open PenguinSlicer again in the same browser, it opens where you were:

- with parts and no slice yet, on the step you were on;
- with a slice running or finished, on the Preview step, with a notification such as "Back where
  you were. Your plate was sliced and ready to send when you left.", meaning your parts;
- with a print going, on the Send step with its progress.

A newly opened tab takes up your most recent work if that work was used in the last 12 hours and
no other open tab holds it; otherwise it starts empty. Work left unused for 12 hours is dropped,
and a different person signing in on the same browser clears it. Your work does not follow you
to another computer or browser. A print, once sent, does not depend on the tab at all: it runs on
the printer, and everyone who can use the printer can see it.

## What comes next

The print is on its way. The next page shows how to follow it, stop it if something goes wrong,
and see how it ended.
