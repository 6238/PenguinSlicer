# Polymaker G-Flex PETG as a filament: design

The backlog entry is "Profiles for the filaments the owner has, and a better PLA profile"
under [Known future work](../plans/penguin-slicer-plan.md#known-future-work). This design
takes Polymaker G-Flex PETG out of it. The research behind the figures is
[A filament profile for Polymaker G-Flex PETG on the H2S](../research/2026-12-13-g-flex-petg-profile.md).

Terms. An **Orca filament profile** is a filament profile the profile catalog takes from the
pinned Orca's own profiles, as every filament profile of the catalog is today. An **own
filament profile** is a filament profile PenguinSlicer writes itself: an Orca filament
profile it names as its **parent**, and the settings it replaces in it. The **G-Flex
filament profile** is the first own filament profile, `Polymaker G-Flex PETG @BBL H2S`. A
**configuration profile** is what the Profile menu offers (Structural, Draft): a name, a
filament profile, an Orca process profile and replaced process settings.

Five choices are the owner's and are set out with their backing:
[one configuration profile or two](#open-choice-one-configuration-profile-for-g-flex-petg-or-two),
[how the Send step tells the G-Flex spool](#open-choice-how-the-send-step-tells-the-g-flex-spool),
[the flow limit of the first G-Flex prints](#open-choice-the-flow-limit-of-the-first-g-flex-prints),
[a filament profile for Polymaker PETG](#open-choice-a-filament-profile-for-polymaker-petg) and
[a warning for a nozzle the vendor advises against](#open-choice-a-warning-for-a-nozzle-the-vendor-advises-against).

## What a user sees

- **The Settings step's Filament menu** of a group on the built-in default offers a third
  filament, "G-Flex PETG", after PETG and PLA. Picking it picks its first configuration
  profile.
- **A plate sliced with it** prints at 245 °C on a 70 °C bed. The sliced file's result
  names the filament profile "Polymaker G-Flex PETG" and the material PETG.
- **The Send step** lists the printer's filament sources as it does today; which one it
  preselects is
  [the second open choice](#open-choice-how-the-send-step-tells-the-g-flex-spool).
- A group with a saved configuration of its own sees no change until it adds the filament
  to its document; the name to write there is `Polymaker G-Flex PETG @BBL H2S`.

## Own filament profiles in the profile catalog

The profile catalog holds every Orca filament profile that fits a printer of the H2S
family, and every own filament profile. A plate configuration, a group's configuration and
the table of settings name an own filament profile exactly as they name an Orca one: by its
name. Nothing outside the slice service can tell the two kinds apart, and nothing needs to.

An own filament profile is one hand-written file in a folder of the slice service kept
apart from what is generated (*proposed:* `slice/src/penguin_slice/profiles/own/filament/`).
It holds:

- its name, in Orca's form (`<filament> @BBL H2S`);
- its parent, an Orca filament profile of the catalog;
- the printers it fits, each a printer of the catalog that its parent also fits;
- the settings it replaces, each in the parent's own form: a plain value where the parent
  holds a plain value (`filament_id`), and otherwise a list of as many entries as the
  parent's;
- where its figures come from (a link and a date), for the reader of the file.

The script that builds the catalog writes each own filament profile into the catalog as its
parent's flattened profile with the replaced settings, the name and the printers it fits
written over it, and lists it in the catalog's index beside the Orca filament profiles. The
folder of own filament profiles is an argument of the build, so a test that builds a
catalog from a made-up tree gives its own folder or none. The rules:

- A replaced setting must be a setting of the parent's flattened profile. A setting the
  parent does not hold fails the build with the setting's name. The pinned Orca ignores a
  setting it does not know without a word (seen Sun 2026-12-13: 30 settings of Polymaker's
  preset, all of Bambu Studio 2.7, left no trace in the sliced file), so an unknown name
  would otherwise be a silent misspelling.
- A replaced setting's value of another form or length than the parent's fails the build.
- A replaced setting whose value equals the parent's fails the build: the file holds
  differences only.
- An own filament profile's name must not be an Orca filament profile's name, and its
  `filament_id` must not be an Orca filament profile's id. Either fails the build
  ([New entities and identifiers](#new-entities-and-identifiers)).
- A parent that is missing, or a printer the parent does not fit, fails the build.

The catalog as checked in is still exactly what the script writes: the real-Orca suite's
check that the checked-in catalog matches the installed Orca covers the own filament
profiles with the rest, and taking a new Orca version rebuilds them over the new parent. A
new Orca version in which a replaced setting is gone, has changed its form, or has taken
the own value as its own fails the build at that setting, which is the moment to look at it.

## The G-Flex filament profile

Parent: `Generic PETG @BBL H2S`. Fits `Bambu Lab H2S 0.4 nozzle` (the one Polymaker's
preset names) and `Bambu Lab H2S 0.6 nozzle` (the one the built-in default prints with; no
source prints G-Flex PETG through it, so a test print is its only proof). The parent also
fits the 0.8 mm nozzle; the G-Flex filament profile does not.

A value in square brackets holds the standard nozzle's value first and the High Flow
nozzle's second, as the parent holds it. The catalog slices with the High Flow value.

| Setting | Parent | G-Flex filament profile |
|---|---|---|
| `nozzle_temperature` | [255, 255] | [230, 245] |
| `nozzle_temperature_initial_layer` | [255, 255] | [230, 245] |
| `nozzle_temperature_range_high` | 270 | 240 |
| `filament_max_volumetric_speed` | [12, 12] | [12, 24] |
| `filament_flow_ratio` | [0.95, 0.95] | [1, 0.95] |
| `filament_retraction_length` | [0.4, 0.4] | [1, 0.4] |
| `filament_wipe` | [1, 1] | [nil, 1] |
| `fan_min_speed` | 40 | 10 |
| `overhang_fan_speed` | 90 | 100 |
| `additional_cooling_fan_speed` | 0 | 50 |
| `slow_down_layer_time` | 12 | 4 |
| `filament_density` | 1.27 | 1.25 |
| `temperature_vitrification` | 70 | 90 |
| `supertack_plate_temp` | 70 | 60 |
| `supertack_plate_temp_initial_layer` | 70 | 60 |
| `filament_prime_volume` | 45 | 50 |
| `filament_tower_ironing_area` | 4 | 8 |
| `filament_velocity_adaptation_factor` | 1 | 0.5 |
| `hole_coef_2` | -0.008 | -0.0042 |
| `hole_coef_3` | 0.23415 | 0.2006 |
| `hole_limit_min` | 0.088 | 0.09 |
| `hole_limit_max` | 0.22 | 0.2 |
| `counter_coef_2` | 0.008 | 0.0058 |
| `counter_coef_3` | -0.041 | 0.0107 |
| `counter_limit_min` | -0.035 | 0.01 |
| `counter_limit_max` | 0.033 | 0.15 |
| `impact_strength_z` | 10 | 10.6 |
| `filament_cost` | 30 | 24.99 |
| `filament_vendor` | Generic | Polymaker |
| `filament_id` | `GFG99` | `PMPE20` |

**Where the figures come from.** Polymaker publishes two sources that disagree in places:
its preset `Polymaker G-Flex PETG @BBL H2S` for Bambu Studio (commit `43695958` of its
preset repository, MIT licence), which holds a value for each nozzle kind, and its product
page, which warns that a High Flow nozzle weakens the bond between layers. The rule here:
every value is the preset's, except where the preset goes past the page in the direction
the page's warning is about. That changes two settings:

- **The flow limit through the High Flow nozzle is 24 mm³/s, the page's figure, not the
  preset's 40.** A lower flow keeps the melt longer in the nozzle.
- **The fan's most speed stays the parent's 90 percent, the page's figure, not the
  preset's 100.** More fan cools a layer before the next bonds to it. (So `fan_max_speed`
  is not a replaced setting.)

The 245 °C of the preset is above the page's range of 230 to 240 °C and is kept: more heat
is the direction that helps the bond, and it is Polymaker's own answer for this nozzle. The
profile's own range still ends at 240 °C, as in the preset. The pinned Orca checks that
range only between two filaments of one plate, so one filament at 245 °C raises no warning
(read in its source, and seen Sun 2026-12-13).

**What is left out of the preset.** `slow_down_min_speed`: the pinned Orca holds one value
for it, not one for each nozzle kind, and the preset's High Flow value, 20, is the parent's.
And 33 settings the parent does not hold: 30 are Bambu Studio 2.7's, which the pinned Orca
does not know, and three it knows, two at Orca's own defaults (`enable_overhang_bridge_fan`,
`filament_cooling_before_tower`) and `filament_change_length` (4 against Orca's 10), which
acts at a change of extruder, and the H2S has one.

**What the replaced settings do, beyond the obvious.** `temperature_vitrification` 90
changes nothing in what the H2S does: the pinned Orca's start code acts on it only at
50 °C or below. `filament_wipe` "nil" means the printer profile's own wipe, which is on.
`additional_cooling_fan_speed` 50 runs the fan at the side of the chamber at half speed.

## The built-in default configuration

The built-in default gains a third filament after PLA: name "G-Flex PETG", colour
`#9aa0a6`, its configuration profiles those of
[the first open choice](#open-choice-one-configuration-profile-for-g-flex-petg-or-two),
each on the G-Flex filament profile and the printer of the document. PETG stays the first
filament and Structural its first configuration profile, so a plate sliced with the default
and no choice is unchanged.

## The table of filament profile names

The table gains `"PMPE20": "Polymaker G-Flex PETG"`, written from the catalog as the rest
are. The relay names a spool by it when a printer reports that id. No printer is known to:
the H2S's list of filaments has no entry for G-Flex PETG, and the spool in the AMS reported
Generic PETG's id (seen Sun 2026-12-13).

## The send's line in the log

The relay's line `send` gains `print_from`, the filament source the send named, as the
delivery job's record already holds it. Today no line written at a send holds it, so which
spool a print was sent to can be read only from the printer's messages afterwards. It is a
unit and a slot number: nothing secret, and the design changes no security rule.

## New entities and identifiers

- **An own filament profile** is a new kind of thing in the profile catalog. Its identity
  is its name, as for every profile of the catalog; saved group configurations and plate
  configurations hold that name.
- **The name `Polymaker G-Flex PETG @BBL H2S` and the id `PMPE20` are Polymaker's**, taken
  so that a spool a printer one day reports as `PMPE20` is named rightly, and so that the
  file can give way to Orca's own. If a later Orca ships this profile, the build fails on
  the name and the id. The answer then is to delete the own file when Orca's values are
  acceptable: the name is the same, so every saved document keeps working. Keeping the own
  values instead needs a new name, and a saved group configuration that names the old one
  becomes invalid, which gives that group the built-in default until its document is edited
  (the configuration contract's rule for an invalid document). That is the one rename
  story, and it is the reason to prefer deleting.
- The id rule is "not an Orca filament profile's id", not "unique": the catalog already
  holds one id in several files (Generic PETG for the 0.2 mm nozzle is a file of its own
  with `GFG99`), and its real rule is one id, one short name.

## Open choice: one configuration profile for G-Flex PETG, or two

**What it is.** The configuration profiles the Profile menu offers once "G-Flex PETG" is
picked. Each costs one entry in the built-in default and one slice in the real-Orca suite.
A configuration profile cannot change a filament setting, so every one of G-Flex PETG's
prints at the same temperature, fan and flow limit.

**Today.** PETG has four configuration profiles (Structural, Pulley, Mount, Draft) and PLA
one (Standard). None of PETG's has been printed in G-Flex PETG. The two in question:

| Configuration profile | Layer | Walls | Infill | Top and bottom layers |
|---|---|---|---|---|
| Structural | 0.24 mm | 6 | 40% gyroid | 5 and 5 |
| Draft | 0.30 mm | 2 | 10% lightning | the process's top, 2 bottom |

Structural's process asks for more flow on its inner walls and infill than any PETG
profile gives it (about 45 mm³/s), so there the filament's flow limit sets the speed; what
that does to a whole part is measured under
[the flow limit of the first G-Flex prints](#open-choice-the-flow-limit-of-the-first-g-flex-prints).

**The options.**

1. **One, Structural, with PETG's Structural settings.** A user who picks G-Flex PETG gets
   it with no second choice, as with PLA. The part is as tough as the material allows,
   which is what the material is bought for. A user who wants a quick check of shape slices
   the plate with PETG's Draft and prints it from an ordinary PETG spool: the shape is the
   same and the filament cheaper.
2. **Two, Structural and Draft.** A user can print a quick G-Flex PETG part without
   changing the filament. With 2 walls and 10% lightning infill it bends and breaks nothing
   like the real part, so it checks shape and fit only, which ordinary PETG's Draft already
   does. It does show whether the filament prints at all, on a small part, with a quarter
   of the plastic.
3. **Two, Structural and one made for bending** (few walls, low gyroid infill, more top and
   bottom layers), so a part can be made stiff or springy from one material. Nobody has
   printed either; its figures would be a guess until test prints.

**Recommendation: option 1.** The first thing to learn is whether G-Flex PETG prints well
through the 0.6 mm High Flow nozzle at all, and one configuration profile keeps that test
simple. A second is one entry in a group's configuration and needs no code, so it can
follow the first prints, when it is known what the parts are.

**Not known.** How stiff a 6-wall part of Shore 65D material is in the hand. Whether PETG's support gaps (0.24 mm below the part, 0.5 mm beside it)
release from a blend with TPU in it; Polymaker suggests PLA as the support interface, which
needs two filaments in one plate, and the wizard offers one. Whether the blend grips the
textured PEI plate too hard at 70 °C (Polymaker says PEI with no glue).

## Open choice: how the Send step tells the G-Flex spool

**What it is.** The Send step preselects a filament source for the plate, and the user can
change it. The relay chooses: among the sources the printer reports as the plate's
material, first those whose filament profile id is the plate's, then all of them; within
either group the loaded source, else the first AMS slot, else the external spool. A source
of the plate's material gets no warning whatever its filament profile: the owner ruled on
Mon 2026-12-07 that filament profiles of one material are interchangeable. G-Flex PETG is
the first case where they are not.

**Today, with the AMS as it was on Sun 2026-12-13.** Slots 1, 3 and 4 hold ordinary PETG
and report PolyLite PETG (`GFG60`). Slot 2 holds G-Flex PETG and reports Generic PETG
(`GFG99`), set so on the printer's screen because the printer's list has no G-Flex entry.
Every PETG configuration profile of the built-in default is on Generic PETG, so:

- **An ordinary PETG plate preselects slot 2, the G-Flex spool**, the only source of its
  own filament profile, and would print it at 255 °C, 15 °C over Polymaker's range. This is
  so now, before any change. The print of Sun 2026-12-13 08:46 PT started from slot 1; the
  log does not say whether the page preselected slot 2 and the user changed it.
- **A G-Flex plate preselects ordinary PETG.** No source reports `PMPE20`, so the loaded
  PETG source is taken, else slot 1. Ordinary PETG would be printed at 245 °C and at up to
  24 mm³/s, twice the flow its own profile allows, which is likely to under-extrude.

Nothing on the page says the preselected spool may be the wrong one.

**The options.**

1. **Nothing built; the spools are told apart by how they are set on the printer's
   screen.** Set the G-Flex slot to a PETG entry that no configuration profile uses, so an
   ordinary PETG plate no longer finds it as the only source of its own filament profile.
   It is then one PETG source among four, and is still preselected whenever it is the
   loaded one, which is likely straight after a G-Flex print (whether the H2S keeps a
   filament loaded after a print is not seen). A G-Flex plate preselects ordinary PETG
   unless the G-Flex spool is loaded. The user must check the spool at every send while
   G-Flex PETG is in the AMS. Costs nothing to build.
2. **No preselection when no source reports the plate's own filament profile.** The Send
   step then shows the sources with none chosen, the user picks one, and Send waits for the
   pick. A G-Flex plate never lands on a spool by default. An ordinary PETG plate
   preselects only a spool set to Generic PETG on the printer's screen: with the ordinary
   spools set to Generic PETG and the G-Flex slot set to any other PETG entry, ordinary
   plates preselect as today and never take the G-Flex slot. With the AMS as it was on Sun
   2026-12-13 (ordinary spools on PolyLite PETG), every ordinary plate needs a pick until
   the spools are set again. It narrows the ruling of Mon 2026-12-07: a same-material
   source of another filament profile is still accepted without a warning, but no longer
   chosen for the user. One rule of the relay and its tests change; the page already shows
   a plate with no source preselected.
3. **An own filament profile may say which printer ids stand for it, and the preselection
   honours that.** The G-Flex filament profile would say "a spool the printer reports as
   Bambu PETG Translucent (or another entry the owner keeps for it) is this filament". A
   G-Flex plate then preselects that slot and an ordinary plate does not prefer it. The
   slot is misnamed on the printer's own screen and in Bambu's apps, and that entry can no
   longer be used for its real filament in this group. It adds a field to the sliced
   file's summary and a rule to the relay.
4. **The printer is told the spool's real filament.** PenguinSlicer sets a slot's filament
   on the printer to `PMPE20` from the page, as Bambu Studio does for a filament of the
   user's own. The printer then reports `PMPE20`, the page names the spool "Polymaker
   G-Flex PETG", and the rule of today preselects rightly both ways. Whether the H2S
   accepts and keeps an id its list does not hold is believed from Orca's source, not
   seen; it needs a calibration run at the H2S, a new command of the connector and a place
   on the page to set a slot. It is a feature of its own.

**Recommendation: option 2 now, and option 4 as a backlog entry** with its calibration run
first. Option 2 is the only small one under which no plate reaches the wrong spool unless
the user picks it, and its cost is one pick at a send, or setting the ordinary spools to
Generic PETG once. Option 1 leaves both wrong preselections in place. Option 3 builds a
lasting rule around a misnamed slot.

**Not known.** Whether the H2S keeps a filament id outside its list (option 4). Whether the
H2S leaves a filament loaded after a print, which decides how often option 1's wrong
preselection happens. How often a group has spools of one material set to different
entries, which decides how often option 2 asks for a pick.

## Open choice: the flow limit of the first G-Flex prints

**What it is.** The filament profile's flow limit through the High Flow nozzle, the value
the table above gives as 24 mm³/s. Where a move asks for more plastic than the limit, Orca
slows the move to fit it.

**Today.** Generic PETG's limit is 12 mm³/s, and every part printed so far was sliced with
it. Polymaker's page says to set 24 for G-Flex PETG; its H2S preset says 12 for a standard
nozzle and 40 for a High Flow one; its page warns that a High Flow nozzle weakens the bond
between layers. Polymaker publishes no data sheet, so no measured property of the material
stands behind any of the three figures.

**Measured** (Orca's estimate, Mon 2026-12-14, the elevator's top bearing block with
Structural's settings, Generic PETG with only the flow limit changed):

| Flow limit | Estimated print | Against 12 |
|---|---|---|
| 12 mm³/s | 3 h 21 min | |
| 15 mm³/s | 3 h 8 min | 13 min less |
| 20 mm³/s | 2 h 57 min | 24 min less |
| 24 mm³/s | 2 h 54 min | 27 min less |

Doubling the limit shortens this part by about a seventh: most of its time goes to moves
the flow limit does not govern.

**The options.**

1. **12 mm³/s.** A G-Flex part prints at the speed PETG parts print at now, so the first
   prints change the material and the temperature and nothing else. If layers split, speed
   is not a suspect. Costs 27 minutes on a part of this size.
2. **24 mm³/s, Polymaker's page.** The fastest figure Polymaker gives without a High Flow
   nozzle in mind. If layers split, the cause may be the nozzle, the speed or both.

**Recommendation: option 1**, and raise the limit once a part has been bent across its
layers by hand and held. The time at stake is small and the answer it buys is clean.

**Not known.** Whether layers bond at either figure through this nozzle.

## Open choice: a filament profile for Polymaker PETG

**What it is.** The ordinary PETG spools the owner prints with are Polymaker PETG, the new
formula that replaces PolyLite PETG (the owner, Mon 2026-12-14). Every PETG configuration
profile prints them with Orca's Generic PETG. A second own filament profile,
`Polymaker PETG @BBL H2S`, could print them as Polymaker says.

**Today, and what Polymaker says.** Its page: 240 to 260 °C, fan 20 to 60 percent, up to
22 mm³/s on a stock Bambu printer and 32 with a high-flow hot end, "high-flow formulation";
no warning about the nozzle. Its H2S preset (the same repository, for the 0.4 mm nozzle)
gives values for the standard nozzle only:

| Setting | Generic PETG | Polymaker's preset |
|---|---|---|
| Nozzle temperature | 255 °C | 260 °C |
| Flow limit | 12 mm³/s | 20 mm³/s |
| Fan, least to most | 40 to 90 percent | 30 to 50 percent |
| Fan at the side of the chamber | 0 | 70 percent |
| A layer shorter than this is slowed | 12 s | 10 s |
| Flow ratio | 0.95 | 1 |
| Density | 1.27 | 1.30 |
| `filament_id` | `GFG99` | `PMPE06` |

On the bearing block above, 20 mm³/s with the preset's temperature and fan is estimated at
2 h 56 min against 3 h 21 min: 25 minutes less. The larger change is the fan: every source
of [the PETG research](../research/2026-12-05-print-profiles-for-robot-parts.md#cooling-for-stronger-layers)
agrees that less fan makes PETG stronger across its layers, the owner kept the fan as
Generic PETG has it until a print shows the gain (Sat 2026-12-05), and Polymaker's own
figure for this filament is about half of Generic PETG's.

**The options.**

1. **Not now.** PETG parts print as they do. The backlog's entry on cooling stands.
2. **Add "Polymaker PETG" to the built-in default as a filament of its own**, with PETG's
   four configuration profiles on the new filament profile, beside PETG, which stays on
   Generic PETG and stays first. A user picks it when the spool is Polymaker's. The
   Filament menu has four entries. The printer's spools would be set to an entry kept for
   it under the second open choice's rule, or picked by hand.
3. **Move the built-in default's PETG to the new filament profile.** One entry, and every
   group on the default prints any PETG spool, whoever made it, hotter and with half the
   fan.

**Recommendation: option 2, built with this design**, since it is one more file of the
kind this design adds, and it is the filament most of the owner's parts are made of. The
flow ratio stays the parent's 0.95 for the High Flow nozzle, for which the preset gives no
value: it sets the size of every hole and tooth, and the Pulley profile's accuracy was
tuned with it. Option 3 changes what other groups get for a spool that may not be
Polymaker's.

**Not known.** Everything a print shows: whether parts at 260 °C and half the fan are
stronger, whether overhangs and bridges suffer from less fan, whether teeth and holes keep
their size. No High Flow figure of Polymaker's exists for this filament.

## Open choice: a warning for a nozzle the vendor advises against

**What it is.** A message to the user that Polymaker advises a standard nozzle for G-Flex
PETG, where the plate is sliced for a High Flow one.

**Today.** No filament profile carries a vendor's advice, and no message of this kind
exists. The Send step already refuses a plate sliced for another nozzle than the printer
reports. The built-in default names one printer, the H2S with the 0.6 mm High Flow nozzle,
so under it every G-Flex plate is sliced for a High Flow nozzle.

**The options.**

1. **No message; the advice is in the configuration profile's purpose**, the line a user
   reads when picking it: "tough parts that bend; Polymaker advises a standard nozzle for
   the strongest layers". No code.
2. **A warning on the Settings step whenever the filament and the nozzle are such a pair.**
   An own filament profile gains "nozzle kinds its vendor advises against", the table of
   settings carries it to the page, and the page shows the warning. With one printer in
   the configuration it shows on every G-Flex plate, and the user can do nothing about it
   short of changing the nozzle on the printer and the printer in the configuration.
3. **The same warning at Send.** As late as it can be, after the plate is sliced.

**Recommendation: option 1 now.** A warning that shows every time and cannot be acted on
teaches people to pass warnings by. Whether the advice matters on this printer is what the
first prints show: if layers hold, a warning would be wrong; if they do not, the answer is
a change to the filament profile or not offering the filament for this nozzle, not a
message. Option 2 earns its place when a configuration can hold printers with both nozzle
kinds, so that the user has a choice to make.

**A swap of the nozzle does not help yet.** The owner has other nozzles and could fit a
standard one (the owner, Mon 2026-12-14). The profile catalog slices every plate for the
High Flow nozzle, and the Send step refuses a plate sliced for a High Flow nozzle when the
printer reports a standard one, so a user who followed a warning and swapped the nozzle
could not send the plate. Slicing for a standard nozzle is a feature of its own (a second
nozzle kind in the catalog and a printer for it in the configuration) and is what would
make options 2 and 3 useful. The owner plans it soon and does not use Bambu Studio, so
until it is built G-Flex PETG is printed through the High Flow nozzle only. The G-Flex
filament profile is ready for it: it fits the 0.4 mm nozzle and holds Polymaker's
standard-nozzle values (230 °C, 12 mm³/s, flow ratio 1, 1 mm of retraction), which are the
exact case Polymaker's preset is written for. The nozzle that came with the owner's H2S is
0.4 mm; that it is a standard one is believed, and the printer's own report of its nozzle
says which once it is fitted.

**Not known.** Whether G-Flex PETG's layers are weaker through the High Flow nozzle at all.

## Outside systems

| System | What the design rests on | Ground |
|---|---|---|
| The pinned Orca 2.4.2 | It slices with the G-Flex filament profile; the replaced settings reach the sliced file; it ignores settings it does not know; it holds one value for `slow_down_min_speed`; 245 °C above the range raises no warning | Seen Sun 2026-12-13: the sample part sliced with the proposed profile, 245 °C and 24 mm³/s in the file, fan commands present; the last three also read in its source. The real-Orca suite keeps it true |
| The H2S | A slot set to PETG on the screen reports material `PETG`, a nozzle range of 220 to 270 °C and the id of the entry chosen; it has no entry for G-Flex PETG | Seen Sun 2026-12-13 in the printer's messages. The simulated printer's scenarios already hold a PETG slot with `GFG99` |
| The H2S | It prints a file at 245 °C from a slot set to a PETG entry | Believed: 245 °C is inside the range every PETG slot reported, and a 255 °C file printed from slot 1, set to PolyLite PETG, on Sun 2026-12-13. If wrong, how the printer refuses is not known either; the page shows whatever state and message the printer reports |
| The H2S | It does not compare the sliced file's filament id (`PMPE20`) with the slot's (`GFG99`) at the start of a print | Believed: the start names only the slot, and the print of Sun 2026-12-13 ran a `GFG99` file from a `GFG60` slot without a prompt, which shows it for two ids of its own list, not for one outside it. If wrong, the printer waits for a person at the start, which the page shows as waiting for a person |
| Polymaker's figures | The preset's and the page's values suit the material | The vendor's word. Nothing is printed; the first print at the H2S is the proof, and what to look for is in the research's "What only printing shows" |

No fake changes. What is recorded in real use is what is recorded today (the printer's
messages, the slice job's line with its filament profile) and the send's line with its
source. The print of Sun 2026-12-13 was the first drawn from the AMS; what it showed is
added to [what the H2S sends](../orchestration/printer/h2s-messages.md) with this work.

## Restarts and deploys

The slice service is deployed before the front server, as every deploy does, so going
forward no front server offers the filament to a slice service that lacks it. Putting the
previous release back also deploys the slice service first: until the front server
follows, a G-Flex plate is refused with the slice service's sentence for a filament it does
not offer, and nothing else is affected. A page open across a deploy keeps the
configuration it read until it reads it again. Nothing is stored that changes form.

## Tests

In the slice service's fast suite unless it says otherwise.

- The catalog build, on a made-up tree with a folder of own filament profiles: an own
  filament profile comes out as its parent with the replaced settings, the name and the
  printers written over it, and each refusal names its fault (a setting the parent lacks,
  a value of the wrong form or length, a value equal to the parent's, a name or a
  `filament_id` of an Orca filament profile, a missing parent, a printer the parent does
  not fit).
- For every own filament profile checked in: its catalog file equals its parent's catalog
  file with the own file's contents written over it. The table of this design is not typed
  again in a test.
- The built-in default's new configuration profiles pass the checks every one of it passes
  (names in the catalog, overrides accepted, supports on); the count of the catalog's
  filaments in the table of settings is 137.
- The table of filament profile names holds `PMPE20`, in the contract's example and in the
  relay's copy (the two existing checks).
- Printer delivery's fast suite: the relay's line `send` holds `print_from`; and, under
  option 2 of the second open choice, the changed rule of the choice.
- The real-Orca suite: its existing slice of a real part with each configuration profile of
  the default covers the new ones, and asserts for a G-Flex one that the file prints at
  245 °C; its existing check holds the checked-in catalog to the script.

No joined test: nothing here is shown only by real processes together.

## Differences from the code as built

- `slice/scripts/flatten_orca_profiles.py` takes filament profiles only from Orca's tree
  (and says so at its top); it gains the folder of own filament profiles, as an argument,
  and their rules. The catalog's index gains one filament, and
  `slice/tests/test_settings_table.py` counts 136.
- `contracts/sliced-file.md`, "Filament profile names", calls the table "the data of
  Orca's profiles"; it becomes the data of the catalog's filament profiles, Orca's and
  own. `contracts/examples/filament-profile-names.json` and the relay's copy gain the id.
- `contracts/configuration.md` describes the built-in default as two filaments, each on a
  Generic filament profile, and its table gains the new rows.
  `contracts/examples/configuration-default.json` and the front server's copy gain the
  filament. The front server's guide and details describe the default as PETG and PLA.
- The slice service's guide and details describe the catalog as Orca's profiles only; both
  gain the own filament profiles, and the steps for taking a new Orca version gain "an own
  filament profile that fails the build".
- The relay's line `send` does not hold `print_from`.
- Under option 2 of the second open choice: the relay's rule of the choice, printer
  delivery's guide and details and the comment in the relay's code, which say filament
  profiles of one material are interchangeable for the preselection, and the wizard's guide
  where it describes the preselected source.
- [What the H2S sends](../orchestration/printer/h2s-messages.md) and the component table of
  `CLAUDE.md` list an AMS as unseen; the print of Sun 2026-12-13 is recorded there.
- The research document says Orca warns at 245 °C and gives `slow_down_min_speed` two
  values; both are corrected to what this design says.
- The plan: the backlog entry loses G-Flex PETG, and a new entry records "the printer told
  a spool's real filament" (option 4) with its calibration run.

## Adversarial review (folded in)

Two independent reviews on Sun 2026-12-13, one against the code and one against Orca, the
printer and Polymaker's data. What they changed:

- The table of the G-Flex filament profile is one setting to a row, with nozzle values in
  brackets; the first form could be read as 230 °C after the first layer.
- The rule for choosing between Polymaker's preset and its page is stated, and by it the
  fan's most speed stays 90 percent.
- `slow_down_min_speed` left the table (its value is the parent's), and the build refuses
  a replaced value equal to the parent's. The count of left-out settings is 33, three of
  which the pinned Orca knows.
- The preselection is described as the relay does it, the loaded source first; option 1's
  claim was too strong, and the option of no preselection was added and is now recommended.
- A G-Flex plate on ordinary PETG is named for its flow, not only its temperature.
- The printer's rows state exactly what was seen (slot 1, PolyLite PETG) and add the
  comparison of filament ids as believed.
- The section on new entities and identifiers was added, with the collision with a later
  Orca and the id rule matched to the catalog's real one.
- The folder of own filament profiles is an argument of the build, for the tests that
  build made-up catalogs; the profile's test is derived from the files.
- The log line is named (`send`, the relay's), a rollback is covered under deploys, and the
  list of differences gained the front server's documents, the count test and the
  documents that state the ruling of Mon 2026-12-07.
- "Profile" was two things; the terms now separate the G-Flex filament profile from a
  configuration profile.

Lenses: identity (the new section); single source (two existing copies, both held by
tests; the table is not retyped in a test); state, configuration and secrets (nothing
new); placement (the choice stays in the relay); retiring (the differences list); naming
(the terms); security (no rule touched; the log gains a unit and a slot number);
proportionality (no operator step; option 2 adds at most one pick at a send).
