# The PETG profiles of PenguinSlicer, and why each setting is what it is

PenguinSlicer is the web tool of FRC Team 6238, the Popcorn Penguins, that slices parts with
Orca Slicer for the team's Bambu Lab H2S, which carries a 0.6 mm nozzle. For each
filament it offers a short menu of named profiles, the settings most parts should be printed
with; every setting can still be changed for a plate in its Advanced settings. This guide
explains the four profiles offered for PETG: Structural, Pulley, Mount and Draft. PETG is
offered first because it is the team's default filament and the one it uses most. The team
prints other filaments too; PETG is where PenguinSlicer starts. It is also a common choice
across FRC: one team's report on Chief Delphi says
"Most printed parts that make it onto the robot are either PETG or PETG-CF"
([Chief Delphi, what filaments does your team use and why](https://www.chiefdelphi.com/t/3d-printing-what-filaments-does-your-team-use-and-why/504557)).

Two things to know before reading any figure here:

- **Every print time and filament weight in this guide is Orca Slicer's estimate from
  slicing** (Orca Slicer 2.4.2, on Sun 2026-12-06). None is a measurement of a print.
  Whether the time estimate includes the printer's preparation before the first layer
  (heating, levelling) is not confirmed.
- **None of the four profiles has been printed yet.** The settings rest on published tests,
  on makers' recommendations, on what FRC teams report, on Bambu Lab's own process profiles,
  and on reasoning from those. The second part of this guide lists the tests that would
  settle what those cannot.

The guide has two parts. The first part, from [The four profiles](#the-four-profiles)
through [What is left out, and why](#what-is-left-out-and-why), explains the profiles as
they are. The second part,
[Tests that would settle what is not confirmed](#tests-that-would-settle-what-is-not-confirmed),
describes the tests, and ends with the part-cooling fan.

## Terms

These terms keep one meaning throughout.

- A **profile** is one entry of PenguinSlicer's menu: a name, a purpose, a process profile, a
  filament profile, and a short list of settings that replace values of the process profile.
- A **process profile** is what Orca Slicer and Bambu Studio call a Process preset: layer
  height, walls, infill, speeds and supports.
- A **stock process profile** is one of Bambu Lab's process profiles for the H2S with the
  0.6 mm nozzle, exactly as Orca Slicer ships it. There are three: 0.18mm Balanced Quality,
  0.24mm Balanced Quality and 0.30mm Standard.
- A **filament profile** is what the slicers call a Filament preset: temperatures, the
  part-cooling fan and the flow limit. All four profiles use Generic PETG for the H2S.
- A **slice** is Orca Slicer's result for one part with one set of settings: its estimates
  of time and filament, and where it puts supports.
- A **stock slice** is a slice with a stock process profile and "Enable support" turned on,
  nothing else changed. It is what each profile is compared with.
- The **sliced parts** are the parts of the team's robot whose slices give the figures in
  this guide: the three elevator blocks, the Pulley v3 and the Clamp Plate Inner
  ([What the profiles cost on the sliced parts](#what-the-profiles-cost-on-the-sliced-parts)
  describes them).
- The **support gaps** are two settings: "Top Z distance", between the top of a support and
  the part above it, and "Support/object xy distance", between a support and the part
  beside it.
- A **test** is a question that the sources and slices leave open, with what would settle
  it: test prints for most, a further slice for one.
- A **test print** is a print made for a test.

The kinds of backing are named in plain words where they are used: a **published test** (a
measurement someone published), a **maker's recommendation** (from a filament or printer
maker, including the figures on a data sheet), a **team's report** (what an FRC team says
it does, on Chief Delphi), a **user's report** (what a user says on Bambu Lab's forum),
**Bambu's profiles** (what the profiles shipped in Orca Slicer hold), **Orca's
documentation**, a **slice**, and **reasoning** (a conclusion drawn here from the others,
with no source of its own).

## The four profiles

| Profile | For | Starts from |
|---|---|---|
| Structural | bearing blocks, brackets and other parts that carry load | 0.24mm Balanced Quality |
| Pulley | pulleys, gears and sprockets, where the teeth must be true | 0.18mm Balanced Quality |
| Mount | camera and electronics mounts, stiff, with room for inserts | 0.24mm Balanced Quality |
| Draft | a quick check of shape and fit, with the least filament | 0.30mm Standard |

Structural is first in the menu and Draft is last.

### What every profile shares

- **The filament profile is Generic PETG.** It prints at 255 °C, runs the part-cooling fan
  between 40 and 90 percent, and sets "Max volumetric speed" (the flow limit) to 12 mm³/s
  (Bambu's profiles). No profile changes any of it.
- **Supports are on.** The stock process profiles ship with "Enable support" off. Every
  profile turns it on and keeps the stock support type, tree supports placed automatically
  ("tree(auto)"). The choice rests on reasoning: Orca Slicer lays supports only under
  overhangs flatter than the "Threshold angle", so a part with no such overhang pays
  nothing (the Clamp Plate Inner sliced with supports on has no support in it, a slice),
  and a part with one prints badly without them. Bambu Lab's data sheet for its PETG Basic
  has, in its table of recommended settings, the one-line entry "Support Material: Turn
  On", with no explanation (maker's recommendation,
  [Bambu PETG Basic data sheet, a retailer's copy](https://www.additive-x.com/shop/mpattachments/file/viewonline/id/580/product_id/2330)).
- **Lines are 0.62 mm wide**, the stock value, so two walls are about 1.2 mm thick, four
  about 2.5 mm and six about 3.7 mm. Those figures are the line width times the count;
  neighbouring lines overlap a little, so the true thickness is slightly less.

### The flow limit sets the speed

The stock process profiles ask for fast walls (an outer wall of 200 mm/s at 0.18 mm and
0.24 mm layers). Generic PETG's flow limit of 12 mm³/s does not allow it. A 0.62 mm line
at the flow limit moves at about 107 mm/s at 0.18 mm layers, 80 mm/s at 0.24 mm and 65 mm/s
at 0.30 mm (reasoning, by arithmetic: the flow limit divided by the line's width and
height). Walls and infill of every PETG print are held to those speeds whatever the process
profile asks.

Two consequences appear later. Thicker layers do not print much faster in PETG, because the
same volume of plastic leaves the nozzle each second: on the Elevator Block Bottom Inner,
the largest of the three elevator blocks, the stock slice takes 137 minutes at 0.24 mm and
121 minutes at 0.30 mm. And a profile that adds filament adds time too, though less than in
proportion: Structural adds about 80 percent more filament for 50 to 70 percent more time
on the elevator blocks. Pulley is the exception. Its outer wall at 60 mm/s runs below the
speed the flow limit allows, and its thinner layers need more passes, so it takes longer
for less filament: 150 minutes for 67 g on the Elevator Block Carriage, against Structural's
125 minutes for 75 g (slices).

### Settings, profile by profile

The stock column holds the value all three stock process profiles share, unless it says
otherwise. A cell that says "stock" means the profile leaves the stock value alone.

| Setting | Stock | Structural | Pulley | Mount | Draft |
|---|---|---|---|---|---|
| Layer height | by process profile | 0.24 mm | 0.18 mm | 0.24 mm | 0.30 mm |
| Wall loops | 2 | 6 | 4 | 4 | stock |
| Sparse infill density | 15% | 40% | 40% | 30% | 10% |
| Sparse infill pattern | Cross Hatch | Gyroid | Gyroid | Gyroid | Lightning |
| Top shell layers | 3, and at least 0.8 mm (see below) | 5 | 5 | 5 | stock |
| Bottom shell layers | 3 | 5 | 5 | 5 | 2 |
| Walls printing order | Inner/Outer | stock | Inner/Outer/Inner | stock | stock |
| Precise wall | on | stock | off | stock | stock |
| Outer wall (under Speed) | 200 mm/s (120 at 0.30 mm) | stock | 60 mm/s | stock | stock |
| Enable support | off | on | on | on | on |
| Threshold angle | 30° | stock | stock | stock | 25° |
| Top Z distance | 0.2 mm (0.18 at 0.18 mm) | 0.24 mm | stock, 0.18 mm | 0.24 mm | stock, 0.2 mm |
| Support/object xy distance | 0.35 mm | 0.5 mm | 0.5 mm | 0.5 mm | stock |
| Bottom interface layers | 2 | stock | stock | stock | 0 |

Everything not in the table is the stock value in every profile: the 0.62 mm line width,
the aligned seam, two top interface layers on supports, "Elephant foot compensation" of
0.15 mm, and "X-Y hole compensation" and "X-Y contour compensation" of zero.

**The stock count of top layers.** The stock process profiles set "Top shell layers" to 3
and also "Top shell thickness" to 0.8 mm, and Orca Slicer adds top layers until that
thickness is met. A stock slice is therefore expected to have 5 top layers at 0.18 mm, 4 at
0.24 mm and 3 at 0.30 mm. If so, "Top shell layers 5" changes nothing on the top faces in
Pulley and adds one layer, not two, in Structural and Mount. These counts follow from
Orca Slicer's rule and are not confirmed by looking at a slice;
[Two settings that may change nothing](#two-settings-that-may-change-nothing) says how a
slice would confirm them. The stock "Bottom shell thickness" is zero, so a stock slice has
3 bottom layers at every layer height.

## Structural

Structural is for parts that carry load: the elevator blocks, brackets, clamps and
spacers. It starts from 0.24mm Balanced Quality and changes "Wall loops", the sparse
infill, "Top shell layers", "Bottom shell layers" and the support gaps.

**Layer height 0.24 mm (the stock value).** Bambu Lab describes this process profile as
"Strength profile for 0.6mm nozzle, prioritizing strength" (Bambu's profiles,
[the profile's file in Orca Slicer 2.4.2](https://github.com/OrcaSlicer/OrcaSlicer/blob/v2.4.2/resources/profiles/BBL/process/0.24mm%20Balanced%20Quality%20%40BBL%20H2S%200.6%20nozzle.json)).
A published test agrees with the choice in outline: CNC Kitchen printed hooks with a 0.4 mm
nozzle at layer heights from 0.05 to 0.4 mm and found them about equally strong from 0.05
to 0.2 mm, which is up to half the nozzle's width (hooks printed standing were strongest at
0.15 mm); at 0.3 mm, three quarters of the nozzle's width, hooks printed standing, loaded
across their layers, carried about half as much
([CNC Kitchen, layer height and strength](https://www.cnckitchen.com/blog/the-influence-of-layer-height-on-the-strength-of-fdm-3d-prints)).
A layer of 0.24 mm is 40 percent of a 0.6 mm nozzle, inside the range that tested strong.
That test was in PLA with another nozzle, so carrying it over to PETG at 0.6 mm is
reasoning, not measurement.

**Wall loops 6 (stock 2).** Four kinds of backing bear on it. The first three back walls
over infill and give no count; the fourth backs a wall thickness that four walls already
give.

- A published test's summary. CNC Kitchen sums up its own strength tests: "Increasing wall
  thickness usually adds more strength than increasing infill"
  ([CNC Kitchen, beginner's guide](https://www.cnckitchen.com/blog/the-beginner-3d-printing-guide-i-wish-i-had)).
- A maker's recommendation. Prusa's advice for PETG: "If you want to print truly solid
  parts, try to increase the number of perimeters instead of adding more infill"
  ([Prusa, PETG](https://help.prusa3d.com/article/petg_2059)).
- A team's report on printed bearing blocks, which names no material: "use wall thickness
  instead of infill percentage to increase strength and stiffness"
  ([Chief Delphi, 3D printed bearing block](https://www.chiefdelphi.com/t/3d-printed-bearing-block/425221)).
- Bambu's profiles. The process profile 0.20mm Strength, which Bambu Lab ships for
  its X1C with a 0.4 mm nozzle, has six wall loops of 0.42 mm, about 2.5 mm of wall, and
  25% infill, described as "higher strength of the prints, but more filament consumption
  and longer printing time". With the H2S's 0.62 mm lines, four walls match that thickness;
  Structural's six are about 3.7 mm, half as much again.

Six walls of 0.62 mm make about 3.7 mm of solid plastic around every bearing bore and bolt
hole, which is where a bearing block is loaded (reasoning). No source cited here says that
six walls rather than four or five are what the elevator blocks need;
[Strength of the Structural profile](#strength-of-the-structural-profile) would.

**Sparse infill density 40%, pattern Gyroid (stock 15% Cross Hatch).** One team's report
gives a range, without naming a material: "somewhere in the range of 20-40% to be the sweet
spot for infill"
([Chief Delphi, designing and producing 3D printed parts](https://www.chiefdelphi.com/t/designing-and-producing-3d-printed-parts/466812)).
Another poster in the same thread holds that infill adds little strength and that
perimeters add more. Structural sits at the top of the range. Gyroid has no straight planes
and nearly the same stiffness in every direction, which suits a block loaded from several
sides (reasoning). No published test cited here settles gyroid against cubic for strength
per gram. The slices show what gyroid costs: with cubic the Elevator Block Bottom Inner
takes 194 minutes against gyroid's 208, about 7 percent less, for nearly the same filament
(125 g against 124 g).

**Top shell layers 5 and Bottom shell layers 5 (stock 3 each).** Five layers of 0.24 mm are
1.2 mm of solid plastic on the faces that bolt against the robot. On the bottom that is two
layers more than a stock slice. On the top a stock slice is expected to have four layers
already, so the setting adds one
([Settings, profile by profile](#settings-profile-by-profile) gives the rule; the count is
not confirmed in a slice). The value of five is reasoning alone; no source gives a figure.

**Support gaps: Top Z distance 0.24 mm (stock 0.2), Support/object xy distance 0.5 mm
(stock 0.35).** PETG bonds to PETG strongly, and Prusa lists "Supports are hard to remove"
among PETG's drawbacks (maker's recommendation, [Prusa, PETG](https://help.prusa3d.com/article/petg_2059)).
For "Support/object xy distance", a user on Bambu Lab's forum reports: "I almost always
change the X/Y Spacing to .50" (a user's report,
[Bambu Lab forum, PETG support sticks too much](https://forum.bambulab.com/t/petg-support-sticks-to-much-advice-on-settings/12033)).
For "Top Z distance", the profile uses one full layer, 0.24 mm, against the stock 0.2 mm.
No source cited here backs that value. In the same forum thread one user went from 0.2 mm
to 0.35 mm on PETG and found that it "helped slightly", and 0.5 mm is offered only "as a
last resort", because it roughens the underside of the overhang. It is also not confirmed
that 0.24 mm slices differently from the stock 0.2 mm: Orca Slicer may place "Top Z
distance" in whole layers, in which case the stock 0.2 mm already becomes one layer of
0.24 mm and the setting changes nothing.
[Two settings that may change nothing](#two-settings-that-may-change-nothing) says how a
slice would settle that. Whether the supports release cleanly is for
[Support removal from PETG](#support-removal-from-petg).

## Pulley

Pulley is for pulleys, gears and sprockets, where the shape of the teeth matters more than
anything else. It starts from 0.18mm Balanced Quality, the finest layers the stock process
profiles give the 0.6 mm nozzle, which Bambu Lab describes as "High quality profile for
0.6mm nozzle, prioritizing print quality and strength".

**Layer height 0.18 mm (the stock value).** A pulley printed with its axis upright has its
whole tooth outline drawn in every layer, so the layer height shapes the edges of the
flanges more than the teeth (reasoning). No source cited here backs 0.18 mm over 0.24 mm
for the teeth, and no test below compares the two. On the Pulley v3 the layer height also goes with
whether Orca Slicer supports the top flange;
[The top flange of the Pulley v3](#the-top-flange-of-the-pulley-v3) gives what the slices
show.

**Wall loops 4 (stock 2).** Teams' reports on printed pulleys are consistent: "4+ walls
always", and "4 walls with a .4mm nozzle will completely fill in the pulley tooth where 2
walls does not"
([Chief Delphi, slicer settings for 3D printed pulleys](https://www.chiefdelphi.com/t/slicer-settings-for-3d-printed-pulleys/413372)).
With 0.62 mm lines four walls are about 2.5 mm, more than the 1.6 mm of that report, so the
teeth are expected to be solid (reasoning).

**Walls printing order Inner/Outer/Inner (stock Inner/Outer), Precise wall off (stock
on).** Orca's documentation recommends Inner/Outer/Inner "for the best external surface
finish and dimensional accuracy", says it "requires a minimum of 3 walls to be effective",
and names
its cost: overhangs print worse, because the outer wall has no inner wall beside it to lean
on
([Orca Slicer wiki, walls and surfaces](https://www.orcaslicer.com/wiki/print_settings/quality/quality_settings_wall_and_surfaces.html)).
Precise wall adjusts the spacing between the outer and inner wall in the Inner/Outer order
([Orca Slicer wiki, precision](https://www.orcaslicer.com/wiki/print_settings/quality/quality_settings_precision.html)),
and Orca Slicer ignores it with any other order, saying so in a warning on every slice: "The
precise wall option will be ignored for outer-inner or inner-outer-inner wall sequences."
Turning Precise wall off changes nothing in the sliced result and removes the warning
(slice). That Inner/Outer/Inner gives truer teeth is the claim of Orca's documentation; no
published test cited here checks it on pulley teeth.

**Outer wall, under Speed, 60 mm/s (stock 200 mm/s, about 107 mm/s reached under the flow
limit).** Sixty is the outer wall speed of Bambu Lab's 0.20mm Strength process profile for
the X1C with a 0.4 mm nozzle (Bambu's profiles). A slower outer wall is common advice for
accurate outlines, but no published test cited here measures outer wall speed against tooth
accuracy, so this value is reasoning. It costs almost nothing on a small pulley: the
Pulley v3 takes 30 minutes with the profile and 30 minutes as a stock slice.

**Sparse infill density 40%, pattern Gyroid (stock 15% Cross Hatch).** Teams' reports for
pulleys run from 20 to 80 percent, and only one of them is for PETG
([the pulley thread](https://www.chiefdelphi.com/t/slicer-settings-for-3d-printed-pulleys/413372)):
20 to 30% gyroid and 75% (with "diminishing returns" above), both in carbon-fibre
polycarbonate, and 80% cubic in PETG. On a small pulley the choice hardly matters, because
four walls leave little room for infill: the Pulley v3 takes 4.25 g with the profile and
4.10 g in a slice with four walls and 100% infill, supports included in both (slices). The
two are not a like-for-like pair: the second keeps the stock "Walls printing order", "Top
shell layers", "Bottom shell layers" and "Support/object xy distance", so the difference in
weight is not the infill's alone. Together they show only that this pulley has almost no
room for infill. The density matters on larger pulleys and gears, where 40% follows
Structural.

**Bottom shell layers 5 (stock 3) and Top shell layers 5.** They make the flanges and hub
faces solid (reasoning). On the top faces a stock slice at 0.18 mm layers is expected to
have five layers already, from the stock "Top shell thickness" of 0.8 mm, so "Top shell
layers 5" is expected to change nothing there; that is not confirmed in a slice
([Settings, profile by profile](#settings-profile-by-profile)).

**Support gaps: Support/object xy distance 0.5 mm (stock 0.35); Top Z distance stock,
0.18 mm.** A "Support/object xy distance" of 0.5 mm keeps supports from bonding to the
teeth, on the same backing as Structural's. One team reports "100% XY separation" for the
supports of its PETG pulleys
([the pulley thread](https://www.chiefdelphi.com/t/slicer-settings-for-3d-printed-pulleys/413372)).
That is PrusaSlicer's setting, a percentage of the line width: about 0.45 mm with a 0.4 mm
nozzle, close to the 0.5 mm here. The stock "Top Z distance" at this layer height is
already one layer.

### The top flange of the Pulley v3

The Pulley v3 has a flange at each end that stands 1.6 mm proud of the teeth, so the
underside of the top flange is a flat ledge printed over air. At 0.18 mm layers Orca Slicer
supports that ledge, with Pulley and as a stock slice alike: with Pulley, 46 percent of the
pulley's 4.25 g is support, standing outside the part under the flange's rim. Sliced at
0.24 mm layers the same pulley gets little support (11 percent of 2.44 g as a stock slice,
9 percent of 2.80 g with Structural) and the ledge is left bare (slices).

A flat ledge over air needs support at any layer height, so the difference is not a
property of 0.18 mm layers. It is how Orca Slicer detects supports on this part, seen in
the slices and not explained. On this part, the Pulley profile's 0.18 mm layers are what
gets the flange supported; another flanged pulley may slice differently.

Teams' reports prefer to avoid the question in the design: chamfer the flange so it needs
no support, or print the flange as a separate piece
([the pulley thread](https://www.chiefdelphi.com/t/slicer-settings-for-3d-printed-pulleys/413372)).
That is a change to the part, which no profile can make.

## Mount

Mount is for camera and electronics mounts: parts that must be stiff, are loaded lightly,
and often take heat-set inserts. It starts from 0.24mm Balanced Quality, for the reasons
given under Structural, and is a lighter Structural.

**Wall loops 4 (stock 2).** Four walls are about 2.5 mm of solid plastic around each hole,
which is what a heat-set insert melts into. CNC Kitchen's guide to inserts gives no wall
count; it says to size the bore from a sample piece printed with "the same settings for wall
thickness and infill" as the real part
([CNC Kitchen, heat-set inserts](https://www.cnckitchen.com/blog/tips-and-tricks-for-heat-set-inserts)).
The count of four is reasoning: enough solid plastic around an insert, and walls rather than
infill for stiffness, as under Structural.

**Sparse infill density 30%, pattern Gyroid (stock 15% Cross Hatch).** Thirty percent is
the middle of the 20 to 40 percent range of the one team's report quoted under Structural.
A mount's stiffness comes mostly from its shape and its walls, so the infill is lower than
Structural's; gyroid suits a mount, which is shaken from every direction (reasoning). No
published test cited here settles the figure.

**Top shell layers 5 and Bottom shell layers 5 (stock 3 each).** Solid faces under screw
heads and against the robot (reasoning). As in Structural, the top is expected to gain one
layer over a stock slice and the bottom two.

**Support gaps: as Structural**, Top Z distance 0.24 mm and Support/object xy distance
0.5 mm, with the same unconfirmed point: 0.24 mm may slice the same as the stock 0.2 mm.

One limit no profile removes: PETG is not a stiff plastic. In a published test its bending
modulus was 1,900 MPa against PLA's 3,300
([CNC Kitchen, comparing PLA, PETG and ASA](https://cnckitchen.com/blog/comparing-pla-petg-amp-asa-feat-prusament)).
A camera mount that shakes needs a thicker or ribbed section in its design.

## Draft

Draft is for checking a part's shape and fit before printing it for the robot. It uses the
least filament that still gives true outlines. It starts from 0.30mm Standard, the thickest
layers the stock process profiles give the 0.6 mm nozzle.

**Wall loops 2 (the stock value).** The outline, the holes and the fit of a part are all
walls. Two walls draw the same outline as the other profiles draw. The printed holes can
still differ, since the profiles print different numbers of walls and different layers, and
more walls around a bore are expected to shrink it more. A Draft print therefore checks
shape and clearance fits, not press fits (reasoning);
[Press fits and hole compensation](#press-fits-and-hole-compensation) would show how far
the two differ.

**Sparse infill density 10%, pattern Lightning (stock 15% Cross Hatch).** Lightning infill
grows only where a top surface above needs something to rest on, and leaves the rest of the
inside empty. On the Elevator Block Top, 10% Lightning takes 39.6 g where 10% Cross Hatch
takes 49.0 g, everything else as 0.30mm Standard with supports on (slices). Whether so
little infill holds up long top faces in PETG is for
[Draft's infill under long top faces](#drafts-infill-under-long-top-faces).

**Bottom shell layers 2 (stock 3).** The build plate supports the bottom face, and two
layers of 0.30 mm are 0.6 mm (reasoning). "Top shell layers" stays at the stock 3, because
the top faces rest on sparse infill.

**Threshold angle 25° (stock 30°).** Overhangs flatter than the "Threshold angle", measured
from the build plate, are supported, so 25° supports fewer faces than the stock 30° and
uses less filament. No source backs the value. Bambu Lab's data sheet for PETG Basic lists
a "Max Overhang Angle" of about 70° (maker's recommendation,
[the Bambu data sheet](https://www.additive-x.com/shop/mpattachments/file/viewonline/id/580/product_id/2330)).
Read as 70° from upright, that is 20° from the build plate, but the data sheet does not say
at what layer height or nozzle the figure holds, so 25° does not follow from it. At Draft's
0.30 mm layers a 25° slope moves each layer out by 0.64 mm, more than one 0.62 mm line, and
a 30° slope by 0.52 mm (reasoning, by arithmetic). The faces between 25° and 30° that Draft
leaves unsupported are therefore expected to print rough. Whether that is acceptable in a
draft is for [Draft's unsupported overhangs](#drafts-unsupported-overhangs).

**Bottom interface layers 0 (stock 2).** Where a support stands on the part itself, the
stock process profile prints two dense layers under its foot. A draft does not need them
(reasoning).

Draft sets neither of the support gaps, so both are as the stock process profile has them.
The stock "Top Z distance" of 0.2 mm may slice as one whole layer, 0.30 mm, at Draft's
layer height; that is not confirmed.

## What the profiles cost on the sliced parts

The sliced parts:

- **The three elevator blocks** (Elevator Block Bottom Inner, Elevator Block Carriage and
  Elevator Block Top) are the bearing blocks of the robot's elevator. The Elevator Block
  Bottom Inner is the largest, 88.9 × 63.5 × 82.55 mm.
- **The Pulley v3** is a flanged belt pulley 19.05 mm across and 17.78 mm tall, printed with
  its axis upright.
- **The Clamp Plate Inner** is a flat part 4.76 mm thick with bolt holes. None of the
  sliced parts is a camera mount. On the robot the Clamp Plate Inner would be printed with
  Structural; it is used here only to show what Mount costs on a small flat part.

The table below is **the cost table**. Each row is one part, alone on the plate in the
orientation it is printed in, and each column is that same part sliced another way: as a
stock slice of 0.24mm Balanced Quality, then with each of the four profiles. Every slice has
supports on. Each figure is Orca Slicer's estimate of the print time in minutes and of the
filament in grams, supports included. Read along a row to compare the profiles on one part.

| Part | Stock 0.24 mm | Structural | Mount | Pulley | Draft |
|---|---|---|---|---|---|
| Elevator Block Bottom Inner | 137 min, 69.3 g | 208 min, 123.8 g | 182 min, 105.5 g | 259 min, 112.7 g | 102 min, 47.8 g |
| Elevator Block Top | 100 min, 53.7 g | 161 min, 95.1 g | 140 min, 80.9 g | 195 min, 85.6 g | 70 min, 37.6 g |
| Elevator Block Carriage | 73 min, 40.7 g | 125 min, 75.1 g | 107 min, 63.4 g | 150 min, 67.0 g | 54 min, 28.5 g |
| Clamp Plate Inner | 18 min, 7.8 g | 21 min, 9.9 g | 20 min, 9.4 g | 25 min, 9.4 g | 16 min, 6.7 g |
| Pulley v3 | 19 min, 2.4 g | 20 min, 2.8 g | 20 min, 2.8 g | 30 min, 4.3 g | 16 min, 2.2 g |

What the table shows:

- **Structural** is the heaviest profile on every part. On the elevator blocks it takes
  51 to 72 percent more time than the stock slice and 77 to 84 percent more filament. That
  is the price of six walls and 40% infill.
- **Mount** sits between the stock slice and Structural: on the elevator blocks about a
  third to a half more time than the stock slice, and about 13 percent less time and 15 percent less
  filament than Structural. On the Clamp Plate Inner it costs two minutes and a gram and a half over
  the stock slice.
- **Pulley** is the slowest profile on a large part, slower than Structural with less
  filament: its 0.18 mm layers and slow outer wall cost time, not plastic. On the Pulley v3
  it takes 30 minutes against the stock slice's 19 at 0.24 mm; nearly half of its 4.3 g is
  the support under the top flange
  ([The top flange of the Pulley v3](#the-top-flange-of-the-pulley-v3)). Against a stock
  slice at its own 0.18 mm layer height the Pulley profile costs no time and half a gram
  (30 minutes and 3.8 g).
- **Draft** is the fastest and lightest on every part: on the elevator blocks under half
  of Structural's time and under two fifths of its filament, and a quarter to three tenths
  less time and filament than the stock slice. On small parts it saves little.

## What is left out, and why

**No hole compensation.** "X-Y hole compensation" and "X-Y contour compensation" stay at
zero in every profile. Orca's documentation says to find their values by calibration "for
your printer and filament combination"
([Orca Slicer wiki, precision](https://www.orcaslicer.com/wiki/print_settings/quality/quality_settings_precision.html)):
there is no value that is right before a test print. Because no profile sets them, a hole
in a Draft print is drawn with the same compensation as the same hole in a Structural
print. The printed holes can still differ, as said under [Draft](#draft). The value is for
[Press fits and hole compensation](#press-fits-and-hole-compensation).

**No fifth profile.** The kinds of printed part that the teams' reports cited here name are
pulleys, gears, bearing blocks, brackets, spacers, hard stops, mounts and fit checks, and
wheel tread in TPU, which is another filament. The four profiles cover each of the others
(spacers, clamps and hard stops carry load, so Structural), and none of the teams' reports
cited here names a kind the four leave out.

**No change to the filament profile.** The profiles replace settings of the process
profile only. Temperature, flow limit and the part-cooling fan are as Generic PETG has
them. [The part-cooling fan](#the-part-cooling-fan) describes what a lower fan might gain.

**No maker's filament profile.** The team's PETG spool is Polymaker PolyLite PETG. Orca
Slicer's PolyLite PETG profile for the H2S has the same temperature (255 °C) and fan range
(40 to 90 percent) as Generic PETG and a flow limit of 11.5 mm³/s against 12 (Bambu's
profiles). Generic PETG is kept, since the difference would not show in a part and
PenguinSlicer's filament choice "PETG" stays free of one maker's spool.

**No second material for supports.** A support interface in a material that does not bond
to PETG can release cleanly. In
[the forum thread](https://forum.bambulab.com/t/petg-support-sticks-to-much-advice-on-settings/12033)
one user suggests it, noting that it takes longer, and another reports a PLA interface on
PETG that did not work (users' reports). It needs a second filament loaded, and the team's
H2S feeds from one spool.

**Limits no profile removes.** These are limits of the material, the nozzle and the part's
design, not settings:

- PETG softens early. The makers give a heat deflection temperature (the temperature at
  which a loaded test bar has bent by a set amount) at 1.8 MPa of 65 °C for Bambu PETG
  Basic and 75 °C for PolyLite PETG (maker's recommendation,
  [the Bambu data sheet](https://www.additive-x.com/shop/mpattachments/file/viewonline/id/580/product_id/2330)
  and
  [Polymaker, PolyLite PETG data sheet](https://wiki.polymaker.com/polymaker-products/more-about-our-products/documents/technical-data-sheets/petg-pet/polylite-tm-petg)).
  Teams report printed pulleys in PLA+, Onyx and carbon-fibre polycarbonate melting where a
  belt skipped or rubbed
  ([the pulley thread](https://www.chiefdelphi.com/t/slicer-settings-for-3d-printed-pulleys/413372));
  PETG softens earlier than the last two. A pulley or bracket that gets that hot needs
  another material.
- Teams' experience with printed bearing blocks is mixed. In
  [the bearing block thread](https://www.chiefdelphi.com/t/3d-printed-bearing-block/425221)
  one poster relays, second hand, that blocks "exploded" in a match, and another team
  "successfully used printed bearing blocks for drivetrain, intake linkages, and other
  mechanisms". Neither names PETG. The Structural profile makes a block as strong as PETG
  and these settings allow; it does not make every block strong enough.
- A team reports that PETG "tends to experience a sort of brittle failure mode" under sharp
  impact
  ([Chief Delphi, what filaments does your team use and why](https://www.chiefdelphi.com/t/3d-printing-what-filaments-does-your-team-use-and-why/504557)).
- Teeth of 2 mm pitch are too small for a 0.62 mm line to draw well (reasoning). The Pulley
  profile suits larger pitches. The pitch of the Pulley v3 is not given in this guide;
  whether its teeth are drawn well is for
  [Pulley tooth mesh and the flange](#pulley-tooth-mesh-and-the-flange).

## Tests that would settle what is not confirmed

Each test below says what would be printed or sliced, what would be looked at or measured,
and which setting it would adjust. They are listed in no order of importance.

### Two settings that may change nothing

**Question.** Does "Top Z distance" of 0.24 mm in Structural and Mount slice differently
from the stock 0.2 mm, and how many top layers does a stock slice have at each layer
height?

**Slice.** No print is needed. One elevator block with Structural, and the same again with
only "Top Z distance" returned to 0.2 mm. One part as a stock slice of each of the three
stock process profiles.

**Look at.** In the layer preview: the distance between the top of a support and the part
above it in the two Structural slices, and the number of top layers under a top face in
each stock slice (expected: 5 at 0.18 mm, 4 at 0.24 mm, 3 at 0.30 mm).

**Adjusts.** If the two Structural slices are the same, "Top Z distance" 0.24 mm does
nothing in Structural and Mount, and
[Support removal from PETG](#support-removal-from-petg) is a test of the stock value. If
the stock counts are as expected, "Top shell layers 5" does nothing in Pulley and adds one
layer in Structural and Mount. Either way the guide's statements about the two settings
become confirmed or are corrected.

### Press fits and hole compensation

**Question.** Do bearings press into the elevator blocks' bores, heat-set inserts seat in a
Mount part, and a shaft fit a pulley's bore, and if not, by how much are the holes off?

**Print.** One elevator block with Structural (or a cut-down piece of it holding one bearing
bore, to save filament); a small Mount part with a row of insert bores of stepped diameters,
as CNC Kitchen's insert guide describes; the Pulley v3 with Pulley. Also the Structural
piece again with Draft, to see how far a hole in a Draft print differs from the same hole
in a Structural print.

**Look at.** Measure each bore with calipers against its drawn size, and try the real
bearing, insert and shaft. Note whether the misfit is the same at the first layers as higher
up: a bore tight only at the bottom points at the first layer, not at the holes in general.
Compare the same bore in the Draft and Structural prints.

**Adjusts.** "X-Y hole compensation", in the profile whose part was measured; Structural,
Mount and Pulley print different walls and may need different values. The value is
understood to move each wall of the hole, so the diameter changes by twice the value and
the setting is half the measured difference in diameter: a bore 0.2 mm under its drawn
diameter takes 0.1 mm. Orca's documentation does not state this, so the first corrected
print confirms it. A misfit only at the bottom adjusts "Elephant foot compensation" (stock
0.15 mm). For inserts, the result may instead be a bore diameter to draw in CAD. The Draft
comparison adjusts no setting: it says whether a Draft print predicts a press fit.

### Support removal from PETG

**Question.** Do supports with a Top Z distance of 0.24 mm and a Support/object xy distance
of 0.5 mm come off PETG by hand, and what does the surface above them look like?

**Print.** An elevator block with Structural: all three get supports (3 to 7 percent of
their filament).

**Look at.** Whether the supports break away whole, by hand or with pliers; whether any is
bonded to a wall or inside a bore; how rough the supported underside is.

**Adjusts.** "Top Z distance" in Structural and Mount: larger if the supports are bonded
(the last resort in
[the forum thread](https://forum.bambulab.com/t/petg-support-sticks-to-much-advice-on-settings/12033)
is 0.5 mm), smaller if they fall off and the underside sags. "Support/object xy distance"
if supports are bonded to walls. The result also says whether Draft and Pulley, which keep
the stock "Top Z distance", need the same change. If
[Two settings that may change nothing](#two-settings-that-may-change-nothing) shows that
0.24 mm slices the same as the stock 0.2 mm, this test is of the stock value.

### Pulley tooth mesh and the flange

**Question.** Do the teeth of a pulley printed with Pulley fit the belt better than those of
a stock slice, and is the top flange clean after its supports come off?

**Print.** The Pulley v3 twice: with Pulley, and as a stock slice of 0.18mm Balanced
Quality.

**Look at.** Wrap the belt around each and compare how it seats in the teeth; measure the
diameter over the teeth against the drawing; run each under load if a rig is at hand. On the
Pulley print, look at the underside of the top flange after the supports are off, and at the
rim of the flange, where Inner/Outer/Inner makes overhangs print worse.

**Adjusts.** "Walls printing order" and "Outer wall" (under Speed) in Pulley: if the stock slice's teeth
are as good, the two settings are not earning their place. "Wall loops" if the teeth are not
solid. If the flange's underside is poor, the remedy is in the part (a chamfered flange),
or in "Top Z distance" for Pulley.

### Draft's infill under long top faces

**Question.** Does 10% Lightning infill hold the elevator blocks' long top faces without
sagging or holes in PETG?

**Print.** The Elevator Block Top with Draft.

**Look at.** The top faces: sagging between the infill's branches, gaps in the first solid
layer, and whether the three layers of "Top shell layers" close the surface.

**Adjusts.** "Sparse infill density" in Draft (upward), or "Top shell layers" (stock 3), or
the pattern back to Cross Hatch at 10%, which costs about 9 g more on this part.

### Draft's unsupported overhangs

**Question.** Do faces sloped between 25° and 30° from the build plate, which Draft leaves
unsupported, print well enough for a check of shape and fit at 0.30 mm layers?

**Print.** With Draft, a part that has such faces. If none of the sliced parts has one, a
small piece with faces at 25°, 30° and 35° from the build plate serves.

**Look at.** The underside of each sloped face: lines that droop or do not bond to the
layer below, and whether the roughness changes a dimension that a fit check would read.

**Adjusts.** "Threshold angle" in Draft: back to the stock 30° if the faces between 25° and
30° are too rough for a fit check.

### Real print times against the estimates

**Question.** How far are Orca Slicer's time estimates from the H2S's real times with these
profiles?

**Print.** Nothing extra: time every test print above.

**Look at.** The printer's real time from start of the first layer to the end, against Orca
Slicer's estimate for the same slice (the cost table has it for the sliced parts with their
profiles). Note the printer's preparation before the first layer
separately, since it is not confirmed whether the estimate includes it.

**Adjusts.** No setting. It says how far the times in this guide can be trusted, and
whether the costs and savings in the cost table hold in proportion.

### Strength of the Structural profile

**Question.** Are six walls and 40% infill more than the elevator blocks need, given that
four walls already match the wall thickness of Bambu Lab's 0.20mm Strength process profile for
the X1C, and
does gyroid earn its extra time over cubic?

**Print.** One elevator block with Structural and one or two lighter variants. The slices
give their cost on the Elevator Block Bottom Inner: four walls with 40% gyroid, 198 minutes
and 112 g; five walls with 30% gyroid, 188 minutes and 112 g; six walls with 40% cubic, 194
minutes and 125 g; against Structural's 208 minutes and 124 g.

**Look at.** Load each block the way the elevator loads it until it fails or clearly
exceeds the load it will see, and note where it breaks: through the walls around a bore, or
between layers.

**Adjusts.** "Wall loops", "Sparse infill density" and "Sparse infill pattern" in
Structural. A block that breaks between layers points at
[the part-cooling fan](#the-part-cooling-fan) rather than at walls or infill.

### A real mount

**Question.** Does a camera mount printed with Mount hold a camera steady?

**Print.** A camera mount of the robot with Mount; none is among the sliced parts.

**Look at.** Whether the camera's picture shakes with the robot moving, and whether inserts
hold when the screws are tightened.

**Adjusts.** "Wall loops" and "Sparse infill density" in Mount, though a mount that shakes
is more likely to need a stiffer shape than a setting.

### The part-cooling fan

The profiles leave the part-cooling fan as the Generic PETG filament profile sets it: between
40 and 90 percent, with 90 percent on overhangs.

Some sources support printing PETG with less fan for stronger bonds between layers:

- A published test. CNC Kitchen writes that "Usually, part cooling decreases layer
  adhesion". In its PETG series, samples printed standing, so that the load pulls the layers
  apart, broke at 34 MPa with standard settings, about 65 percent of the 52 MPa of samples
  printed lying. Printed hot, slowly and with no fan they reached 44 MPa, about 75 percent of
  the 59 MPa those settings reached lying, and a further set with the fan at 30 percent
  "reached over 80% layer adhesion"
  ([CNC Kitchen, transparent prints are stronger](https://www.cnckitchen.com/blog/transparent-fdm-3d-prints-are-clearly-stronger)).
  The series changed temperature, speed, layer height (0.12 mm) and flow together with the
  fan, on other equipment, so it does not say what the fan alone does on the H2S. Within
  the series the fan at 30 percent gave better bonds than no fan, whose prints had printing
  problems, so it argues for a low fan, not for none.
- Makers' recommendations. Polymaker recommends the fan "OFF-20%" for PolyLite PETG and
  printed its own test samples with the fan off
  ([the Polymaker data sheet](https://wiki.polymaker.com/polymaker-products/more-about-our-products/documents/technical-data-sheets/petg-pet/polylite-tm-petg)).
  Bambu Lab's data sheet for PETG Basic gives 0 to 60 percent
  ([the Bambu data sheet](https://www.additive-x.com/shop/mpattachments/file/viewonline/id/580/product_id/2330)),
  and
  Bambu's profiles for its own PETG on the H2S run the fan from 20 to 60 percent (PETG Basic)
  and 20 to 50 percent (PETG HF). Prusa advises, for the toughest PETG parts, to "try to turn
  off the print fan", and otherwise to cool PETG to keep detail and reduce stringing
  ([Prusa, PETG](https://help.prusa3d.com/article/petg_2059)).

The sources also show what the fan is for: detail, overhangs and less stringing. None
measured what less fan gains or costs on the H2S with 0.62 mm lines.

Less fan is therefore an option for a future PenguinSlicer feature: one that would let
variations on a profile be tested, the fan among them. It is on PenguinSlicer's list of future work as "Cooling for stronger PETG layers".

**Question.** Does a lower part-cooling fan make the bonds between layers stronger on the
H2S, and what does it cost on overhangs and bridges?

**Print.** A thin bar printed standing upright, so that bending it pulls its layers apart,
with Structural: several as the profile makes them and several with the part-cooling fan
lowered at the printer, since single bars scatter. A Structural elevator block is not the
specimen: at 75 to 124 g with six walls it cannot be broken by hand. One elevator block with the
fan lowered shows the cost.

**Look at.** Clamp each bar the same way at its foot and load its free end with hung
weights or a luggage scale until it breaks. Record the load at the break and whether the
bar broke between layers. On the elevator block, look at the overhangs and bridges, since
they are what a lower fan puts at risk.

**Adjusts.** Nothing in the four profiles as they are. Bars that break at a clearly higher
load with the lower fan, with overhangs that still print, are the evidence for building the
feature, and give the fan range to try first in it.

## Sources

Published tests and guides by a tester:

- [CNC Kitchen, the influence of layer height on strength](https://www.cnckitchen.com/blog/the-influence-of-layer-height-on-the-strength-of-fdm-3d-prints)
- [CNC Kitchen, the beginner's guide](https://www.cnckitchen.com/blog/the-beginner-3d-printing-guide-i-wish-i-had)
- [CNC Kitchen, transparent prints are stronger](https://www.cnckitchen.com/blog/transparent-fdm-3d-prints-are-clearly-stronger)
- [CNC Kitchen, comparing PLA, PETG and ASA](https://cnckitchen.com/blog/comparing-pla-petg-amp-asa-feat-prusament)
- [CNC Kitchen, tips and tricks for heat-set inserts](https://www.cnckitchen.com/blog/tips-and-tricks-for-heat-set-inserts)

Makers' recommendations and figures:

- [Bambu PETG Basic technical data sheet V2.0, a retailer's copy](https://www.additive-x.com/shop/mpattachments/file/viewonline/id/580/product_id/2330)
- [Polymaker, PolyLite PETG technical data sheet](https://wiki.polymaker.com/polymaker-products/more-about-our-products/documents/technical-data-sheets/petg-pet/polylite-tm-petg)
- [Prusa, PETG](https://help.prusa3d.com/article/petg_2059)

Teams' and users' reports:

- [Chief Delphi, slicer settings for 3D printed pulleys](https://www.chiefdelphi.com/t/slicer-settings-for-3d-printed-pulleys/413372)
- [Chief Delphi, 3D printed bearing block](https://www.chiefdelphi.com/t/3d-printed-bearing-block/425221)
- [Chief Delphi, designing and producing 3D printed parts](https://www.chiefdelphi.com/t/designing-and-producing-3d-printed-parts/466812)
- [Chief Delphi, what filaments does your team use and why](https://www.chiefdelphi.com/t/3d-printing-what-filaments-does-your-team-use-and-why/504557)
- [Bambu Lab forum, PETG support sticks too much](https://forum.bambulab.com/t/petg-support-sticks-to-much-advice-on-settings/12033)

Orca Slicer:

- [Orca Slicer wiki, walls and surfaces](https://www.orcaslicer.com/wiki/print_settings/quality/quality_settings_wall_and_surfaces.html)
- [Orca Slicer wiki, precision](https://www.orcaslicer.com/wiki/print_settings/quality/quality_settings_precision.html)
- Bambu's profiles as Orca Slicer 2.4.2 ships them, for every stock value in this guide
  but two:
  [the process profiles](https://github.com/OrcaSlicer/OrcaSlicer/tree/v2.4.2/resources/profiles/BBL/process)
  and [the filament profiles](https://github.com/OrcaSlicer/OrcaSlicer/tree/v2.4.2/resources/profiles/BBL/filament).
  The stock values of "Walls printing order" and "Precise wall" are Orca Slicer's own
  defaults, which Bambu's profiles do not change.
