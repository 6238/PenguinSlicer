# Filaments and nozzles for Prusa printers: design

Written Tue 2026-12-29. It extends [the design for the Prusa MK3S+](2026-12-29-prusa-printers-design.md) and
stands beside [the design for more Prusa models](2026-12-29-prusa-filaments-and-models-models.md), which covers adding a printer, the connection and the printer
connector.

**Terms.** A **filament** is what a user picks, such as Generic PETG. A **filament profile** is Orca's
settings for one filament on certain printers. **Orca's library** is Orca's set of filament profiles meant
for every maker's printers. **Prusa's own** filament profiles are the ones Orca has for Prusa printers only.
The **flow limit** is the most plastic, in mm³ a second, that a filament profile lets the nozzle melt.
**Pressure advance** is a number that keeps corners sharp at speed. It depends on the printer's nozzle and
the kind of plastic.

## Short answer

- Every Prusa model gets **283 to 291 filaments** on every nozzle Orca has for it. A Bambu Lab H2S with its
  0.6 mm nozzle has 110.
- Eight models, 50 combinations of model, nozzle size and flow. The MK4S, CORE One and CORE One L have High
  Flow nozzles.
- PETG, PLA and G-Flex PETG, with all their built-in profiles, work on every one of them. A user who
  switches between a Bambu Lab printer and a Prusa keeps the filament, the profile and the changes.
- Of the 233 filaments offered for Bambu Lab printers, 136 also work on a Prusa. The other 97 are greyed
  there with today's words, "Not for this printer".
- Nothing changes for Bambu Lab printers. Their files in the catalog stay as they are, byte for byte.
- **Checked:** the catalog sliced the sample part with the real Orca 2.4.2 every time: all 107 combinations;
  PETG, PLA and TPU at Thin, Medium and Thick on all 50 of the Prusas; every built-in profile on each 0.4 mm nozzle;
  and every filament on five nozzles. No printer has printed any of it. The figures are in
  [the record](../orchestration/catalog/records/2026-12-29-one-off-slice-prusa-models.md).

## What each model gets

| Model | Nozzles, mm | High Flow nozzles, mm | Filaments |
|---|---|---|---|
| MK3S+ | 0.25, 0.4, 0.6, 0.8 | | 283 |
| MK3.5 | 0.25, 0.4, 0.6, 0.8 | | 283 |
| MK4 | 0.25, 0.4, 0.6, 0.8 | | 283 |
| MK4S | 0.25, 0.3, 0.4, 0.5, 0.6, 0.8 | 0.4, 0.5, 0.6, 0.8 | 283 |
| MINI+ | 0.25, 0.4, 0.6, 0.8 | | 283 |
| XL, one tool | 0.25, 0.3, 0.4, 0.5, 0.6, 0.8 | | 291 |
| CORE One | 0.25, 0.3, 0.4, 0.5, 0.6, 0.8 | 0.4, 0.5, 0.6, 0.8 | 291 |
| CORE One L | 0.4, 0.5, 0.6, 0.8 | 0.4, 0.5, 0.6, 0.8 | 291 |

The eight extra ones are Prusa's Prusament filaments, for which Orca has settings on the XL and the CORE
One only. The common brands are there: Bambu Lab, Polymaker, Overture, SUNLU, eSUN, Elegoo and others.

## Where the settings come from

Orca decides in this way whether a filament profile fits a printer: a profile that lists printers fits those,
and a profile that lists none fits every printer. All 283 filament profiles of Orca's library list none. So
Orca itself offers them for a Prusa, beside Prusa's own.

PenguinSlicer takes, for each model and nozzle:

1. **Prusa's own profile where there is one.** "Prusa Generic PLA" becomes our Generic PLA, so it is one
   filament on both makers' printers. Prusament keeps its name.
2. **Orca's library for all the others.**

Six things are written differently from Orca's files:

- **The plate temperature.** Orca heats a Prusa's plate to the filament's smooth plate figure. PenguinSlicer
  slices for a textured plate, so that figure is written there too, as for the MK3S+ today.
