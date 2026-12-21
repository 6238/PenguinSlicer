# The Settings step

<!-- covers: screens step:settings -->

The Settings step decides how your parts are printed: which filament, on which printer and nozzle,
with which profile, and the few settings people most often change for one print. It is built for the
common case and stays short. Every other setting is one button away, in
[advanced settings](glossary.md#advanced-settings).

A few words first. A [filament](glossary.md#filament) is one material your
[Onshape group](glossary.md#onshape-group) prints with, such as PETG. A
[profile](glossary.md#profile) is a named set of slicing settings for one filament, such as
Structural or Draft. Both come from your Onshape group's configuration, which a user edits in the
[configuration area](glossary.md#configuration-area) behind the gear in the header.

A nozzle has a size, such as 0.4 mm or 0.6 mm, and a [nozzle flow](glossary.md#nozzle-flow):
standard, or [High Flow](glossary.md#high-flow) for a nozzle built to melt plastic faster. The two
flows need different settings, so PenguinSlicer slices for the flow as well as the size. A
[printer type](glossary.md#printer-type) is a model of printer with one nozzle size and flow, such as
a Bambu Lab H2S with a 0.6 mm High Flow nozzle.

## Filament, Printer, Nozzle and Profile

![The Settings step with PETG and the Structural profile chosen for the printer Shop H2S](picture:settings-step)

The four fields come in this order, one under the other, because each choice limits the next.

### Filament

The **Filament** menu lists your Onshape group's filaments by name, in alphabetical order. A
filament has no colour in PenguinSlicer, so two filaments of one material are told apart by their
names.

A filament that cannot be printed on the chosen printer and nozzle is greyed with "Not for this
printer". One that PenguinSlicer can no longer slice, because Orca's catalog no longer has it, is
greyed with "Can no longer be sliced". If no filament fits the printer, the step says, for example,
"None of this Onshape group's filaments fits Shop H2S. Add one with Add a filament in the
configuration." and Next is off.

Choosing another filament also chooses that filament's first profile.

New work starts on PETG with the Structural profile, while the configuration offers them and they
can be printed on the printer. Otherwise it starts on PETG's first profile that can be printed, or
else on the first filament by name that can.

### Printer

The **Printer** menu lists your Onshape group's printers that PenguinSlicer can send to, by name.
Each row has a line under the name with the printer's state and the nozzle fitted on it. The state
is the one the [printer-status icon](glossary.md#printer-status-icon) at the top right of the panel
shows, such as Free, Printing with its percentage and who sent the print, or Not connected. A printer
whose nozzle is not known reads "Nozzle not known". The nozzle line reads, for example, "Has a 0.6 mm
High Flow nozzle."

Under **For download**, the menu then lists each printer type your Onshape group added for download.
PenguinSlicer slices for these models but does not send to them: you download the
[sliced file](glossary.md#sliced-file), the file the printer runs, and print it yourself.

A printer the chosen filament cannot be printed on is greyed, with a line saying which filament it
is not for.

With only one printer and nothing for download, the field is a plain line, not a menu.

With no printer PenguinSlicer can send to, the field is called **Printer type** and lists every
printer type PenguinSlicer slices for, under one of these lines:

- "For a download. This Onshape group has no printer yet."
- "For a download. PenguinSlicer cannot send to this Onshape group's printers yet." Your Onshape
  group has printers, but none PenguinSlicer can send to.

Choosing a printer or printer type sets what the parts are laid out and sliced for: its plate size,
its height limit and its profiles. It also sets the nozzle to that printer's usual one. When the
plate size changes, the Layout step moves every [instance](glossary.md#instance) (one copy of a part
on the printer's plate) to keep the layout's place around the plate's centre.

### Nozzle

The **Nozzle** menu lists the chosen printer's nozzles, each by its size and flow. The nozzle fitted on the printer now is marked in green with the printer's name, or in grey as last
reported by the printer when the printer is not connected. If the printer has not reported its nozzle,
the menu says so, for example "Shop H2S has not reported its nozzle yet."

For a printer type, the menu lists the sizes and flows PenguinSlicer slices for on that model.
[Printer models and nozzles](printer-models.md#nozzle-sizes-and-flows) explains sizes and flows.

### Profile

The Profile menu lists the chosen filament's profiles by the names your Onshape group gave them. The
built-in PETG, for example, offers Structural, Pulley, Mount and Draft. Point at a profile in the
open menu to see what it is for.

A quiet grey line under Profile names the Orca print settings the profile starts from, for example
"Print settings: Orca's 0.24mm Balanced Quality @BBL H2S 0.6 nozzle, with Structural's changes."
Every profile chooses its layer thickness by its
[Layers](glossary.md#layers) (Thin, Medium or Thick), and PenguinSlicer picks the Orca print settings
of that thickness for the printer and nozzle. When Orca has no thinner or thicker settings for the
nozzle size, the line says so, for example "Orca has nothing thinner for a 0.2 mm nozzle. Thin prints
as Medium here."

Another grey line may say that a profile sets a filament setting for one flow only, for
example "Warm sets the nozzle temperature for a High Flow nozzle only. On a 0.6 mm standard nozzle it
prints Generic PETG's." The profile's change then does not apply on the nozzle you chose.

## The quick changes

Under the four fields are four menus for the settings most often changed for one print. A quick
change is a change like any other: it and advanced settings edit the same set of changes.

| Menu | Values | The setting in Orca |
|---|---|---|
| Infill | 10, 15, 20, 30, 40, 50, 90 and 100 % | Sparse infill density |
| Walls | 2, 3, 4, 5 and 6 | Wall loops |
| Supports | Off; On, which is tree supports placed automatically | Enable support |
| Brim | Auto, Off and Outer only | Brim type |

Each menu shows the value the parts will be sliced with: your change when there is one, otherwise the
profile's own value, which is not marked as a default. Setting a menu back to the profile's value
removes the change. When the profile's value, or a value set in advanced settings, is not one of the
menu's values, the menu shows it as an extra entry at the top. Point at a quick change to see which
setting it is in advanced settings, for example "Sparse infill density in advanced settings".

Every built-in profile has supports on, so with them the Supports menu starts at On, and Off is a
change.

Turning supports on or off changes how far apart instances must stand on the Layout step: 12 mm with
supports on and 5 mm with them off. Turning supports on after you arranged the parts moves nothing.
If instances are then too close, the Layout step says so and offers to arrange them again.

### Changing the filament or profile clears your changes

A change is a difference from one profile, and it means nothing against another. So choosing another
filament or profile clears every change. From your first change until they are cleared, one line
under the Profile menu warns you, for example "Changing the filament or the profile clears your 2
changes."

## The summary

![The plate summary's change details open under the pill, one line for each changed setting](picture:change-details)

From the Settings step on, three short lines under the header sum up what you are printing, the same
on every step:

1. The parts and instances, such as 2 parts · 3 instances.
2. The filament and the profile, such as PETG · Structural, followed by a pill that counts your
   changes, such as +2 changes, while there are any.
3. The printer or printer type and the nozzle chosen, such as Shop H2S · 0.6 mm High Flow nozzle, or
   Nozzle not known when no nozzle is chosen.

A name too long for its line is cut short with an ellipsis, and the whole name is its tooltip.

The pill's tooltip names the profile, for example "The settings changed from Structural". Press the
pill to open the change details: one line for each change, with its section, its name, your value
and the profile's value in brackets. A quick change is named in its own words. Press elsewhere, press
Escape or press the pill again to close it.

## The check of a profile

While the step is showing, PenguinSlicer asks the slicer (its server that runs Orca Slicer) to check the profile's changes against the
printer type and nozzle you chose. Some printers have lower limits than others, for example on how
fast the print head may accelerate. A value past the printer's limit gives one amber line, such as
"Structural sets Outer wall to 20000 mm/s². A Bambu Lab A1 takes at most 12000 mm/s². Choose
another nozzle or profile." (Outer wall is Orca's name for the outer wall's acceleration.)

Next is off until you choose another printer, nozzle or profile. A click on a later step's tab is
held, and the line under the tabs says that the Settings step comes first and why. If the check
cannot be made, for example because the server does not answer, Next stays on, since the slicer
checks the settings again when it slices.

## Advanced settings

While nothing is changed, the **Advanced settings** button stands alone under the quick changes. It
opens advanced settings, the view of every setting you can change, which covers the whole panel.
[Advanced settings](advanced-settings.md) describes it.

Once a setting is changed, a yellow changes box takes the button's place. Its heading says how many
settings changed and from which profile, for example 2 settings changed from Structural. Under it
come one line for each change, then the **Advanced settings** button. Each line is a link that opens advanced settings at that setting, with its section open and
the setting scrolled into sight and flashed. Its tooltip says so, for example "Open advanced settings
at Brim type". A filament setting's line ends with (filament) and opens the Filament tab. The box has
no way to clear every change; **Reset all** is in advanced settings.

## The H2S's 0.8 mm nozzle

Every built-in profile fails at the Preview step on the Bambu Lab H2S's 0.8 mm nozzle. Orca refuses
their supports on that nozzle, and every built-in profile has supports on. The Settings step does not
warn you about this: the failure shows only when you slice.

If you print on an H2S with a 0.8 mm nozzle, choose another nozzle, or use a profile with supports
off. [The built-in profiles](built-in-profiles.md#the-four-profiles) describes each built-in profile.

## Notifications on this step

- If the configuration changed and the filament or profile you chose is gone from it, another takes
  its place, and an amber notification names both, for example "PETG-CF is no longer in the
  configuration." and "The parts now use PETG · Structural."
- If the printer's type changes, for example because you chose another printer, and the filament
  cannot be printed on it, PenguinSlicer moves to the first filament that fits and says so, for
  example "PETG-CF cannot be printed on a Bambu Lab A1." with "The parts now use PETG · Structural."
- If the printer your parts were for was removed by another user, the parts move to the next printer
  by the same rules as new work, and the Layout step says who removed it.
- A part that arrives after you left the Parts step is named in a notification here: it joins the
  layout on the Layout step.
