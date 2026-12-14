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

The owner decided the open choices of the first draft on Mon 2026-12-14; each is in the
text where it belongs, and [The owner's decisions](#the-owners-decisions) lists them in one
place.

## What a user sees

- **The Settings step's Filament menu** of a group on the built-in default offers a third
  filament, "G-Flex PETG", after PETG and PLA. Picking it picks its first configuration
  profile.
- **A plate sliced with it** prints at 245 °C on a 70 °C bed, no faster than PETG prints. The sliced file's result
  names the filament profile "Polymaker G-Flex PETG" and the material PETG.
- **The Send step** lists the printer's filament sources and preselects one as it does
  today ([The Send step and the G-Flex spool](#the-send-step-and-the-g-flex-spool)).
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
page, which warns that a High Flow nozzle weakens the bond between layers. Every value of
the table is the preset's. Two settings stay the parent's, where the preset goes past the
page in the direction the page's warning is about:

- **The flow limit stays 12 mm³/s.** The preset gives 12 for a standard nozzle and 40 for a
  High Flow one, and the page says 24. The owner chose 12 for the first prints: a G-Flex
  part prints at the speed PETG parts print at now, so if layers split, speed is not a
  suspect. On the elevator's top bearing block, 24 would save 27 minutes of 3 h 21 min
  ([the research](../research/2026-12-13-g-flex-petg-profile.md#what-the-flow-limit-is-worth)).
  It is raised once a part has been bent across its layers by hand and held.
- **The fan's most speed stays 90 percent**, the page's figure, not the preset's 100. More
  fan cools a layer before the next bonds to it.

The 245 °C of the preset is above the page's range of 230 to 240 °C and is kept: more heat
is the direction that helps the bond, and it is Polymaker's own answer for this nozzle. The
profile's own range still ends at 240 °C, as in the preset. The pinned Orca checks that
range only between two filaments of one plate, so one filament at 245 °C raises no warning
(read in its source, and seen Sun 2026-12-13).

**The standard nozzle.** Polymaker advises a standard nozzle for this filament, and the
profile catalog slices every plate for the High Flow one. The owner has the 0.4 mm nozzle
the H2S came with (that it is a standard one is believed; the printer's report of its
nozzle says which once it is fitted) and plans nozzle options as a feature of its own. The
G-Flex filament profile is ready for it: it fits the 0.4 mm nozzle and holds Polymaker's
standard-nozzle values (230 °C, flow ratio 1, 1 mm of retraction), the exact case the
preset is written for. Until then G-Flex PETG is printed through the High Flow nozzle, and
no message warns of it: the advice is in the configuration profile's purpose, the line a
user reads when picking it. A warning earns its place with nozzle options, when the user
can act on it.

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
`#9aa0a6`, with one configuration profile on the G-Flex filament profile and the printer of
the document:

- name "Standard";
- purpose "tough parts that bend; Polymaker advises a standard nozzle for the strongest
  layers";
- the process profile and the replaced process settings of PETG's Structural: 0.24 mm
  layers, 6 walls, 40% gyroid infill, 5 top and 5 bottom layers, supports on with gaps of
  0.24 mm below the part and 0.5 mm beside it.

One configuration profile, because the first thing to learn is whether G-Flex PETG prints
well through the 0.6 mm High Flow nozzle at all; a second is one entry in a configuration
and needs no code. PETG stays the first filament and Structural its first configuration
profile, so a plate sliced with the default and no choice is unchanged.

## The table of filament profile names

The table gains `"PMPE20": "Polymaker G-Flex PETG"`, written from the catalog as the rest
are. The relay names a spool by it when a printer reports that id. No printer is known to:
the H2S's list of filaments has no entry for G-Flex PETG, and the spool in the AMS reported
Generic PETG's id (seen Sun 2026-12-13).

## What the log holds of a send

Decisions about the Send step need to be made from what real prints and real choices were,
so the log must answer, for every send, without the printer's messages: what the plate
needed, what the printer offered, what PenguinSlicer preselected, and what was sent.

Today no line written at a send holds any of it. The print of Sun 2026-12-13 08:46 PT
started from slot 1 while the rule preselects slot 2 for such a plate, and the log cannot
say whether the page preselected slot 2 and the user changed it.

The relay's line `send`, for a send accepted or refused, holds:

- `needs`: the plate's material, filament profile id, nozzle diameter and nozzle flow, as
  the sliced file's summary gives them;
- `sources`: each filament source the printer reported, with its place, its material, its
  filament profile id, whether a tag was read, whether it is the loaded one and whether it
  can be chosen; and the nozzle the printer reported;
- `preselected`: the place the relay's rule preselects for this plate from those sources at
  this moment, or `null`;
- `print_from`: the place the send named, or `null`;
- `changed`: whether `print_from` differs from `preselected`.

`preselected` is worked out by the relay at the send from the same rule and the same report
the printer's status is made from, so it needs nothing from the page and cannot be
misreported by it. A page whose status was a few seconds older may have shown another
preselection; so the page also writes a line of its own, `source_chosen`, each time a user
picks a source other than the preselected one on the Send step, with the place shown as
preselected and the place picked. The two together tell a user's choice from a change at
the printer between the status and the send.

Each field is a place, a material, an id of Orca's or a figure: nothing secret, nothing that
names a person or a network, and the design changes no security rule. The colour and the
name of a spool are left out of the line; the printer's messages hold them.

The log's reader gains a report of sends (*proposed:* `--report sends`): one line a send,
with the time, the plate's filament profile, the preselected place, the place sent, and
whether it was changed, so that the question "how often is the preselection wrong, and
how" is one command.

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

## The Send step and the G-Flex spool

Nothing is built for it: the preselection rule stays, and spools are told apart by how they
are set on the printer's screen.

The rule, as the relay has it: among the sources the printer reports as the plate's
material, first those whose filament profile id is the plate's, then all of them; within
either group the loaded source, else the first AMS slot, else the external spool. A source
of the plate's material gets no warning whatever its filament profile (the owner, Mon
2026-12-07). G-Flex PETG is the first case where two filament profiles of one material are
not interchangeable, and the printer's list has no entry for it, so:

- **A G-Flex slot set to Generic PETG is the first choice of every ordinary PETG plate**,
  being the only source of that plate's own filament profile, and would be printed at
  255 °C, 15 °C over Polymaker's range. So the G-Flex slot is set on the printer's screen to
  a PETG entry that no configuration profile uses (any but Generic PETG).
- **Set so, it is one PETG source among the others**, and is still preselected for an
  ordinary plate whenever it is the loaded one. Whether the H2S leaves a filament loaded
  after a print is not seen.
- **A G-Flex plate preselects ordinary PETG** unless the G-Flex spool is loaded: no source
  reports `PMPE20`.

So while G-Flex PETG is in the AMS, the user checks the preselected spool at every send.
How often the preselection is wrong, and whether users catch it, is what
[the log of a send](#what-the-log-holds-of-a-send) is there to show; the options not taken
(no preselection when no source reports the plate's filament profile; telling the printer
the spool's real filament) are a backlog entry that waits for that evidence.

## The owner's decisions

Decided Mon 2026-12-14, each from the options and backing of this document's first draft
(pull request 158's history holds them):

| Choice | Decision |
|---|---|
| Configuration profiles for G-Flex PETG | One, named Standard, with PETG's Structural settings |
| How the Send step tells the G-Flex spool | Nothing built; spools are told apart on the printer's screen |
| What the log holds of a send | Enough to understand real prints and choices: built with this design |
| The flow limit of the first G-Flex prints | 12 mm³/s |
| A filament profile for Polymaker PETG, the owner's ordinary spools | Not now; the backlog's entry on cooling stands |
| A warning for a nozzle the vendor advises against | No message; the advice is in the configuration profile's purpose |

## Outside systems

| System | What the design rests on | Ground |
|---|---|---|
| The pinned Orca 2.4.2 | It slices with the G-Flex filament profile; the replaced settings reach the sliced file; it ignores settings it does not know; it holds one value for `slow_down_min_speed`; 245 °C above the range raises no warning | Seen Sun 2026-12-13: the sample part sliced with the proposed profile, 245 °C in the file, fan commands present; the last three also read in its source. The real-Orca suite keeps it true |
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
- The built-in default's new configuration profile passes the checks every one of it passes
  (names in the catalog, overrides accepted, supports on); the count of the catalog's
  filaments in the table of settings is 137.
- The table of filament profile names holds `PMPE20`, in the contract's example and in the
  relay's copy (the two existing checks).
- Printer delivery's fast suite: the relay's line `send` holds `needs`, `sources`,
  `preselected`, `print_from` and `changed`, for a send accepted and for one refused; with
  the AMS of Sun 2026-12-13 as the report, a Generic PETG plate sent to slot 1 reads
  `preselected` slot 2 and `changed` true; a send with no report from the printer holds
  `sources` `null` and does not fail.
- The wizard's fast suite: picking another source than the preselected one writes
  `source_chosen` once, with both places; picking the preselected one writes nothing.
- The front server's fast suite: the report of sends prints one line a send from a log
  folder holding the lines above, and the page's line is accepted and written.
- The real-Orca suite: its existing slice of a real part with each configuration profile of
  the default covers the new one, and asserts for it that the file prints at 245 °C; its
  existing check holds the checked-in catalog to the script.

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
- The relay's line `send` holds none of `needs`, `sources`, `preselected`, `print_from` and
  `changed`; the page writes no `source_chosen`; the log's reader has no report of sends.
  The contract of the relay and its caller, the contract of the wizard and the front server
  (the page's lines) and the three components' details gain them.
- Printer delivery's guide says filament profiles of one material are interchangeable; it
  gains the one case where they are not and what the user does about it.
- [What the H2S sends](../orchestration/printer/h2s-messages.md) and the component table of
  `CLAUDE.md` list an AMS as unseen; the print of Sun 2026-12-13 is recorded there.
- The research document says Orca warns at 245 °C and gives `slow_down_min_speed` two
  values; both are corrected to what this design says.
- The plan: the backlog entry loses G-Flex PETG and gains what is known of the owner's
  ordinary spools (Polymaker PETG, the new formula, and Polymaker's figures for it, from
  the research). A new entry records the preselection when two filament profiles of one
  material differ, with its two options (no preselection when no source reports the plate's
  filament profile; the printer told a spool's real filament, which needs a calibration
  run) and that it waits for what the log of sends shows. The entry for nozzle options, if
  the plan has none, records the warning that belongs with it.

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
- The preselection is described as the relay does it, the loaded source first; the first
  draft's claim for setting the slot on the printer's screen was too strong.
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
proportionality (no operator step).

After the owner's decisions of Mon 2026-12-14 the open choices were folded into the text,
and the section on what the log holds of a send was written new; it has not been through
the two reviews, and the build's review of the whole covers it.