- **The word for the plastic.** The printer compares the word in the file with the filament loaded and
  stops to ask when they differ. It knows 14 words, such as PLA, PETG and FLEX. Orca's library writes TPU or
  PLA-CF, so the file gets FLEX or PLA. For 12 filaments the printer has no word (PET-CF, PCTG, SBS, PE, CoPE,
  EVA, PHA), and it asks at every print. This word is in the file only: the page and the sliced file's summary
  say TPU or PLA-CF.
- **The XL's input shaping lines.** Orca's one-tool XL profile lacks two lines that say what the file is made
  for, and the printer asks at every print. They are added from Orca's five-tool XL profile. Prusa's own
  slicer has the same two lines for the one-tool XL.
- **The CORE One L gets the CORE One's own filament profiles.** Orca lists the CORE One L in two of
  them only, but names the CORE One's as the standard filaments of the CORE One L.
- **The start commands, the pressure advance and the flow limit** of a library filament: the first decision
  below.
- **Values Orca no longer reads.** Some XL and CORE One print settings give a support speed or distance as a
  percentage, which Orca 2.4.2 drops in favour of its own figure. The catalog drops them too, so that the
  page shows what is printed.

## What a user meets

| Situation | What happens |
|---|---|
| PETG or PLA chosen, switching from an H2S to an MK4S | Filament, profile and changes stay. Temperatures, speeds and layer heights are the MK4S's |
| Bambu PLA Basic chosen, switching to a Prusa | It stays, with the settings of Orca's library |
| Bambu PLA Translucent chosen | The Prusa is greyed in the Printer menu, with today's words. Orca has nothing for that filament on a Prusa, and none is put in its place |
| Elegoo PLA added for a Prusa | It works there and is greyed on Bambu Lab printers |
| A High Flow nozzle with a brand's filament | It prints with the values for a standard nozzle, and the filament's screen says so, as today |
| **Add a filament** | "Your printers" shows what fits the group's printers. The full list grows from 233 to 388 |

**Layers.** Thin, Medium and Thick follow today's rule. On a 0.4 mm nozzle the MK4S gives 0.10, 0.15 and
0.20 mm, and the MK3S+ stays at 0.15, 0.20 and 0.30 mm. On six nozzles Orca has nothing thicker than Medium, and
the page says so as today.

## Two decisions

### A brand's filament prints with the Prusa's own values

A filament profile of Orca's library knows the plastic but not the printer. Three things in it belong to the printer,
and PenguinSlicer takes them from Prusa's own profile for the same plastic:

| | Orca's library as it is | What Prusa's own profile says |
|---|---|---|
| Pressure advance | None for most filaments; a figure for another printer in 47 | For PLA with a 0.4 mm nozzle: 0.05 on the MK4S, 0.27 on the MINI+ |
| Flow limit, Bambu PLA Basic | 21 mm³/s | PLA: 12 on the MK3S+, 15 on the MK4S |
| Start commands | 17 filaments have commands for a chamber fan. An MK3S+ has none and takes them for the fan that cools the part | The right ones |

The temperatures, the cooling and the rest stay the brand's. The lower of the two flow limits holds. Prusa's own
slicer builds its brand filaments in the same way: a brand part and a printer part. Where Prusa has no profile for
a plastic (nylon or polycarbonate on the MK4S, XL and CORE One, for example), the library's values stand.

The other way is to leave the three as in Orca: a user then gets exactly what Orca on a desktop gives, with
blunter corners, and gaps where the printer cannot keep up (believed; the size of it is not known).

### High Flow nozzles for the MK3.5 and MINI+ are not offered now

Orca has seven "HF" filament profiles and a "High Flow" set of print settings for these two models, with a flow
limit of 24 mm³/s for PLA in place of 15 and 14. It has no High Flow printer profile for them, and does not
say which nozzle the settings are for. Somebody with such a nozzle picks Standard and prints slower. A backlog
entry records it.

The other way is to offer them as a High Flow nozzle, six more combinations at small cost: if the guess about
the nozzle is wrong, the print asks a standard nozzle for up to three times what it melts.

## What is not offered

