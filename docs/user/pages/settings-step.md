# The Settings step

<!-- covers: screens step:settings -->

On the Settings step you choose how your parts are printed: on which printer, nozzle and build plate, in which
[filament](glossary.md#filament), with which
[profile](glossary.md#profile), and the few settings people most often change for one print. Every
other setting is one button away, in [advanced settings](glossary.md#advanced-settings). The
filaments and profiles on offer come from the [configuration](glossary.md#configuration) the printer
belongs to, which anyone who can use the printer can change in the
[configuration area](glossary.md#configuration-area) behind the gear in the header.

## Printer, Nozzle, Build plate, Filament and Profile

![The Settings step with PETG and the Structural profile chosen for the printer Shop H2S](picture:settings-step)

The five fields come in this order, one under the other. A choice can change the fields below it. The only
field above it that it can change is **Build plate**, when the filament you choose cannot be printed on
the build plate chosen.

### Printer

The **Printer** menu lists all the printers you can use that PenguinSlicer can send to, whichever document
is open: those of each [Onshape group](glossary.md#onshape-group) you belong to, and those of
[Only me](glossary.md#only-me), your own configuration. Each configuration's printers stand under
its name. If you belong to no Onshape group, there are no such headings.

![The Printer menu open, with the printers under the name of their configuration](picture:printer-menu)

Each row has a line under the name with the printer's state and the nozzle fitted on it, such as
Free · 0.4 mm standard nozzle. The state
is the one the [printer-status icon](glossary.md#printer-status-icon) at the top right of the panel
shows, such as Free, Printing with its percentage and who sent the print, or Not connected. A nozzle
is named by its size and its [nozzle flow](glossary.md#nozzle-flow), standard or
[High Flow](glossary.md#high-flow), since the two flows need different settings. A printer whose
nozzle is not known reads "Nozzle not known".

After a configuration's printers, the menu lists each [printer type](glossary.md#printer-type) added
to that configuration for download, marked **For download**. PenguinSlicer slices for these but does not send to
them: you download the [sliced file](glossary.md#sliced-file) and print it yourself.

With only one printer and nothing for download, the field is a plain line, not a menu.

New parts start on a printer PenguinSlicer can send to, picked in this order: the printer you last
sent a print to, from any document and on any computer, if it is still listed; otherwise the first
printer in the menu that is connected; otherwise the first printer in the menu; with
no printer, the first printer type for download; and with none of those, an H2S with a 0.6 mm
High Flow nozzle.

With no printer PenguinSlicer can send to, the field is called **Printer type** and lists every
printer type PenguinSlicer slices for, under one of these lines:

- "For a download. You have no printer yet."
- "For a download. PenguinSlicer cannot send to your printers yet." You have printers, but none
  PenguinSlicer can send to.

Choosing a printer or printer type sets what the parts are laid out and sliced for: its plate size,
its height limit and its profiles. It also chooses the nozzle for you, as [Nozzle](settings-step.md#nozzle)
below says. When the
plate size changes, the Layout step moves every [instance](glossary.md#instance) so that the layout
keeps its place around the plate's centre.

Your parts stay when you choose another printer. They are laid out and sliced again when the new
printer needs it. The Filament and Profile menus then offer the filaments and profiles of the
configuration that printer belongs to. A filament and a profile of the same name stay chosen, with your
changes. When there is none, PenguinSlicer chooses one, and a line under Profile says so until your next choice:

- "Home P1P has no Structural profile for PETG.", then the name of the profile chosen.
- "Home P1P has no PLA set up." with "PETG and Structural are chosen."

You can switch between a Bambu Lab printer and a Prusa with any filament that works on both, such as the
built-in PETG, PLA and G-Flex PETG ([Filaments on a Prusa](filaments-and-profiles.md#filaments-on-a-prusa)).
Orca's print settings, the temperatures and the build plate
become those of the printer you choose, so the parts are laid out on its plate, 250 × 210 mm for a Prusa
MK3S+, and sliced again.

### Nozzle

The **Nozzle** menu lists the chosen printer's nozzles, each by its size and flow. The nozzle fitted
on the printer now is marked in green with the printer's name. When the printer is not connected,
the nozzle it last reported is marked in grey. If the printer has not reported its nozzle,
the menu says so, for example "Shop H2S has not reported its nozzle yet."

When you choose a printer, and when new parts start on one, PenguinSlicer chooses the nozzle for you:
the one the printer reports fitted. A nozzle chosen this way follows what the printer reports:

- If the printer has not reported its nozzle yet, PenguinSlicer takes the first nozzle listed for it
  in the configuration area for now (with none listed, the first PenguinSlicer slices for on that
  model), and changes to the fitted nozzle when the printer reports it.
- If someone swaps the nozzle later, the nozzle chosen changes with the printer's next report.
- If PenguinSlicer does not slice for the fitted nozzle on that model, it keeps one it does slice
  for, and the Send step says which nozzle to fit.

Parts already sliced for the earlier nozzle are then sliced again for the new one. On the Send step,
PenguinSlicer takes you back to the Preview step to do it.

A nozzle you pick on the **Nozzle** menu yourself stays, whatever the printer reports, until you
choose another printer. If the printer then reports another nozzle, Send stays off and the Send step
says which nozzle to fit ([The nozzle](send-step.md#the-nozzle)). Choosing another printer on the Send
step keeps the nozzle chosen in the same way.

For a printer type, the menu lists the sizes and flows PenguinSlicer slices for on that model.
[Printer models and nozzles](printer-models.md#nozzle-sizes-and-flows) explains sizes and flows.

### Build plate

The **Build plate** menu lists the removable plates you can print these parts on: those the printer
takes and the filament supports. Choose the one on your printer. PenguinSlicer cannot see which one
that is.

| Build plate | What PETG, PLA and ABS print on |
|---|---|
| Textured PEI | All three |
| Smooth PEI or High Temp | All three |
| Engineering | PETG and ABS, and PLA on an H2S or a P2S |
| Cool | PLA, on a P1P, P1S, X1, X1 Carbon, X1E or A1 |
| Textured Cool | None, until you give the filament a temperature for it |
| Cool SuperTack | PETG and PLA |

The build plate you choose sets the bed temperature, since each filament has its own temperature for each
build plate. It also sets the height of the first layer: Textured PEI gets a small correction that the
others do not. When you send the print, PenguinSlicer tells the printer which build plate to
expect. Bambu Lab's Textured PEI has been printed on from PenguinSlicer, and the others not yet, so look closely at
your first print on one.

New parts start on Textured PEI. Once you choose another build plate, this browser remembers it for
that printer, and your next parts there start on it.

If the build plate chosen does not go with the printer, filament or temperatures you then choose,
PenguinSlicer chooses Textured PEI, or the first one in the menu when the filament does not support that either. A line
under Profile says why, and which build plate is chosen now, until your next choice:

- "Home P1P does not take the Cool build plate."
- "PETG cannot be printed on the Cool build plate."

To change a temperature, or to use a build plate the menu leaves out, open
[advanced settings](glossary.md#advanced-settings) and its **Filament** tab. Each build plate has a
temperature for the first layer and one for the other layers, and a build plate whose temperature is 0
is left out of the menu.

A Prusa has no **Build plate** menu, since Orca's settings for a Prusa are the same on every sheet.

### Filament

The **Filament** menu lists the filaments of the configuration the chosen printer belongs to, by name, in
alphabetical order. The name of the configuration is the heading of the open menu when you have more than one. A
filament has no colour in PenguinSlicer, so two filaments of one material are told apart by their
names.

A filament that cannot be printed on the chosen printer and nozzle is greyed with "Not for this
printer". One that PenguinSlicer can no longer slice, because PenguinSlicer's [catalog](glossary.md#catalog) no longer has it, is
greyed with "Can no longer be sliced". If no filament fits the printer, the step says, for example,
"None of the filaments in this configuration fits Shop H2S. Add one with Add a filament in the
configuration." and Next is off.

Choosing another filament also chooses that filament's first profile.

New parts start on PETG with the Structural profile. If the configuration no longer offers that
pair, or the printer cannot print it, they start on PETG's first profile that the printer can print.
Failing that, they start on the first filament by name that it can.

### Profile

The Profile menu lists the chosen filament's profiles by the names given to them in the configuration,
with the name of the configuration as its heading when you have more than one.
Point at a profile in the open menu to see what it is for.

The built-in PETG offers four:

- Structural, for brackets, bearing blocks and other parts that carry load;
- Pulley, for pulleys, gears and sprockets, where the teeth must be true;
- Mount, for stiff mounts with room for inserts;
- Draft, for a quick check of shape and fit, with the least filament.

On a large part, the choice can double the print time. Use Draft while the design is still changing,
and Structural for parts that really carry load. Look closely at your
first print with each. [The built-in profiles](built-in-profiles.md#the-four-profiles) gives the reasons behind each.

A quiet grey line under Profile names the Orca print settings the profile starts from, for example
"Print settings: Orca's 0.24mm Balanced Quality @BBL H2S 0.6 nozzle, with Structural's changes."
Each profile sets its layer height through its [Layers](glossary.md#layers): Thin, Medium or Thick.
PenguinSlicer then picks Orca's print settings of that layer height for the printer and nozzle. Thin
gives the truest outlines and takes longest; Thick is for a quick check; Medium suits most parts. In
PETG, thick layers print only a little faster, because the printer can melt the plastic only so fast
([The flow limit](built-in-profiles.md#the-flow-limit)). When Orca has no thinner or thicker settings
for the nozzle size, the line says so, for example "Orca has nothing thinner for a 0.2 mm nozzle.
Thin prints as Medium here."

Another grey line may say that a profile sets a filament setting for one flow only, for
example "Warm sets the nozzle temperature for a High Flow nozzle only. On a 0.6 mm standard nozzle it
prints Generic PETG's." The profile's change then does not apply on the nozzle you chose.

## The quick changes

Under the five fields are four menus for the settings most often changed for one print. A quick
change is a change like any other: it and advanced settings edit the same set of changes.

| Menu | Values | The setting in Orca |
|---|---|---|
| Infill | 10, 15, 20, 30, 40, 50, 90 and 100 % | Sparse infill density |
| Walls | 2, 3, 4, 5 and 6 | Wall loops |
| Supports | Off; On, which is tree supports placed automatically | Enable support |
| Bed adhesion | Auto, Brim, Raft and Off | Brim type, or Raft layers for Raft |

Each menu shows the value the parts will be sliced with: your change when there is one, otherwise the
profile's own value, which is not marked as a default. Setting a menu back to the profile's value
removes the change. When the profile's value, or a value set in advanced settings, is not one of the
menu's values, the menu shows it as an extra entry at the top. Point at a quick change to see which
setting it is in advanced settings, for example "Sparse infill density in advanced settings".

Every built-in profile has supports on, so with them the Supports menu starts at On, and Off is a
change.

Turning supports on or off changes how far apart instances must be on the Layout step: 12 mm with
supports on, and with them off 5 mm, or 8 mm with a [raft](settings-step.md#bed-adhesion). Turning supports on after you arranged the parts moves nothing.
If instances are then too close, the Layout step says so and offers to arrange them again.

### Bed adhesion

Bed adhesion is what the printer adds round or under a part to hold it on the build plate.

| Entry | What is printed |
|---|---|
| Auto | Orca Slicer decides whether a part gets a brim, and how wide. Every built-in profile starts here. |
| Brim | A brim round every instance: a flat rim, one layer thick, joined to the edge of the part's first layer. You trim it off after the print. |
| Raft | A raft under every instance: three printed layers, reaching about 3.5 mm past the part on every side. The part is printed on top of it, and you pull the raft off after the print. |
| Off | Neither. |

A brim adds area round a part that already has a flat face on the build plate. A raft gives the
whole part a wider base, so it suits a small part that has little of its own to hold on with. A raft
costs more filament and time, and the face of the part that lay on it comes out rougher than a face
printed on the build plate. No raft has been printed with PenguinSlicer's settings yet, so look
closely at your first one: whether the part holds, and how the raft comes off.

A part never gets both, because Orca Slicer draws no brim beside a raft.

Choosing Raft sets two or three settings together, and each has its own line in the changes box: the
number of raft layers, the gap between the raft and the part, and on a 0.8 mm nozzle the width of a
support's tip. The gap is the one your profile leaves between a support and the part. If you choose
another nozzle afterwards, PenguinSlicer sets the gap and the tip again for that nozzle. A gap or a
tip that you or the profile set is left alone. Choosing another entry takes back what Raft set. For a
raft that comes off too hard, set Raft contact Z distance a little larger in advanced settings.

A raft changes two figures on the Layout step. Instances must be 8 mm apart with supports off,
because each raft is wider than its part. A part may also be a little less tall, 1 to 2 mm on most
nozzles, because the raft lifts it. Turning the raft on after you arranged the parts moves nothing;
if instances are then too close, the Layout step says so.

### Changing the filament or profile clears your changes

A change is measured from one profile, so it cannot carry over to another. Choosing another filament
or profile therefore clears every change. From your first change until they are cleared, one line
under the Profile menu warns you, for example "Changing the filament or the profile clears your 2
changes."

## The summary

![The plate summary's change details open under the pill, one line for each changed setting](picture:change-details)

Three short lines under the header sum up what you are printing, the same on every step:

1. The parts and instances, such as 2 parts · 3 instances.
2. The filament and the profile, such as PETG · Structural, followed by a pill that counts your
   changes, such as +2 changes, while there are any.
3. The printer or printer type, the nozzle and the build plate chosen, such as Shop H2S · 0.6 mm High
   Flow nozzle · Textured PEI, or Nozzle not known when no nozzle is chosen. A Prusa has no build plate there.

A filament or profile name too long for its line is cut short with an ellipsis, and the whole name is its
tooltip. The third line goes on to a second one when it is long.

The pill's tooltip names the profile, for example "The settings changed from Structural". Press the
pill to open the change details: one line for each change, with its section, its name, your value
and the profile's value in brackets. A quick change is named in its own words. Press elsewhere, press
Escape or press the pill again to close it.

## The check of a profile

While the step is showing, PenguinSlicer asks its slicer to check the profile's changes against the
printer type and nozzle you chose. Some printers have lower limits than others, for example on how
fast the print head may accelerate. A value past the printer's limit gives one amber line, such as
"Structural sets Outer wall to 20000 mm/s². A Bambu Lab A1 takes at most 12000 mm/s². Choose
another nozzle or profile." (Outer wall is Orca's name for the outer wall's acceleration.)

Next is off until you choose another printer, nozzle or profile. The later steps' tabs do not open
either, and the line under the step tabs says that the Settings step comes first and why. If the check
cannot be made, for example because the server does not answer, Next stays on, since the slicer
checks the settings again when it slices.

## Advanced settings

While nothing is changed, the **Advanced settings** button is alone under the quick changes. It opens
advanced settings, which covers the whole panel and holds every setting you can change.
[Advanced settings](advanced-settings.md) describes it.

Once a setting is changed, a yellow changes box takes the button's place. Its heading says how many
settings changed and from which profile, for example 2 settings changed from Structural. Under it
come one line for each change, then the **Advanced settings** button. Each line is a link that opens
advanced settings at that setting, with its section open and the setting scrolled into sight and
flashed. Its tooltip says so, for example "Open advanced settings
at Brim type". A filament setting's line ends with (filament) and opens the Filament tab. The box has
no way to clear every change; **Reset all** is in advanced settings.

## The H2S's 0.8 mm nozzle

Every built-in profile fails at the Preview step on the Bambu Lab H2S's 0.8 mm nozzle. Orca refuses
their supports on that nozzle, and every built-in profile has supports on. The Settings step does not
warn you about this: the failure shows only when you slice.

To print on an H2S with a 0.8 mm nozzle, set the **Supports** menu on this step to Off. That is
enough: the same profiles slice on that nozzle with supports off. For a part that needs supports,
set **Bed adhesion** to Raft and leave Supports on: Raft also widens the support tips, which is what
Orca asks for there. Or slice the part for another nozzle. A profile of your own with
supports off slices on the 0.8 mm nozzle too.
[The built-in profiles](built-in-profiles.md#the-four-profiles) describes each built-in profile.

## Notifications on this step

- If the configuration changed and the filament or profile you chose is gone from it, another takes
  its place, and an amber notification names both, for example "PETG-CF is no longer in the
  configuration." and "The parts now use PETG · Structural."
- If the printer's type changes, for example because you chose another printer, and the filament
  cannot be printed on it, PenguinSlicer moves to the first filament that fits and says so, for
  example "PETG-CF cannot be printed on a Bambu Lab A1." with "The parts now use PETG · Structural."
- If the printer your parts were for was removed by another user, the parts move to the next printer
  by the same rules as new work ([Printer](settings-step.md#printer) above), and the Layout step says
  who removed it.
- A part that arrives after you left the Parts step is named in a notification here: it joins the
  layout on the Layout step.
