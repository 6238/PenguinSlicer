# PETG print profiles for the robot's parts on the H2S

The owner asked on Sat 2026-12-05 for PETG profiles "much more realistic for our real parts":
one for a quick check of shape that uses the least filament, one for pulleys, one for camera
mounts and electronics, and one for structural parts such as the elevator bearing blocks,
with supports enabled in every one. This document is the research behind the four profiles
of the built-in default configuration
([examples/configuration-default.json](../../contracts/examples/configuration-default.json)),
done on Sun 2026-12-06, and the proof of them with the real Orca on the real parts. Every
figure of a part's print time and filament here is Orca's estimate from slicing; none has
been printed yet.

Each claim carries its source and one of five marks:

- **[Orca]**: what the pinned Orca 2.4.2's source or its Bambu Lab profiles say, by file and
  line (the source as `make -C slice orca-source` fetches it, the profiles as the installed
  Orca holds them; read, never copied).
- **[vendor]**: a filament or printer maker's recommendation or figure.
- **[test]**: a published measurement.
- **[practice]**: what a team or maker says it does.
- **[measured]**: sliced here with the real Orca, Sun 2026-12-06.
- **[inference]**: this document's own reasoning from the others.

## The answer

| Profile | Purpose (the menu's tooltip) | Orca process profile | What it changes, besides supports on |
|---|---|---|---|
| Structural (first) | bearing blocks, brackets and other parts that carry load | 0.24 mm Balanced Quality | 6 walls, 40% gyroid infill, 5 top and 5 bottom layers; supports 0.24 mm under the part, 0.5 mm beside it |
| Pulley | pulleys, gears and sprockets, where the teeth must be true | 0.18 mm Balanced Quality | 4 walls printed inner, outer, inner (precise wall off); outer wall 60 mm/s; 40% gyroid, 5 top and 5 bottom layers; supports 0.5 mm beside the part |
| Mount | camera and electronics mounts, stiff, with room for inserts | 0.24 mm Balanced Quality | 4 walls, 30% gyroid, 5 top and 5 bottom layers; supports 0.24 mm under, 0.5 mm beside |
| Draft | a quick check of shape and fit, with the least filament | 0.30 mm Standard | 10% lightning infill, 2 bottom layers; supports for overhangs flatter than 25 degrees, no interface where they stand on the part |

All four use the filament profile Generic PETG for the H2S and the Bambu Lab H2S with the
0.6 mm High Flow nozzle, and keep tree supports placed automatically. On the real parts,
against the stock process profile each starts from with supports on: Structural costs 51 to
72 percent more time and 77 to 84 percent more filament on the three elevator blocks; Pulley
costs the same time and 12 percent more filament on the Pulley v3; Mount costs 13 percent
more time and 20 percent more filament on the Clamp Plate Inner; Draft saves 15 to 21
percent of the time and 29 to 31 percent of the filament on the blocks
([What each profile does to the real parts](#what-each-profile-does-to-the-real-parts)).

## What a profile can hold

A profile of the configuration is a name, a purpose, three Orca profile names and
`overrides`: settings that replace values of the process profile, under Orca's own names,
each checked by the slice service against the table of settings
([the configuration's contract](../../contracts/configuration.md#profile)). The table holds
334 of Orca's 355 process settings: layers, walls, infill, speeds and every support setting
([the table of settings](../../contracts/settings-table.md)). Every setting the four profiles
need for walls, infill and supports is among them, so **the four profiles needed no change of
any contract**. [Orca, inference]

A profile cannot change a setting of the filament profile: temperatures, the part-cooling
fan, the flow limit. The slice service refuses them by design, since a wrong printer value
can harm a shared printer where a wrong process value spoils one print
([Accept settings](../../slice/README.md#accept-settings)). It matters for one thing here:
the part-cooling fan, which costs PETG layer strength
([Cooling for stronger layers](#open-choice-cooling-for-stronger-layers)). Changing that is a
larger change of the contract and of the slice service's checks, so it is written up below
as a choice for the owner, and the four profiles are the best the present shape allows.
[inference]

## The printer, the filament and the parts

- **The printer** is the H2S with the 0.6 mm High Flow nozzle, the built-in default's printer
  profile. Orca's Bambu Lab profiles offer three process profiles for it: 0.18 mm and
  0.24 mm Balanced Quality and 0.30 mm Standard. All three print 0.62 mm lines, two walls,
  15% cross-hatch infill, three top and three bottom layers, walls inner then outer with
  "precise wall" on, the seam aligned, tree supports placed automatically at a 30 degree
  threshold with a 0.2 mm gap (0.18 mm at 0.18 mm layers) and two interface layers, and
  supports off. [Orca: `resources/profiles/BBL/process/fdm_process_common.json` and the
  `fdm_process_single_*_nozzle_0.6.json` it is inherited by; the values as the table of
  settings gives them]
- **Bambu's own words for the 0.24 mm Balanced Quality profile** are "Strength profile for
  0.6mm nozzle, prioritizing strength", and for the 0.18 mm one "High quality profile for
  0.6mm nozzle, prioritizing print quality and strength". [Orca: the `description` of
  `0.24mm Balanced Quality @BBL H2S 0.6 nozzle.json` and `0.18mm …json`]
- **Bambu's "Strength" process profile** for its other printers (0.20 mm Strength for the
  X1C) gives six walls, 25% infill and a 60 mm/s outer wall, "higher strength … but more
  filament consumption and longer printing time". [Orca: `0.20mm Strength @BBL X1C.json`]
- **The filament profile.** Generic PETG for the H2S prints at 255 °C, cools the part with
  the fan between 40 and 90 percent, and limits the flow to 12 mm³/s
  ([its flattened profile](../../slice/src/penguin_slice/profiles/catalog/filament/Generic_PETG__BBL_H2S.json)).
  At 12 mm³/s a 0.62 mm line moves at most about 107 mm/s at 0.18 mm layers, 80 mm/s at
  0.24 mm and 65 mm/s at 0.30 mm, whatever the process profile asks; the walls and infill
  of every PETG print are held there. [Orca, inference by arithmetic]
- **The spool in the printer.** At the first prints the H2S reported its loaded spool as
  filament id GFG60 (the front server's log of Sat 2026-12-05, 8,266 reports, every one
  the same), which in Orca's Bambu profiles is Polymaker PolyLite PETG
  [Orca: `filament/Polymaker/PolyLite PETG @base.json`, `filament_id`]. Orca's PolyLite PETG
  profile for the H2S is Generic PETG's in every setting that matters here (255 °C, fan 40 to
  90 percent) but for a flow limit of 11.5 mm³/s against 12. **Ruling: the profiles keep
  Generic PETG.** Switching would change nothing a part shows and would tie the group's
  "PETG" to one maker's spool. [Orca, inference]
- **The real parts** are the Popcorn Penguins' eight robot parts in
  [contracts/examples/parts/real/](../../contracts/examples/parts/real/README.md), each sliced
  alone in the orientation the robot's parts are printed in: the three elevator bearing
  blocks (Elevator Block Bottom Inner, 88.9 x 63.5 x 82.55 mm; Elevator Block Carriage;
  Elevator Block Top), the Pulley v3 (a flanged pulley 19.05 mm across and 17.78 mm tall, its
  axis upright, with 1.27 mm flanges at both ends that stand 1.6 mm proud of the teeth, and a
  stepped bore), and the flat parts (Clamp Plate Inner, Outer Clamp, Inner Spacer). None is a
  camera mount; the Clamp Plate Inner, a 4.76 mm plate with bolt holes, is the nearest kind
  and stands in for it. [measured: the part's outline read from its file]

## What the sources say

### Walls against infill, layer height, infill pattern

- **Walls give more strength per gram than infill.** "Increasing wall thickness usually adds
  more strength than increasing infill … you will eventually reach diminishing returns."
  https://www.cnckitchen.com/blog/the-beginner-3d-printing-guide-i-wish-i-had [practice, a
  tester's summary of his tests]. Prusa says the same for PETG: "try to increase the number of
  perimeters." https://help.prusa3d.com/article/petg_2059 [vendor]
- **Layer height.** Hooks printed with a 0.4 mm nozzle held the same from 0.05 to 0.2 mm
  layers and weakened past half the nozzle's width; standing hooks were strongest at
  0.15 mm. https://www.cnckitchen.com/blog/the-influence-of-layer-height-on-the-strength-of-fdm-3d-prints
  [test]. For the 0.6 mm nozzle that puts the limit at 0.30 mm; 0.24 mm is 40 percent of the
  nozzle, inside the range that tested strongest. [inference]
- **Infill pattern.** No controlled test separates gyroid from cubic firmly: reviews and small
  studies put gyroid at or near the top for strength per gram and nearly the same in every
  direction; cubic is ranked high by one review and below by one study.
  https://www.mdpi.com/2673-3161/6/3/70 [test, weak]. CNC Kitchen uses 30% cubic as its
  baseline for loaded parts. https://www.cnckitchen.com/blog/gradient-infill-for-3d-prints
  [practice]. Bambu's stock profiles use cross-hatch. [Orca]
- **What Orca does with these settings.** Wall loops are the number of walls
  [Orca: `src/libslic3r/PrintConfig.cpp:5051`]; sparse infill density and pattern fill the
  inside [Orca: `PrintConfig.cpp:2969`, `:3017`; lightning at `:3035`, which grows infill
  only where a top surface needs holding]; top and bottom shell layers are the solid layers,
  and a minimum shell thickness may add more [Orca: `PrintConfig.cpp:1156`, `:6730`,
  `:6741`].

### Accuracy: walls in order, holes, the first layer

- **Wall order.** Orca's own explanation: Inner/Outer is best for overhangs; "Use
  Inner/Outer/Inner for the best external surface finish and dimensional accuracy as the
  external wall is printed undisturbed from an internal perimeter … requires a minimum of 3
  walls". [Orca: `PrintConfig.cpp:2158`; the same on
  https://www.orcaslicer.com/wiki/print_settings/quality/quality_settings_wall_and_surfaces.html]
- **"Precise wall"** (on in the stock profiles) improves the outer wall's spacing, "will be
  ignored for outer-inner or inner-outer-inner wall sequences". [Orca: `PrintConfig.cpp:1484`
  to `:1488`] The research's web brief recommended both Inner/Outer/Inner and precise wall
  together; Orca's source says the second has no effect with the first, so the Pulley profile
  takes Inner/Outer/Inner, whose own explanation claims the accuracy. [Orca, inference]
- **Holes and the first layer.** X-Y hole compensation and contour compensation have no
  value that suits every printer and filament: they are set from a calibration print.
  Elephant foot compensation (0.15 mm in the stock profiles) shrinks the first layer; polyhole
  conversion prints round holes as polygons.
  [Orca: `PrintConfig.cpp:739`, `:7073`, `:7093`;
  https://www.orcaslicer.com/wiki/print_settings/quality/quality_settings_precision.html]
- **No published test** was found of outer-wall speed or seam position on tooth accuracy;
  a slower outer wall and an aligned seam are common advice only. [gap]

### PETG: strength, heat, cooling, drying

| Filament | Tensile, along the layers | Tensile, across the layers | Heat deflection at 1.8 MPa | Source |
|---|---|---|---|---|
| Polymaker PolyLite PETG | 50.8 MPa | 42.8 MPa | 75 °C | Data sheet V5.4, https://wiki.polymaker.com/polymaker-products/more-about-our-products/documents/technical-data-sheets/petg-pet/polylite-tm-petg [vendor] |
| Bambu PETG Basic | 48 MPa | 39 MPa | 65 °C (69 °C at 0.45 MPa) | Data sheet V2.0, a retailer's copy: https://www.additive-x.com/shop/mpattachments/file/viewonline/id/580/product_id/2330 [vendor] |
| Bambu PETG HF | 34 MPa | about 23 MPa | not found (69 °C at 0.45 MPa) | A retailer's listing, https://www.matterhackers.com/store/l/bambu-lab-petg-hf-filament-175mm-1kg/sk/MJ4HMHGD, and a search extract of the sheet [vendor, the across-layers figure unverified] |

The makers tested differently (Polymaker at 240 °C with the fan off; Bambu at 255 °C), so the
rows compare roughly only. An older PolyLite sheet gave 13.4 MPa across the layers, a third
of V5.4's: the figure depends heavily on the fan and the temperature. [inference]

- **Temperature.** PETG's layer strength peaked at 245 °C (32 MPa standing, against 55 MPa
  lying) and fell above and below it.
  https://www.cnckitchen.com/blog/the-influence-of-extrusion-temperature-on-layer-adhesion
  [test, one brand on another printer]
- **Cooling.** "Usually, part cooling decreases layer adhesion." In one PETG series stock
  settings gave standing samples 65 percent of the lying strength; hot, slow and no fan gave
  75 percent; 30 percent fan slightly above 80 percent.
  https://www.cnckitchen.com/blog/transparent-fdm-3d-prints-are-clearly-stronger [test].
  Polymaker recommends the fan off to 20 percent for PolyLite PETG [vendor, the data sheet
  above]; Bambu's own PETG profiles cap it at 50 percent (HF) and 60 percent (Basic)
  [Orca: their H2S filament profiles]. Generic PETG and Orca's PolyLite profile run it up to
  90 percent [Orca]. The sources disagree on a low fan (30 percent did not hurt in the one
  test); they agree a high fan costs layer strength.
- **Heat and stiffness.** PETG softened under load at about 80 °C and failed at about 85 °C;
  its bending modulus was 1,900 MPa against PLA's 3,300.
  https://cnckitchen.com/blog/comparing-pla-petg-amp-asa-feat-prusament [test]
- **Overhangs and supports.** Bambu gives PETG Basic a largest overhang of about 70 degrees
  from upright (20 degrees from flat) and says to turn supports on [vendor, the data sheet
  above]. Prusa: PETG's "supports are hard to remove". https://help.prusa3d.com/article/petg_2059 [vendor]
- **Drying.** Bambu: 65 °C for 8 hours; Polymaker: 65 °C for 6 hours. [vendor, the data sheets
  above]
- **Heat-set inserts.** Iron about 10 to 20 °C above the print temperature, melt to about
  90 percent of the depth and press the rest cold, a blind hole about 1 mm deeper than the
  insert, and the bore sized from a test part printed with the real walls and infill.
  https://www.cnckitchen.com/blog/tips-and-tricks-for-heat-set-inserts [practice, a tester]

### FRC practice

- **Materials.** "Most printed parts that make it onto the robot are either PETG or PETG-CF",
  PLA for test prints, nylon with carbon fibre judged not worth its cost "in most cases"; other
  teams print pulleys and gears in PC-CF, PAHT-CF or nylon-CF where heat or a slipping belt
  could melt them.
  https://www.chiefdelphi.com/t/3d-printing-what-filaments-does-your-team-use-and-why/504557
  [practice]
- **Pulleys** (https://www.chiefdelphi.com/t/slicer-settings-for-3d-printed-pulleys/413372)
  [practice]: "4+ walls always"; "4 walls with a .4mm nozzle will completely fill in the pulley
  tooth where 2 walls does not"; infill reported from 20% to 100% (PETG at 0.3 mm with 4
  shells and 80% cubic; PC-CF with 75% gyroid and "diminishing returns" above); print with the
  axis upright; chamfer the top flange or print it apart rather than support it; pulleys melted
  where a belt slipped.
- **Bearing blocks** [practice]: "use wall thickness instead of infill percentage"; one team's
  printed blocks "exploded" in a match, another used them for drivetrain and intake; a PETG
  elevator bearing bracket is reported working.
  https://www.chiefdelphi.com/t/3d-printed-bearing-block/425221,
  https://www.chiefdelphi.com/t/3d-printing-elevator-bearing-parts/423949
- **Infill and supports in general** [practice]: infill "20–40%" is the usual range, with more
  walls and solid regions where loaded; organic (tree) supports "much easier to remove";
  press fits at zero clearance, holes about 0.25 mm over.
  https://www.chiefdelphi.com/t/designing-and-producing-3d-printed-parts/466812
- **The vendors** (WCP, REV, AndyMark, The Thrifty Bot) publish no guidance on printed
  pulleys or bearing blocks that the search found. [gap]

### Supports with PETG

- **What Orca offers.** Supports on [Orca: `PrintConfig.cpp:6054`]; the type, normal or tree,
  placed automatically or only where painted [`:6061`]; the style, where tree supports default
  to organic, which merges branches "and save[s] a lot of material" [`:6355`]; the threshold:
  overhangs flatter than it are supported, and 0 falls back to 30 for tree supports
  [`:6391`]; the gaps above and below the part [`:6134`, `:6153`] and beside it [`:6078`];
  interface layers on top and bottom [`:6223`, `:6241`]; ignoring small overhangs [`:6125`];
  supports only from the plate [`:6110`] or only under critical regions [`:6118`].
- **The gap for PETG on PETG.** Set the top gap to about one layer height; 0.2 mm came off far
  more easily than 0.1 mm at the cost of a rougher underside; keep supports about 0.5 mm from
  the walls so they do not fuse. https://forum.bambulab.com/t/petg-support-sticks-to-much-advice-on-settings/12033
  [practice, from a search extract]. One FRC team used a full line's gap beside PETG pulleys.
  [practice, the pulley thread above]
- **PLA as the interface** releases cleanly from PETG with no gap, but needs a second
  filament on the plate: on the single-nozzle H2S each change costs about 2 to 3 g of purge and
  can double the time on curved undersides.
  https://core-electronics.com.au/guides/3d-printing/how-to-get-cleaner-3d-print-supports-with-pla-and-petg/
  [vendor guide]. The owner's H2S has no AMS (the external spool is set by hand,
  [the first prints](../orchestration/printer/records/2026-12-05-first-prints-at-the-h2s.md)),
  and a plate configuration names one filament, so this does not apply today. [inference]
- **What supports cost on a part that needs none.** Orca lays supports only under overhangs
  past the threshold: the Clamp Plate Inner sliced with supports on has none, and its time and
  filament equal the slice with them off. [measured] The one cost left is the Layout step's
  12 mm between instances with supports on, against 5 mm.

### Where PETG is a poor fit (notes for the owner)

- **Heat.** PETG's heat deflection is 65 to 75 °C by its makers' sheets, and it softened under
  load at about 80 °C in the test above. A bracket against a motor's case, or a pulley a
  belt can slip on, can pass that; FRC teams report melted pulleys. Such parts want PAHT-CF or
  PC-CF, which the group's configuration does not offer and the owner may not own; the Pulley
  and Mount profiles are the best PETG can do there. [vendor, practice, inference]
- **Bolts that clamp.** No measured creep of PETG under a bolt's preload was found. Put metal
  spacers or inserts through clamped stacks rather than rely on PETG to hold the preload.
  [gap, inference]
- **Stiffness.** PETG bends about 40 percent more than PLA under the same load; a camera mount
  that must not shake needs a thicker or ribbed section, which no profile can add. [test,
  inference]
- **Sharp impacts.** A team reports PETG failing brittly under sharp impact. [practice]

## The four profiles

Every profile keeps the stock process profile's tree supports placed automatically, the
filament Generic PETG and the printer as they are, and turns supports on.

### Structural: bearing blocks, brackets and parts that carry load

| Setting | Stock 0.24 mm | Chosen | Why |
|---|---|---|---|
| Process profile, layer height | 0.24 mm Balanced Quality | the same, 0.24 mm | Bambu calls it its strength profile for the 0.6 mm nozzle [Orca]; 0.24 mm is 40% of the nozzle, inside the tested strong range [test] |
| Walls | 2 | 6 (3.7 mm) | Walls before infill [practice, vendor]; Bambu's own Strength profile has six [Orca]; teams use wall thickness for bearing blocks [practice]; a bearing's bore and the bolt holes are walls through and through [inference] |
| Infill | 15% cross-hatch | 40% gyroid | Teams' usual 20 to 40%, at its top [practice]; gyroid near the top for strength per gram and alike in every direction, for blocks loaded several ways [test, weak]. Cubic slices 7% faster for the same filament (194 against 208 min on the Bottom Inner) [measured]; the evidence does not separate the two, and the direction-free one was chosen |
| Top and bottom layers | 3 | 5 (1.2 mm) | Solid skins where the faces bear |
| Supports | 0.2 mm gap above, 0.35 mm beside | 0.24 mm above (one layer), 0.5 mm beside | PETG fuses to PETG; one layer and half a millimetre come off [practice]; keeps supports off the bearing's bore walls [inference] |

**Cost** against the stock 0.24 mm with supports on: 51 to 72 percent more time and 77 to 84
percent more filament on the three blocks; against the old built-in "Structural" (4 walls,
40% cross-hatch), 18 to 26 minutes more and 9 to 13 g more on the Carriage and the Bottom
Inner [measured]. **Not known:** whether 6 walls and 40% are stronger than needed for these
blocks (no load test); the bearing's press fit, which hole compensation would correct and
only a test print can size; PETG's creep under the blocks' bolts.

### Pulley: pulleys, gears and sprockets

| Setting | Stock 0.18 mm | Chosen | Why |
|---|---|---|---|
| Process profile, layer height | 0.18 mm Balanced Quality | the same | The finest the 0.6 mm nozzle has; the teeth are drawn whole in every layer when the axis is upright, so the layer height shapes the flanges' edges more than the teeth [practice, inference] |
| Walls, order | 2, inner then outer, precise wall | 4, inner, outer, inner; precise wall off | Four walls fill an HTD tooth [practice]; Orca says inner, outer, inner gives the best dimensional accuracy, with three walls or more [Orca]. Orca ignores precise wall with that order and says so in a warning on every slice, which a user would read; turned off, the slice is the same and the warning goes [measured] |
| Outer wall speed | 200 mm/s asked (107 reached) | 60 mm/s | Bambu's Strength profile's outer wall [Orca]; a slower outer wall is common advice for accurate teeth, with no published test [practice, gap] |
| Infill | 15% cross-hatch | 40% gyroid | Teams' range for pulleys runs 20 to 100% [practice]; small pulleys come out nearly solid from the walls alone (the Pulley v3 took 4.10 g with 4 walls and 100% infill, and 4.25 g with the profile) [measured] |
| Top and bottom layers | 3 | 5 | Solid flanges and hub faces |
| Supports | 0.18 mm above, 0.35 mm beside | 0.18 mm above, 0.5 mm beside | Keeps support clear of the teeth [practice, inference] |

On the Pulley v3, Orca supports the top flange at 0.18 mm layers (46 percent of the
filament, nearly all standing outside the part and under the flange's rim, very little among
the teeth) and not at 0.24 mm, where it counts the 1.6 mm ledge as a small overhang it may
leave [measured: the support's extrusions located by radius and height in the G-code]. The
flange's underside is then clean, the teeth untouched. A flange chamfered at 45 degrees in the
design needs no support at all [practice]. **Cost** against the stock 0.18 mm with supports
on: the same 30 minutes, 12 percent more filament (4.25 g against 3.79 g) [measured]. **Not
known:** whether the teeth come out truer than stock (no test of any of these settings on
tooth accuracy was found); the bore's fit; GT2 teeth (2 mm pitch), which a 0.6 mm line
cannot draw well and want the 0.4 mm nozzle the group does not use [inference].

### Mount: camera and electronics mounts

| Setting | Stock 0.24 mm | Chosen | Why |
|---|---|---|---|
| Process profile | 0.24 mm Balanced Quality | the same | As Structural |
| Walls | 2 | 4 (2.5 mm) | At least three walls around a heat-set insert's bore [practice]; walls give stiffness per gram [practice] |
| Infill | 15% cross-hatch | 30% gyroid | 30 to 40% for parts that must not shake [practice]; gyroid alike in every direction against vibration from any side [inference]; the lower end, since stiffness comes mostly from the section and walls [test, inference] |
| Top and bottom layers | 3 | 5 | Solid faces under screw heads and against the robot |
| Supports | as stock | 0.24 mm above, 0.5 mm beside | As Structural |

**Cost** against the stock 0.24 mm on the Clamp Plate Inner: 13 percent more time, 20 percent
more filament (20 against 18 minutes, 9.4 against 7.8 g) [measured]. **Not known:** whether a
real camera mount shakes less (no mount among the real parts); the insert bore's size, for a
test part.

### Draft: a quick check of shape and fit

| Setting | Stock 0.30 mm | Chosen | Why |
|---|---|---|---|
| Process profile | 0.30 mm Standard | the same | The thickest layers the 0.6 mm nozzle has |
| Walls | 2 | 2 | The outline, the holes and the fit are walls; two keep them [inference] |
| Infill | 15% cross-hatch | 10% lightning | Lightning grows only where a top surface needs holding [Orca]; on the Elevator Block Top, 10% lightning took 39.6 g where 10% cross-hatch took 49.0 g [measured] |
| Bottom layers | 3 | 2 | The plate holds the bottom; two layers are 0.6 mm |
| Support threshold | 30° | 25° | Bambu gives PETG overhangs to 20 degrees from flat [vendor]; 25 keeps a margin and supports less |
| Bottom interface | 2 layers | none | The supports' feet on the part need no smooth face on a draft |

The web brief suggested giving Draft the same hole compensation as the strength profiles so
that a fit check predicts the real part; no profile sets hole compensation (no value without
a calibration print), so they already agree. **Cost** against the stock 0.30 mm: 15 to 21
percent less time and 29 to 31 percent less filament on the blocks; on small parts little
(the pulley 2.2 against 2.4 g) [measured]. The stock 0.30 mm is no faster than the 0.24 mm
on large parts with Generic PETG, since the flow limit holds both (the Bottom Inner: 121
against 137 minutes) [measured]. **Not known:** whether lightning infill holds the blocks'
long top faces without sagging in PETG (a print shows it).

### Profiles not added

The owner allowed one or two more PETG profiles for kinds of part FRC teams often print. The
sources name pulleys, gears, bearing blocks, brackets, spacers and mounts, and test prints; no
source showed a common kind the four do not serve (spacers and clamps are load-bearing plates,
Structural; covers and guards appeared in none). **Ruling: none added.** [inference]

## What each profile does to the real parts

Sliced with the real Orca 2.4.2 through the slice service's HTTP interface on Sun 2026-12-06
(`slice/scripts/compare_profiles.py`), each part alone in the middle of the plate, under the
real-Orca lock. "Stock" is the process profile with supports turned on and nothing else.
Time is Orca's estimate in minutes, filament in grams; "supports" is the share of the
filament Orca laid in supports. The profile meant for each part is in bold.

| Part | Profile | Time (min) | Filament (g) | Layer (mm) | Walls | Infill | Supports |
|---|---|---|---|---|---|---|---|
| Elevator Block Bottom Inner | **Structural** | 208 | 123.8 | 0.24 | 6 | 40% gyroid | 7% |
| | stock 0.24 mm | 137 | 69.3 | 0.24 | 2 | 15% cross-hatch | 12% |
| | Draft | 102 | 47.8 | 0.30 | 2 | 10% lightning | 15% |
| | stock 0.30 mm | 121 | 68.8 | 0.30 | 2 | 15% cross-hatch | 12% |
| Elevator Block Carriage | **Structural** | 125 | 75.1 | 0.24 | 6 | 40% gyroid | 3% |
| | stock 0.24 mm | 73 | 40.7 | 0.24 | 2 | 15% cross-hatch | 5% |
| | Draft | 54 | 28.5 | 0.30 | 2 | 10% lightning | 9% |
| | stock 0.30 mm | 69 | 41.0 | 0.30 | 2 | 15% cross-hatch | 6% |
| Elevator Block Top | **Structural** | 161 | 95.1 | 0.24 | 6 | 40% gyroid | 6% |
| | stock 0.24 mm | 100 | 53.7 | 0.24 | 2 | 15% cross-hatch | 11% |
| | **Draft** | 70 | 37.6 | 0.30 | 2 | 10% lightning | 13% |
| | stock 0.30 mm | 89 | 53.1 | 0.30 | 2 | 15% cross-hatch | 9% |
| Pulley v3 | **Pulley** | 30 | 4.25 | 0.18 | 4 | 40% gyroid | 46% |
| | stock 0.18 mm | 30 | 3.79 | 0.18 | 2 | 15% cross-hatch | 50% |
| | Structural | 20 | 2.80 | 0.24 | 6 | 40% gyroid | 9% |
| | Draft | 16 | 2.24 | 0.30 | 2 | 10% lightning | 11% |
| Clamp Plate Inner | **Mount** | 20 | 9.35 | 0.24 | 4 | 30% gyroid | 0% |
| | stock 0.24 mm | 18 | 7.79 | 0.24 | 2 | 15% cross-hatch | 0% |
| | Structural | 21 | 9.87 | 0.24 | 6 | 40% gyroid | 0% |
| | Draft | 16 | 6.69 | 0.30 | 2 | 10% lightning | 0% |

Every slice was accepted and laid supports where the part has an overhang; the walls,
infill and layer height read back from the sliced file are the profile's. The figures of
every profile on every part, and of the variants weighed on the way (4 and 5 walls, 25% and
30% infill, cubic, a pulley at 0.24 mm), one line per slice, are in
[the build record's slices](../orchestration/print-profiles/slices-2026-12-06.jsonl).

## Open choice: cooling for stronger layers

**What it is.** The part-cooling fan runs between 40 and 90 percent of its speed for Generic
PETG (and for Orca's PolyLite PETG profile, the spool in the printer). Every source agrees a
high fan costs PETG layer strength: in one test, standing samples went from 65 percent of the
lying strength at stock settings to about 80 percent with the fan at 30 percent [test];
Polymaker recommends the fan off to 20 percent [vendor]; Bambu's own PETG profiles stop at 50
or 60 percent [Orca]. A bearing block or a bracket loaded across its layers is where it
shows.

**What the code does today.** The fan is a setting of the filament profile. A configuration's
profile may replace process settings only, and the slice service refuses a filament setting
in the overrides, by the rule that a filament or printer value is never replaced
([Accept settings](../../slice/README.md#accept-settings)). So none of the four profiles can
lower the fan.

| Option | What it takes | What a user sees | Cost |
|---|---|---|---|
| A. Keep the fan as Orca's profile has it | Nothing | Parts as the four profiles make them, layers at the filament profile's cooling | Layers perhaps 15 to 20 percent weaker across than they could be (one test, another printer) |
| B. Name a Bambu filament profile with less fan (Bambu PETG Basic for the H2S: 245 °C, fan 20 to 60 percent, flow limit 18 mm³/s) in the strength profiles | A change of the configuration only | The same menus; parts printed cooler and slower-cooled | The spool is PolyLite, which Orca's own profile for it holds to 11.5 mm³/s; Basic's higher limit could let the 0.6 mm nozzle under-extrude PolyLite, which only a print shows; the configuration then names a filament the group does not use |
| C. Let a profile replace a short list of cooling settings of the filament (the fan's least and most speed, the overhang fan) | A change of the configuration's and the plate configuration's contracts, the table of settings (filament settings in it, or a second list), the slice service's check and writing of the filament profile, and the wizard's advanced settings; tests on both sides | A fourth kind of override; the four profiles with the fan at 30 to 50 percent | A day or two of building; the rule that no filament value is replaced gives way for cooling, which cannot harm the printer |

**Recommended:** A now, and a test print of a Structural block, broken across its layers by
hand, against one printed with the fan lowered at the printer. If the layers split first, C.

**Not known:** how much the H2S's PETG on 0.62 mm lines gains from less fan; the one test was
on another printer with a 0.4 mm nozzle.

## What only printing shows

- Whether the bearings press into the blocks' bores, and by how much X-Y hole compensation
  should move them; the same for heat-set inserts in a Mount part and the bore of a pulley.
- Whether the Pulley profile's teeth mesh with a belt better than stock.
- Whether supports at a 0.24 mm gap and 0.5 mm beside the part come off PETG cleanly, and
  how the Pulley v3's flange looks after its supports come off.
- Whether Draft's lightning infill holds the blocks' top faces.
- The real print times, against Orca's estimates.

## Differences from the built-in default before

The built-in default offered PETG as Standard (stock 0.24 mm), Structural (stock 0.24 mm with
4 walls and 40% infill), Draft (stock 0.30 mm) and Fine (stock 0.18 mm), each with supports on.
By the owner's words "update our profiles to match", the four replace them; PLA's one
Standard profile is unchanged. A plate kept in a browser with the old Standard or Fine falls
back to Structural, PETG's first profile, with the wizard's notice that the profile is no
longer offered ([the wizard's guide](../../wizard/README.md#the-current-group)).