| Not offered | Why |
|---|---|
| 97 filaments of the Bambu Lab printers on a Prusa: all of BETA (44) and addnorth (27), and 26 others such as Bambu PLA Lite, PolyLite PLA Galaxy and Generic PPS | Orca has settings for them on Bambu Lab printers only |
| The library's filaments on Bambu Lab printers | Not part of this work: their catalog stays as it is |
| The XL as "XL 5T" | It is written for five nozzles. An XL with several tools is added as XL and prints with one |
| The MINI without input shaping | Orca's older profile, for old firmware. The printer asks at every print |
| MK3, MK3.9 and the CORE One's newer versions as models of their own | Orca 2.4.2 has no profile for them |
| CORE One L with a 0.25 or 0.3 mm nozzle | Orca has print settings but no printer profile |
| Print settings for soluble supports | They need two filaments in one print |

## What is seen and what is believed

| | |
|---|---|
| **Seen** | The slices of the record with Orca 2.4.2; in their G-code the lines for model, nozzle and temperatures, the word for the plastic and the XL's two lines |
| **Read** | Orca's rule for what fits, and its choice of plate, in its source, version 2.4.2. The 14 words, and what the printer does with a chamber it cannot heat enough, in Prusa's firmware 9.2.0. The MK3S+ fan in its firmware. Prusa's slicer 2.9.2 |
| **Believed** | That the parts come out well. That the CORE One's filament profiles suit the CORE One L |

Two things a user may meet:

- Six filaments ask for a 300 °C nozzle (three Fiberon nylons, Fiberon PET-CF, FILL3D PP and PPCF). Every
  model but the MK3S+ stops at 290 °C, the MINI+ at 280 °C, and prints at that (believed). Nine more ask for 285 or
  290 °C, above the MINI+'s limit only. They are offered.
- Four filaments ask for a 60 °C chamber (Bambu PA6-GF, Bambu PAHT-CF, Bambu Support For PA/PET, COEX NYLEX PA6-CF). A
  CORE One or CORE One L that does not reach it says so on its screen, where the wait can be skipped. They are offered.

---

# For builders

## How our structure works today

| Part | What it does | Where |
|---|---|---|
| Catalog filament (alias) | The part of a filament profile's name before ` @`. The only name a configuration stores | `catalog.alias_of` |
| Fits | Pairs (printer profile, nozzle flow) of each filament profile and set of Orca print settings | `flatten_orca_profiles.profile_fits` |
| Configuration | A filament names its `catalog_filament`; a profile has Layers and changes, and no Orca profile name | `default_configuration_2.json` |
| Page | `resolveConfiguration` finds, for the pair, the filament profile that fits, and the print settings by `layers[printer][word]` | `wizard/src/configuration.js` |
| "Not for this printer" | No filament profile of the alias fits the pair | `settings-choice.js` `filamentField`, `notFor` |
| Model and nozzle to pair | First row with that model, size and flow | `wizard/src/printer-type.js` |

The page already looks up everything by pair but the table of layers, which goes by printer profile. So
**no page code changes** for the choice of filament and nozzle.

## Orca's rule for what fits

Read in Orca at v2.4.2, `src/libslic3r/Preset.cpp`:

- `is_compatible_with_printer`: a non-empty `compatible_printers` decides alone; otherwise
  `compatible_printers_condition` is evaluated; with neither, it fits every printer. The vendor is not compared.
- `update_library_profile_excluded_from`: a library profile is left out for a printer that another vendor's
  profile of the same alias lists. "Prusa Generic PLA" and "Generic PLA" are two aliases, so desktop Orca shows
  both. Ours are one, and Prusa's own wins, which is the same rule applied to our name.
- `get_default_bed_type` gives `btPEI`, `hot_plate_temp`, for a printer without `support_multi_bed_types`. No
  Prusa profile has it.

## Printer profiles

One row a pair. **A High Flow nozzle is a printer profile of its own under the standard one's model**, with
`nozzle_flows` `["high_flow"]`, as Orca has it:

