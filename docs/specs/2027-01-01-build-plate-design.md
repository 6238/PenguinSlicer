# The build plate a slice is for

Written Fri 2027-01-01. The build plate is the removable plate in the printer that parts are
printed on. The Settings step lets the user choose it, the slice is made for it, and the printer is
told to expect it.

Each fact below is marked: **seen** in a real slice or file, **read** in the pinned Orca 2.4.2's
source, profiles or program, or **believed**.

## What the user sees

- The Settings step has a menu **Build plate** in the row of Printer and Nozzle. It lists the build
  plates that the printer takes and the filament supports. A new plate starts on Textured PEI, or on
  the build plate the user last chose for that printer in this browser.
- When a change of printer, filament or temperature leaves the chosen build plate unsupported,
  Textured PEI is chosen, and a message under Profile says which build plate went, why, and what is
  chosen now, until the next choice. Away from the Settings step a notification says it. If the filament does not support Textured PEI either, the first supported one is chosen.
- A change of build plate after a slice makes the slice out of date, as a change of nozzle does. The
  summary on the Preview step and the Send step name the build plate beside the printer and the nozzle.
- A printer whose profiles make no difference between build plates has no menu and names none. Every
  Prusa is one.

## The build plates

| Name on the screens | Word between components | Orca's name (`curr_bed_type`) | The filament's temperatures |
|---|---|---|---|
| Textured PEI | `textured_plate` | Textured PEI Plate | `textured_plate_temp` |
| Smooth PEI or High Temp | `hot_plate` | High Temp Plate | `hot_plate_temp` |
| Engineering | `eng_plate` | Engineering Plate | `eng_plate_temp` |
| Cool | `cool_plate` | Cool Plate | `cool_plate_temp` |
| Textured Cool | `textured_cool_plate` | Textured Cool Plate | `textured_cool_plate_temp` |
| Cool SuperTack | `supertack_plate` | Supertack Plate | `supertack_plate_temp` |

Each temperature has a second setting for the first layer, with `_initial_layer` at its end. The names
on the screens are those advanced settings already gives these temperatures. Orca's names and the
settings are read in `PrintConfig.cpp`. Each word is what Orca writes as `bed_type` in the sliced
file's `Metadata/plate_1.json` (seen for all six on a P1P).

**What a printer takes.** Orca's printer models name what they do not take (`not_support_bed_type`,
read): the A1 mini takes neither Cool nor Engineering; the H2S, the P2S and the H2D take neither
Cool nor Textured Cool; the P1P, P1S, X1, X1 Carbon, X1E and A1 take all six. Every Bambu Lab model's
default is Textured PEI. No Prusa profile reads the build plate, and the two slices of a Prusa MK4S for
two build plates hold the same bed temperatures and no height correction (seen).

**What a filament supports.** Orca refuses a build plate whose temperature is 0: "Cool Plate does not
support filament 1" (seen for Generic PETG on Cool and Generic ABS on Cool SuperTack). A build plate is
offered when the filament profile, with the changes of the user's profile and the plate's, states both
of its temperatures and neither is 0. No Bambu Lab filament profile states a temperature for Textured
Cool; Orca then heats it to 40 °C for every filament (seen), which is no statement of support, so
Textured Cool is offered only where the user has set its temperatures. Textured PEI is offered unless
one of its temperatures is 0.

**What it changes in a slice.** Seen with Generic PETG, 0.4 mm nozzle:

| | Bed temperature | Height correction (`G29.1 Z`) |
|---|---|---|
| P1P, Textured PEI | 80 °C | −0.04 mm |
| P1P, Smooth PEI or High Temp | 80 °C | none |
| P1P, Engineering | 70 °C | none |
| P1P, Cool SuperTack | 70 °C | none |
| H2S, Textured PEI | 70 °C | −0.01 mm |
| H2S, Smooth PEI or High Temp, Engineering, Cool SuperTack | 70 °C | none |

The H2S's start G-code also gives its command `M972` other values for Textured PEI (seen). What that
command checks is not known.

## Between the components

One field, `build_plate`, carries one of the six words. Left out, it means Textured PEI, so an older
page, an older slice service, an older sliced file and an older printer connector go on as they are.

- **The catalog.** Each printer type and nozzle lists `build_plates`, the words its printer takes; a
  Prusa has no such field. Each filament profile of `POST /catalog/entries` carries `build_plates`:
  for each word it states temperatures for, the first layer's and the other layers'. A page that finds
  no list shows no menu and sends no build plate.
- **The plate configuration** carries `build_plate` only for another build plate than Textured PEI.
  A stored slice for Textured PEI so stays up to date. The slice service refuses a word it does not
  know (`slice.bad_plate_configuration`), and a build plate the printer does not take or the filament does
  not support (`slice.profiles_not_offered`).
- **The sliced file's summary** says `build_plate` for every Bambu Lab printer. The front server gives
  it to the relay with what else the plate needs.
- **The relay and the printer connector** list the ability `build_plate`. A delivery job carries the
  word when it is not Textured PEI, and the connector writes it as `bed_type` in the start command.
  A connector without the ability prints Textured PEI as before; another build plate is refused for it
  before the send, with the remedy to restart the printer connector.

That the start command takes the same six words is **believed**: a real printer has taken
`textured_plate`; the others are read from the function in Orca's program that writes the sliced
file's `bed_type`. What a printer does when the build plate it detects is another one is not known here.

## Where the choice is kept

The plate kept in the browser holds its build plate; one without the field is for Textured PEI. The
browser also keeps the last build plate the user picked for each printer. Only a pick of the user's is
remembered: a build plate chosen in place of an unsupported one is not.

On the Send step a change of printer keeps the build plate of the sliced file when the new printer is
of the same printer type and nozzle, so the sliced file can be sent as it is. For another printer type it is
kept too, and where the new printer does not take it or the filament does not support it, the step says
so and offers Change settings.

## The temperatures

Every temperature above is already in the table of settings, for a profile and for a plate, and none
was added. A user who changed a Textured PEI temperature gets it on Textured PEI and not on another
build plate.

## What stays open

Reading which build plate the printer detected is in
[the plan's Known future work](../plans/penguin-slicer-plan.md#the-build-plate-the-printer-detected).