| Ours | Orca's |
|---|---|
| `Prusa MK3S+ <d> nozzle` | `Prusa MK3S <d> nozzle` |
| `Prusa MK3.5 <d> nozzle`, `Prusa MK4 <d> nozzle`, `Prusa XL <d> nozzle` | The same |
| `Prusa MINI+ <d> nozzle` | `Prusa MINIIS <d> nozzle` |
| `Prusa MK4S <d> nozzle`, `Prusa MK4S HF <d> nozzle` | `Prusa MK4S <d> nozzle`, `Prusa MK4S HF<d> nozzle` |
| `Prusa CORE One [L] <d> nozzle`, `Prusa CORE One [L] HF <d> nozzle` | The same |

- This keeps `printer_notes`, whose `HF_NOZZLE` makes the CORE One files state `F1` in `M862.1`, and gives the High
  Flow nozzle its own row of layers. Orca's two printer profiles differ in names, notes and defaults only.
- `extruder_type` `Direct Drive`, and the three `*_extruder_variant` lists hold one string, `Direct Drive Standard` or
  `Direct Drive High Flow`, as the slice service writes `nozzle_volume_type` by the flow. **Seen:** the summary names the flow rightly.
- Orca's `Prusa MK4` is the one with input shaping; there is no other. The MK4S High Flow file states no flow, as in
  Orca.
- XL: `M862.5 P2` and `M862.6 P"Input shaper"` go in after its `M862.3` line. The build fails when that line is not
  found or the check is already there, so a later Orca is noticed. The one-tool and five-tool profiles have the same
  speeds and accelerations.

## Print settings and the table of layers

- MK4S, CORE One and CORE One L sets name no printer, only a condition on `printer_notes`, `nozzle_diameter[0]` and
  `single_extruder_multi_material`. The flattener evaluates these forms (`=~`, `!~`, `==`, `and`, a bare name) and fails on
  any other. For a printer that any set lists by name, lists alone count, which keeps the MK3S+ 0.4 mm row as it is.
- Families never in the table of layers here: `SOLUBLE FULL`, `SOLUBLE INTERFACE`, `High Flow`, compared without case.
- The rule stays: three heights are Thin, Medium, Thick in order. Hence Medium 0.15 mm on the MK3.5, MK4S, MINI+, CORE
  One and CORE One L with a 0.4 mm standard nozzle, whose Orca default is 0.20. The H2S 0.6 mm nozzle is treated likewise.
- Two defaults of Orca's do not exist: MK3S 0.25 (`0.20mm Speed @MK3S 0.25`) and 0.8 (`0.15mm Detail @MK3S 0.8`). The
  height in the name stands in: the nearest candidate is written as `default_process`.
- Thick as Medium: MK3S+ 0.25, MK3.5 0.8, MINI+ 0.8, XL 0.25, 0.5 and 0.6.
- Old names and values are written as Orca's `PrintConfigDef::handle_legacy` reads them, since the table of settings
  and the page read today's.
- Only sets named in the table, and each printer profile's default, are stored. No page can reach the others.
- A set that both a standard and a High Flow nozzle use lists both variants.

## Filament profiles

**Aliases.** `Prusa Generic X` is `Generic X`; `Prusa Generic FLEX` (XL) is `Generic TPU`: its twins on the MK4S and CORE
One are called TPU and have the type FLEX. `… HF` profiles of the MK3.5 and MINIIS are left out. MINIIS has two profiles for
PA, PA-CF and PLA-CF: the one with `@MINIIS` in its name wins.

**Names.** Prusa's own: `<alias> @<our printer profile>`, one a pair, so `Generic PETG @Prusa MK3S+ 0.4 nozzle` stays
for a page open during the deploy. Library: `<alias> @<the end of the Prusa profile's name it takes values from>`
(`Overture PLA @MK4S HF0.4`), or `<alias> @System` where there is none.

**Where a profile's parents are found**, as Orca 2.4.2 does it (`PresetBundle.cpp`, read): the library is loaded first and
alone, so a library profile's parents are the library's. A profile of Prusa's finds its parent in Prusa's tree, else in
the library. Nine bases, such as `fdm_filament_pla`, are in both trees with different values.

**What a library profile takes** (the first decision above) from Prusa's generic of the same material on the
pair. The material is `filament_type`, else its part before `-` without digits (`PA6-CF` is `PA`):
`filament_start_gcode`, `enable_pressure_advance` and `pressure_advance` (`0` where Prusa's sets it in G-code),
`chamber_temperature` and `idle_temperature` where Prusa's has them, and the smaller `filament_max_volumetric_speed`.

**On every filament profile for a Prusa:**

- `textured_plate_temp` and `textured_plate_temp_initial_layer` from the `hot_plate_temp` ones.
- `filament_type` as one of the printer's words: PLA, PETG, ASA, PC, PVB, ABS, HIPS, PP, FLEX, PA, PPS, PPA, PVA, BVOH.
  TPU is FLEX; a name with a dash takes the part before it, without digits. `PET-CF`, `PCTG`, `SBS`, `PE`, `CoPE`,
  `EVA` and `PHA` stay. The catalog's `material`, which the page shows, stays Orca's, and the summary's `material`
  is the catalog's.
- Values Orca writes as a bare text where the library has a list become a list of one.
- `filament_id`: the Bambu Lab form's where the alias has one, else the library's, and none for Prusament, whose ids
  are the generic ones. No Prusa path reads it. `filament-profile-names.json`, which names the spool a Bambu Lab
  printer reports, stays as it is: the library gives one id to several filaments.
- `no_high_flow_form` on a library profile's High Flow fits, whose values are the standard ones.

The comments `filament_type` and `filament used`, which the printer's checks read, are in the G-code (**seen**).

## How it is stored, and what it costs

Adding Prusa profiles to the Bambu Lab files would shrink each file's `shared` part and swell the catalog to 21 MB. So the
Prusa part gets files of its own: `other/<alias>.json`, and `other-with.json` with the values taken from Prusa's own
profiles, by that profile's name in Orca, which a profile names with `with`. An entry of `aliases` in `index.json` gains `other_file`, and
`file` is left out for an alias only Prusa printers have. The loader merges the two into the shape there is.

| | Today | With this design |
|---|---|---|
| Printer profiles; printer types and nozzles | 37; 58 | 86; 107 |
| Catalog filaments | 234 | 389 |
| Catalog on disk | 6.8 MB | 11.6 MB, the largest new file 121 kB |
| Reading it at the start | 0.03 s | 0.1 s |
| `GET /catalog/offered`, compressed | 10 kB | 44 kB (1.13 MB before compression) |

Measured on an aarch64 Linux machine. `index.json` is 257 kB of the 524 kB a catalog file may have.
`Generic_PETG.json` goes back to its content from before the MK3S+.

## Differences from what is built

- `OTHER_PRINTERS`, `add_other_printer`: many rows, conditions, the library, the stored form above.
- `catalog.py`: loads `other_file` and `with`.
- `slice-http-interface.md`: 107 in place of 58, and the entry's optional field in the catalog's description.
- `front/reduced_log.py`: the pattern of catalog names admits `Prusament` and the brands new to the catalog.
- `catalog_calibration.py`: every pair with Generic PLA too, and the built-in profiles on each new model's 0.4 mm nozzle.
- User pages: the printers' nozzles, filaments that work on both makers' printers.
- Backlog: High Flow on the MK3.5 and MINI+; the library's filaments on Bambu Lab printers; the 26 filaments of Bambu Lab
  printers built on the wrong bases.

## What a test shows, and where

| Behaviour | Lowest place |
|---|---|
| Each form of a condition, an unknown one refused; own before library; what a library profile takes; the words; XL's lines | The flattener's tests, on the small profile tree |
| Every filament of every Prusa nozzle holds Orca's values but for what is named here | The catalog against the installed Orca's files, worked out a second way (`tests_orca/test_prusa_filament_values.py`) |
| `other_file` and `with` give the same profile as a flat one | The catalog's tests |
| Every pair has PETG and PLA, and a row of layers | The committed catalog, read once |
| Bambu Lab content unchanged | A one-off comparison at the build, with its result in the record |
| Thin, Medium, Thick on every pair; built-in profiles on 0.4 mm | Real Orca, one-off, in the record. A slice takes about 0.2 s |
