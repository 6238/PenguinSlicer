# The built-in profiles, and why each setting is what it is

PenguinSlicer comes with a [built-in default](glossary.md#built-in-default): a short list of filaments, each with a few named [profiles](glossary.md#profile). A profile is a starting point for a kind of part. It names a set of Orca Slicer's print settings through its [Layers](glossary.md#layers) (Thin, Medium or Thick) and changes a handful of settings on top of them. You pick a profile on the Settings step, and you can still change any setting for the parts in front of you in [advanced settings](glossary.md#advanced-settings).

This page explains the four profiles the built-in default offers for PETG: Structural, Pulley, Mount and Draft. PETG comes first because it is a common choice for functional parts on Bambu Lab printers, and it is where PenguinSlicer started. The page says what each profile changes, why, what it costs in time and filament, what was left out on purpose, and which test prints would settle the points that are still open.

Two things to keep in mind before reading any figure here:

- Every print time and filament weight on this page is Orca Slicer's estimate from slicing (Orca Slicer 2.4.2, on Sun 2026-12-06). None is a measurement of a real print. Whether the time estimate includes the printer's preparation before the first layer (heating, levelling) is not confirmed.
- When these settings were chosen, none of the four profiles had been printed, and none of the tests at the end of this page has been run. The settings rest on published tests, on filament and printer makers' recommendations, on reports from people who print PETG on Bambu Lab printers, on the process profiles Bambu Lab ships with Orca Slicer, and on reasoning from those. Where a setting rests on reasoning alone, this page says so.

## The four profiles

| Profile | For | Layers | Orca print settings on the H2S's 0.6 mm nozzle |
|---|---|---|---|
| Structural | bearing blocks, brackets and other parts that carry load | Medium | 0.24mm Balanced Quality |
| Pulley | pulleys, gears and sprockets, where the teeth must be true | Thin | 0.18mm Balanced Quality |
| Mount | camera and electronics mounts, stiff, with room for inserts | Medium | 0.24mm Balanced Quality |
| Draft | a quick check of shape and fit, with the least filament | Thick | 0.30mm Standard |

The For column is each profile's purpose, which the wizard shows as the tooltip of the profile's entry in the Profile menu. Structural is first in the menu and Draft is last. A new set of parts starts on PETG with Structural.

### What Layers means

A profile does not name Orca's print settings directly. It names Layers, and PenguinSlicer looks up which of Orca's print settings that Layers means for the printer and nozzle the parts are sliced for. On the Bambu Lab H2S with its 0.6 mm nozzle, the printer this page was worked out on, Thin is 0.18mm Balanced Quality, Medium is 0.24mm Balanced Quality and Thick is 0.30mm Standard. These are Bambu Lab's own process profiles for that printer and nozzle, exactly as Orca Slicer ships them. This page calls them the stock print settings.

On printers other than the H2S, which of Orca's print settings each Layers takes was worked out by rule, not by slicing and checking each one. On a small nozzle Thin can take the same print settings as Medium, because Orca ships too few to fill all three. The profile's own changes are the same on every printer. Everything on this page about wall thickness and speed assumes the H2S's 0.6 mm nozzle and its 0.62 mm lines; on another nozzle the same counts of walls and layers give different thicknesses.

### The other built-in filaments

The built-in default also holds two filaments with one profile each:

- PLA, profile Standard, for everyday parts. It takes Medium and changes one thing: supports are on.
- G-Flex PETG, profile Standard, for tough parts that bend. It takes Medium and makes the same print setting changes as Structural. Its filament is sliced as Orca's Generic PETG with G-Flex's changes on top: a lower nozzle temperature (230 °C on a standard nozzle, 245 °C on a [High Flow](glossary.md#high-flow) one), a lower part-cooling fan at its minimum, and the maker's other figures. G-Flex PETG has not been printed yet.

A profile an [Onshape group](glossary.md#onshape-group) made for itself, in the [configuration area](glossary.md#configuration-area), has not been printed either. PenguinSlicer checks that such a profile's settings are ones Orca Slicer accepts, but nothing has been learned yet about how it prints. See [Filaments and profiles in the configuration area](filaments-section.md) for adding and changing profiles.

## What every profile shares

Three things are the same in all four PETG profiles.

### The filament is Generic PETG

All four slice with Orca's Generic PETG filament profile for the H2S. It prints at 255 °C, runs the part-cooling fan between 40 and 90 percent, and sets Max volumetric speed, the flow limit, to 12 mm³/s. These are Bambu Lab's values as Orca Slicer ships them, and they are the same for a standard and a High Flow nozzle. No PETG profile changes any filament setting.

### Supports are on

The stock print settings ship with Enable support off. Every profile turns it on and keeps the stock support type: tree supports, placed automatically.

The reasoning: Orca Slicer only lays supports under overhangs flatter than the Threshold angle, so a part with no such overhang pays nothing for supports being on. A part with one prints badly without them. One sliced part, a flat clamp, came out of a slice with supports on with no support in it at all. Bambu Lab's data sheet for its PETG Basic recommends supports on in its table of settings, without saying why ([Bambu PETG Basic data sheet, a retailer's copy](https://www.additive-x.com/shop/mpattachments/file/viewonline/id/580/product_id/2330)).

Supports on has one effect you will notice outside the slice: on the Layout step, parts must stand at least 12 mm apart while supports are on, against 5 mm with them off. With every built-in profile that 12 mm applies unless you turn supports off in advanced settings. The [limits](limits.md) page lists the figures.

### Lines are 0.62 mm wide

The line width is the stock value, 0.62 mm. So two walls are about 1.2 mm thick, four about 2.5 mm and six about 3.7 mm. Those figures are the line width times the count. Neighbouring lines overlap a little, so the true thickness is slightly less.

## The flow limit

The stock print settings ask for fast walls: an outer wall of 200 mm/s at 0.18 mm and 0.24 mm layers. Generic PETG's flow limit of 12 mm³/s does not allow it. Orca Slicer slows every line until the plastic it needs per second fits under the limit.

A 0.62 mm line at the flow limit moves at about:

| Layer height | Fastest speed under the flow limit |
|---|---|
| 0.18 mm (Thin) | about 107 mm/s |
| 0.24 mm (Medium) | about 80 mm/s |
| 0.30 mm (Thick) | about 65 mm/s |

That is arithmetic: the flow limit divided by the line's width and height. Walls and infill of every PETG print are held to those speeds, whatever the print settings ask for.

Two things follow, and they show up in the costs further down.

- Thicker layers do not print much faster in PETG. The same volume of plastic leaves the nozzle each second either way. On the largest sliced part, an elevator block of 88.9 × 63.5 × 82.55 mm, the stock print settings take 137 minutes at 0.24 mm layers and 121 minutes at 0.30 mm.
- A profile that adds filament adds time too, though less than in proportion. Structural adds about 80 percent more filament for 50 to 70 percent more time on the elevator blocks.

Pulley is the exception. Its outer wall at 60 mm/s runs below what the flow limit allows, and its thinner layers need more passes, so it takes longer for less filament: 150 minutes for 67 g on one elevator block, against Structural's 125 minutes for 75 g.

If you change a profile to print faster, raising wall speeds in advanced settings does little in PETG on this nozzle: the flow limit is what holds the speed down. Raising the flow limit itself means printing hotter or accepting worse layers, and no PETG profile does that.

## The settings, profile by profile

The table shows every setting any profile changes, with the value the stock print settings have. The stock column holds the value all three stock print settings share, unless it says otherwise. A cell that says stock means the profile leaves the stock value alone. The names are Orca Slicer's labels, as advanced settings shows them.

| Setting | Stock | Structural | Pulley | Mount | Draft |
|---|---|---|---|---|---|
| Layer height | from Layers | 0.24 mm | 0.18 mm | 0.24 mm | 0.30 mm |
| Wall loops | 2 | 6 | 4 | 4 | stock |
| Sparse infill density | 15% | 40% | 40% | 30% | 10% |
| Sparse infill pattern | Cross Hatch | Gyroid | Gyroid | Gyroid | Lightning |
| Top shell layers | 3, and at least 0.8 mm | 5 | 5 | 5 | stock |
| Bottom shell layers | 3 | 5 | 5 | 5 | 2 |
| Walls printing order | Inner/Outer | stock | Inner/Outer/Inner | stock | stock |
| Precise wall | on | stock | off | stock | stock |
| Outer wall (under Speed) | 200 mm/s (120 at 0.30 mm) | stock | 60 mm/s | stock | stock |
| Enable support | off | on | on | on | on |
| Threshold angle | 30° | stock | stock | stock | 25° |
| Top Z distance | 0.2 mm (0.18 at 0.18 mm) | 0.24 mm | stock, 0.18 mm | 0.24 mm | stock, 0.2 mm |
| Support/object xy distance | 0.35 mm | 0.5 mm | 0.5 mm | 0.5 mm | stock |
| Bottom interface layers | 2 | stock | stock | stock | 0 |

The layer height row is not a change the profile makes: it comes from the profile's Layers, and the figures are those of the H2S's 0.6 mm nozzle.

Everything not in the table is the stock value in every profile: the 0.62 mm line width, the aligned seam, two top interface layers on supports, Elephant foot compensation of 0.15 mm, and X-Y hole compensation and X-Y contour compensation of zero.

### The stock count of top layers

The stock print settings set Top shell layers to 3 and also Top shell thickness to 0.8 mm, and Orca Slicer adds top layers until that thickness is met. A stock slice is therefore expected to have 5 top layers at 0.18 mm, 4 at 0.24 mm and 3 at 0.30 mm. If so, Top shell layers 5 changes nothing on the top faces in Pulley, and adds one layer, not two, in Structural and Mount. These counts follow from Orca Slicer's rule and have not been confirmed by looking at a slice. The stock Bottom shell thickness is zero, so a stock slice has 3 bottom layers at every layer height.

### Structural

Structural is for parts that carry load: bearing blocks, brackets, clamps and spacers. It takes Medium and changes Wall loops, the sparse infill, Top shell layers, Bottom shell layers and the two support gaps.

Layer height, 0.24 mm, from Medium. Bambu Lab describes these print settings as a strength profile for the 0.6 mm nozzle ([the profile's file in Orca Slicer 2.4.2](https://github.com/OrcaSlicer/OrcaSlicer/blob/v2.4.2/resources/profiles/BBL/process/0.24mm%20Balanced%20Quality%20%40BBL%20H2S%200.6%20nozzle.json)). A published test agrees in outline. CNC Kitchen printed hooks with a 0.4 mm nozzle at layer heights from 0.05 to 0.4 mm. The hooks were about equally strong from 0.05 to 0.2 mm, which is up to half the nozzle's width. At 0.3 mm, three quarters of the nozzle's width, hooks printed standing and loaded across their layers carried about half as much ([CNC Kitchen, layer height and strength](https://www.cnckitchen.com/blog/the-influence-of-layer-height-on-the-strength-of-fdm-3d-prints)). A layer of 0.24 mm is 40 percent of a 0.6 mm nozzle, inside the range that tested strong. That test was in PLA with another nozzle, so carrying it over to PETG at 0.6 mm is reasoning, not measurement.

Wall loops 6 (stock 2). The sources agree that walls add more strength than infill, but none gives a count:

- CNC Kitchen sums up its own strength tests: thicker walls usually add more strength than more infill ([CNC Kitchen, beginner's guide](https://www.cnckitchen.com/blog/the-beginner-3d-printing-guide-i-wish-i-had)).
- Prusa's advice for PETG is to add perimeters rather than infill when you want truly solid parts ([Prusa, PETG](https://help.prusa3d.com/article/petg_2059)).
- People who print bearing blocks for robots advise using wall thickness, not infill percentage, for strength and stiffness ([a forum thread on printed bearing blocks](https://www.chiefdelphi.com/t/3d-printed-bearing-block/425221)).
- Bambu Lab's own 0.20mm Strength print settings for the X1 Carbon with a 0.4 mm nozzle use six walls of 0.42 mm, about 2.5 mm of wall, with 25% infill. With the H2S's 0.62 mm lines, four walls already match that thickness. Structural's six are about 3.7 mm, half as much again.

Six walls put about 3.7 mm of solid plastic around every bearing bore and bolt hole, which is where a bearing block takes its load. No source says six rather than four or five is what such a block needs. The strength test at the end of this page would settle it.

Sparse infill density 40%, pattern Gyroid (stock 15% Cross Hatch). People printing robot parts report 20 to 40 percent as the useful range, without naming a material, and others in the same discussion hold that infill adds little and perimeters add more ([a forum thread on designing printed parts](https://www.chiefdelphi.com/t/designing-and-producing-3d-printed-parts/466812)). Structural sits at the top of that range. Gyroid has no straight planes and nearly the same stiffness in every direction, which suits a block loaded from several sides. That is reasoning: no published test cited here settles gyroid against cubic for strength per gram. The slices show what gyroid costs. On the largest elevator block, cubic takes 194 minutes against gyroid's 208, about 7 percent less, for nearly the same filament (125 g against 124 g).

Top shell layers 5 and Bottom shell layers 5 (stock 3 each). Five layers of 0.24 mm are 1.2 mm of solid plastic on the faces that bolt against something. On the bottom that is two layers more than a stock slice. On the top a stock slice is expected to have four layers already, so the setting adds one. The value of five is reasoning alone.

Top Z distance 0.24 mm (stock 0.2) and Support/object xy distance 0.5 mm (stock 0.35). These are the support gaps: Top Z distance is the gap between the top of a support and the part above it, and Support/object xy distance is the sideways gap between a support and the part. PETG bonds to PETG strongly, and Prusa lists hard-to-remove supports among PETG's drawbacks. For the side gap, a user on Bambu Lab's forum reports almost always changing it to 0.5 mm for PETG ([Bambu Lab forum, PETG support sticks too much](https://forum.bambulab.com/t/petg-support-sticks-to-much-advice-on-settings/12033)). For the top gap, the profile uses one full layer, 0.24 mm. No source backs that exact value. In the same forum thread one user went from 0.2 mm to 0.35 mm and found it helped slightly, and 0.5 mm is offered only as a last resort, because a bigger gap roughens the underside of the overhang.

It is also not confirmed that 0.24 mm slices any differently from the stock 0.2 mm. Orca Slicer may place the top gap in whole layers, in which case the stock 0.2 mm already becomes one layer of 0.24 mm and the setting changes nothing.

### Pulley

Pulley is for pulleys, gears and sprockets, where the shape of the teeth matters more than anything else. It takes Thin, which on the H2S's 0.6 mm nozzle is 0.18mm Balanced Quality, the finest layers Bambu Lab ships for that nozzle. Bambu Lab describes it as a high quality profile prioritising print quality and strength.

Layer height, 0.18 mm, from Thin. A pulley printed with its axis upright has its whole tooth outline drawn in every layer, so the layer height shapes the edges of the flanges more than the teeth. No source backs 0.18 mm over 0.24 mm for the teeth. On one sliced pulley the layer height also decided whether Orca Slicer supported the top flange (see the next section).

Wall loops 4 (stock 2). Reports from people who print pulleys for robots are consistent: four walls or more, always, and four walls with a 0.4 mm nozzle fill the pulley tooth completely where two do not ([a forum thread on slicer settings for printed pulleys](https://www.chiefdelphi.com/t/slicer-settings-for-3d-printed-pulleys/413372)). With 0.62 mm lines four walls are about 2.5 mm, more than the 1.6 mm of that report, so the teeth are expected to be solid.

Walls printing order Inner/Outer/Inner (stock Inner/Outer), Precise wall off (stock on). Orca's documentation recommends Inner/Outer/Inner for the best outer surface and dimensional accuracy, says it needs at least three walls to be effective, and names its cost: overhangs print worse, because the outer wall has no inner wall next to it to lean on ([Orca Slicer wiki, walls and surfaces](https://www.orcaslicer.com/wiki/print_settings/quality/quality_settings_wall_and_surfaces.html)). Precise wall adjusts the spacing between the outer and inner wall in the Inner/Outer order only ([Orca Slicer wiki, precision](https://www.orcaslicer.com/wiki/print_settings/quality/quality_settings_precision.html)). With any other order, Orca Slicer ignores it and says so on every slice:

Orca Slicer: "The precise wall option will be ignored for outer-inner or inner-outer-inner wall sequences."

Turning Precise wall off changes nothing in the sliced result and removes that warning. That Inner/Outer/Inner gives truer teeth is the claim of Orca's documentation; no published test cited here checks it on pulley teeth.

Outer wall, under Speed, 60 mm/s (stock 200 mm/s, of which about 107 mm/s is reached under the flow limit). Sixty is the outer wall speed of Bambu Lab's 0.20mm Strength print settings for the X1 Carbon with a 0.4 mm nozzle. A slower outer wall is common advice for accurate outlines, but no published test cited here measures outer wall speed against tooth accuracy, so the value is reasoning. It costs almost nothing on a small pulley: the sliced pulley takes 30 minutes with the profile and 30 minutes with the stock 0.18 mm print settings.

Sparse infill density 40%, pattern Gyroid (stock 15% Cross Hatch). Reports for pulleys run from 20 to 80 percent: 20 to 30% gyroid and 75% (with diminishing returns above it), both in carbon-fibre polycarbonate, and 80% cubic in PETG. On a small pulley the choice hardly matters, because four walls leave little room for infill. The sliced pulley takes 4.25 g with the profile and 4.10 g in a slice with four walls and 100% infill, supports included in both. Those two slices differ in other settings too, so they show only that this pulley has almost no room for infill. The density matters on larger pulleys and gears, where 40% follows Structural.

Bottom shell layers 5 (stock 3) and Top shell layers 5. They make the flanges and hub faces solid. On the top faces, a stock slice at 0.18 mm layers is expected to have five layers already, so Top shell layers 5 is expected to change nothing there.

Support/object xy distance 0.5 mm (stock 0.35); Top Z distance left at the stock 0.18 mm. The side gap keeps supports from bonding to the teeth, on the same backing as Structural's. One report of PETG pulleys uses a side gap of 100 percent of the line width in PrusaSlicer, about 0.45 mm with a 0.4 mm nozzle, close to the 0.5 mm here. The stock top gap at this layer height is already one layer.

### The top flange of a flanged pulley

The sliced pulley is a flanged belt pulley 19.05 mm across and 17.78 mm tall, printed with its axis upright. Each flange stands 1.6 mm proud of the teeth, so the underside of the top flange is a flat ledge printed over air.

At 0.18 mm layers Orca Slicer supports that ledge, with Pulley and with the stock print settings alike. With Pulley, 46 percent of the pulley's 4.25 g is support, standing outside the part under the flange's rim. Sliced at 0.24 mm layers the same pulley gets little support (11 percent of 2.44 g with the stock print settings, 9 percent of 2.80 g with Structural), and the ledge is left bare.

A flat ledge over air needs support at any layer height, so the difference is not a property of 0.18 mm layers. It is how Orca Slicer detected supports on this part, seen in the slices and not explained. Another flanged pulley may slice differently. Check the Preview step for supports under a flange before you print.

People who print pulleys prefer to avoid the question in the design: chamfer the flange so it needs no support, or print the flange as a separate piece. That is a change to the part in Onshape, which no profile can make.

### Mount

Mount is for camera and electronics mounts: parts that must be stiff, are loaded lightly, and often take heat-set inserts. It takes Medium, for the reasons given under Structural, and is a lighter Structural.

Wall loops 4 (stock 2). Four walls are about 2.5 mm of solid plastic around each hole, which is what a heat-set insert melts into. CNC Kitchen's guide to inserts gives no wall count. It says to size the bore from a sample piece printed with the same wall and infill settings as the real part ([CNC Kitchen, heat-set inserts](https://www.cnckitchen.com/blog/tips-and-tricks-for-heat-set-inserts)). Four is reasoning: enough solid plastic around an insert, and walls rather than infill for stiffness.

Sparse infill density 30%, pattern Gyroid (stock 15% Cross Hatch). Thirty percent is the middle of the 20 to 40 percent range quoted under Structural. A mount's stiffness comes mostly from its shape and walls, so the infill is lower than Structural's. Gyroid suits a part shaken from every direction. No published test cited here settles the figure.

Top shell layers 5 and Bottom shell layers 5 (stock 3 each). Solid faces under screw heads and against whatever the mount is bolted to. As in Structural, the top is expected to gain one layer over a stock slice and the bottom two.

Top Z distance 0.24 mm and Support/object xy distance 0.5 mm, as Structural, with the same open point: 0.24 mm may slice the same as the stock 0.2 mm.

One limit no profile removes: PETG is not a stiff plastic. In a published test its bending modulus was 1,900 MPa against PLA's 3,300 ([CNC Kitchen, comparing PLA, PETG and ASA](https://cnckitchen.com/blog/comparing-pla-petg-amp-asa-feat-prusament)). A camera mount that shakes needs a thicker or ribbed section in its design, not a different profile.

### Draft

Draft is for checking a part's shape and fit before printing it for real. It uses the least filament that still gives true outlines. It takes Thick, which on the H2S's 0.6 mm nozzle is 0.30mm Standard, the thickest layers Bambu Lab ships for that nozzle.

Wall loops 2 (the stock value). A part's outline, its holes and its fit are all walls, and two walls draw the same outline as the other profiles draw. The printed holes can still differ, since the profiles print different numbers of walls and different layer heights, and more walls around a bore are expected to shrink it more. So a Draft print checks shape and clearance fits, not press fits.

Sparse infill density 10%, pattern Lightning (stock 15% Cross Hatch). Lightning infill grows only where a top surface above needs something to rest on, and leaves the rest of the inside empty. On one elevator block, 10% Lightning takes 39.6 g where 10% Cross Hatch takes 49.0 g, everything else as 0.30mm Standard with supports on. Whether so little infill holds up long top faces in PETG is one of the open tests.

Bottom shell layers 2 (stock 3). The build plate supports the bottom face, and two layers of 0.30 mm are 0.6 mm. Top shell layers stays at the stock 3, because the top faces rest on sparse infill.

Threshold angle 25° (stock 30°). Overhangs flatter than the Threshold angle, measured from the build plate, are supported, so 25° supports fewer faces than 30° and uses less filament. No source backs the value. Bambu Lab's PETG Basic data sheet lists a maximum overhang angle of about 70°. Read as 70° from upright, that is 20° from the build plate, but the data sheet does not say at what layer height or nozzle the figure holds, so 25° does not follow from it. At 0.30 mm layers a 25° slope moves each layer out by 0.64 mm, more than one 0.62 mm line, and a 30° slope by 0.52 mm. The faces between 25° and 30° that Draft leaves unsupported are therefore expected to print rough.

Bottom interface layers 0 (stock 2). Where a support stands on the part itself, the stock print settings print two dense layers under its foot. A draft does not need them.

Draft leaves both support gaps at the stock values. The stock top gap of 0.2 mm may slice as one whole layer, 0.30 mm, at Draft's layer height; that is not confirmed.

## What the profiles cost

The figures come from slicing five parts of a robot, each alone on the build plate in the orientation it would be printed in:

- Three elevator blocks: the bottom inner block (the largest, 88.9 × 63.5 × 82.55 mm), the top block and the carriage block. They are bearing blocks.
- A flanged belt pulley, 19.05 mm across and 17.78 mm tall, printed with its axis upright.
- A flat clamp, a part 4.76 mm thick with bolt holes. It would normally get Structural; it is here to show what Mount costs on a small flat part, since none of the sliced parts is a camera mount.

Each column is the same part sliced another way: with the stock 0.24mm Balanced Quality print settings and supports on, then with each of the four profiles. Each figure is Orca Slicer's estimate of print time in minutes and filament in grams, supports included. Read along a row to compare the profiles on one part.

| Part | Stock 0.24 mm | Structural | Mount | Pulley | Draft |
|---|---|---|---|---|---|
| Bottom inner elevator block | 137 min, 69.3 g | 208 min, 123.8 g | 182 min, 105.5 g | 259 min, 112.7 g | 102 min, 47.8 g |
| Top elevator block | 100 min, 53.7 g | 161 min, 95.1 g | 140 min, 80.9 g | 195 min, 85.6 g | 70 min, 37.6 g |
| Carriage elevator block | 73 min, 40.7 g | 125 min, 75.1 g | 107 min, 63.4 g | 150 min, 67.0 g | 54 min, 28.5 g |
| Flat clamp | 18 min, 7.8 g | 21 min, 9.9 g | 20 min, 9.4 g | 25 min, 9.4 g | 16 min, 6.7 g |
| Flanged pulley | 19 min, 2.4 g | 20 min, 2.8 g | 20 min, 2.8 g | 30 min, 4.3 g | 16 min, 2.2 g |

What the table shows:

- Structural is the heaviest profile on every part. On the elevator blocks it takes 51 to 72 percent more time than the stock print settings and 77 to 84 percent more filament. That is the price of six walls and 40% infill.
- Mount sits between the stock print settings and Structural. On the elevator blocks it takes about a third to a half more time than stock, and about 13 percent less time and 15 percent less filament than Structural. On the flat clamp it costs two minutes and a gram and a half over stock.
- Pulley is the slowest profile on a large part, slower than Structural with less filament: its 0.18 mm layers and slow outer wall cost time, not plastic. On the flanged pulley it takes 30 minutes against stock's 19 at 0.24 mm, and nearly half of its 4.3 g is the support under the top flange. Against the stock print settings at its own 0.18 mm layers, Pulley costs no extra time and half a gram (stock at 0.18 mm is 30 minutes and 3.8 g).
- Draft is the fastest and lightest on every part. On the elevator blocks it takes under half of Structural's time and under two fifths of its filament, and a quarter to three tenths less time and filament than stock. On small parts it saves little.

The practical reading: on a large part, the choice of profile can double the print time. Use Draft while the design is still moving, and Structural only for parts that really carry load.

## What is left out

### Hole compensation

X-Y hole compensation and X-Y contour compensation stay at zero in every profile. Orca's documentation says to find their values by calibration for your own printer and filament ([Orca Slicer wiki, precision](https://www.orcaslicer.com/wiki/print_settings/quality/quality_settings_precision.html)), so there is no value that is right before a test print. Because no profile sets them, a hole in a Draft print gets the same compensation as the same hole in a Structural print, though the printed holes can still differ (see Draft above). If your press fits come out tight, set X-Y hole compensation in advanced settings, or in your own profile.

### A fifth profile

The kinds of printed part people report making for robots are pulleys, gears, bearing blocks, brackets, spacers, hard stops, mounts and fit checks, and wheel tread in TPU, which is another filament. The four profiles cover each of the others: spacers, clamps and hard stops carry load, so they get Structural. None of the reports cited here names a kind of part the four leave out.

### Changes to the filament profile

The PETG profiles change print settings only. Temperature, flow limit and the part-cooling fan stay as Generic PETG has them. A lower fan might make stronger layers; the last test on this page describes what it would take to find out.

### A maker's filament profile

Orca Slicer's profile for Polymaker PolyLite PETG on the H2S has the same temperature (255 °C) and fan range (40 to 90 percent) as Generic PETG, and a flow limit of 11.5 mm³/s against 12. The difference would not show in a part, so PETG stays Generic PETG and does not depend on one maker's spool. G-Flex PETG is a separate filament in the built-in default because its maker's figures differ more.

### A second material for supports

A support interface in a material that does not bond to PETG can release cleanly. On Bambu Lab's forum one user suggests it, noting that it takes longer, and another reports a PLA interface on PETG that did not work. It needs a second filament loaded and a change of filament during each print, so no built-in profile uses it.

### Where the profiles do not slice

Every built-in profile is refused at the Preview step on the H2S's 0.8 mm nozzle. Orca Slicer refuses their supports there, and since every built-in profile has supports on, none of them slices on that nozzle. If you need to print on it, choose another nozzle on the Settings step, or use a profile with supports off: turn Enable support off in advanced settings, or save such a profile for your Onshape group. See [The H2S's 0.8 mm nozzle](settings-step.md#the-h2ss-08-mm-nozzle) and [Errors and warnings](errors.md#a-slice-that-fails).

### Limits no profile removes

These are limits of the material, the nozzle and the part's design, not of settings:

- PETG softens early. The makers give a heat deflection temperature at 1.8 MPa (the temperature at which a loaded test bar has bent by a set amount) of 65 °C for Bambu PETG Basic and 75 °C for PolyLite PETG ([the Bambu data sheet](https://www.additive-x.com/shop/mpattachments/file/viewonline/id/580/product_id/2330), [Polymaker, PolyLite PETG data sheet](https://wiki.polymaker.com/polymaker-products/more-about-our-products/documents/technical-data-sheets/petg-pet/polylite-tm-petg)). People report printed pulleys in PLA+, Onyx and carbon-fibre polycarbonate melting where a belt skipped or rubbed, and PETG softens earlier than the last two. A pulley or bracket that gets that hot needs another material.
- Experience with printed bearing blocks is mixed. In one forum thread a poster relays, second hand, that printed blocks broke apart in use, while another reports using printed bearing blocks successfully in drivetrains, intake linkages and other mechanisms ([the bearing block thread](https://www.chiefdelphi.com/t/3d-printed-bearing-block/425221)). Neither names PETG. Structural makes a block as strong as these settings allow in PETG; it does not make every block strong enough.
- People report that PETG tends to fail in a brittle way under sharp impact ([a forum thread on which filaments people use and why](https://www.chiefdelphi.com/t/3d-printing-what-filaments-does-your-team-use-and-why/504557)).
- Teeth of 2 mm pitch are too small for a 0.62 mm line to draw well. Pulley suits larger pitches.

## What tests would settle

Each test below says what to print or slice, what to look at, and which setting the result would adjust. They are in no particular order. None has been run.

### Two settings that may change nothing

Question: does Top Z distance 0.24 mm in Structural and Mount slice differently from the stock 0.2 mm, and how many top layers does a stock slice have at each layer height?

Slice, no print needed: one elevator block with Structural, and the same again with only Top Z distance put back to 0.2 mm. Then one part with each of the three stock print settings.

Look at, in the layer preview: the gap between the top of a support and the part above it in the two Structural slices, and the number of top layers under a top face in each stock slice (expected: 5 at 0.18 mm, 4 at 0.24 mm, 3 at 0.30 mm).

Adjusts: if the two Structural slices are the same, Top Z distance 0.24 mm does nothing in Structural and Mount, and the support removal test below is really a test of the stock value. If the stock counts are as expected, Top shell layers 5 does nothing in Pulley and adds one layer in Structural and Mount.

### Press fits and hole compensation

Question: do bearings press into an elevator block's bores, heat-set inserts seat in a Mount part, and a shaft fit a pulley's bore? If not, by how much are the holes off?

Print: one elevator block with Structural, or a cut-down piece of it holding one bearing bore, to save filament. A small Mount part with a row of insert bores of stepped diameters, as CNC Kitchen's insert guide describes. The flanged pulley with Pulley. And the Structural piece again with Draft, to see how far a Draft hole differs from a Structural one.

Look at: measure each bore with calipers against its drawn size, and try the real bearing, insert and shaft. Note whether the misfit is the same at the first layers as higher up. A bore tight only at the bottom points at the first layer, not at the holes in general.

Adjusts: X-Y hole compensation, in the profile whose part was measured; Structural, Mount and Pulley print different walls and may need different values. The value is understood to move each wall of the hole, so the setting would be half the measured difference in diameter: a bore 0.2 mm under its drawn diameter takes 0.1 mm. Orca's documentation does not state this, so the first corrected print would confirm it. A misfit only at the bottom adjusts Elephant foot compensation (stock 0.15 mm). For inserts, the answer may instead be a bore diameter to draw in Onshape. The Draft comparison adjusts nothing; it says whether a Draft print predicts a press fit.

### Support removal from PETG

Question: do supports with a 0.24 mm top gap and a 0.5 mm side gap come off PETG by hand, and what does the surface above them look like?

Print: an elevator block with Structural. All three blocks get supports, 3 to 7 percent of their filament.

Look at: whether the supports break away whole, by hand or with pliers; whether any is bonded to a wall or inside a bore; how rough the supported underside is.

Adjusts: Top Z distance in Structural and Mount, larger if supports are bonded (the forum's last resort is 0.5 mm), smaller if they fall off and the underside sags. Support/object xy distance if supports are bonded to walls. The result also says whether Draft and Pulley, which keep the stock top gap, need the same change.

### Pulley tooth mesh and the flange

Question: do the teeth of a pulley printed with Pulley fit the belt better than those printed with the stock 0.18mm Balanced Quality print settings, and is the top flange clean once its supports are off?

Print: the flanged pulley twice, with Pulley and with the stock 0.18 mm print settings.

Look at: wrap the belt around each and compare how it seats; measure the diameter over the teeth against the drawing; run each under load if a rig is at hand. On the Pulley print, look at the underside of the top flange and at the flange's rim, where Inner/Outer/Inner makes overhangs print worse.

Adjusts: Walls printing order and Outer wall speed in Pulley. If the stock print's teeth are as good, those two settings are not earning their place. Wall loops if the teeth are not solid. A poor flange underside points at the part's design (a chamfered flange) or at Top Z distance.

### Draft's infill under long top faces

Question: does 10% Lightning infill hold an elevator block's long top faces without sagging or holes in PETG?

Print: the top elevator block with Draft.

Look at: sagging between the infill's branches, gaps in the first solid layer, and whether three top layers close the surface.

Adjusts: Sparse infill density in Draft (upward), Top shell layers, or the pattern back to Cross Hatch at 10%, which costs about 9 g more on this part.

### Draft's unsupported overhangs

Question: do faces sloped between 25° and 30° from the build plate, which Draft leaves unsupported, print well enough for a check of shape and fit at 0.30 mm layers?

Print: with Draft, a part that has such faces, or a small test piece with faces at 25°, 30° and 35°.

Look at: the underside of each sloped face, for lines that droop or do not bond to the layer below, and whether the roughness changes a dimension a fit check would read.

Adjusts: Threshold angle in Draft, back to the stock 30° if those faces are too rough.

### Real print times against the estimates

Question: how far are Orca Slicer's time estimates from the H2S's real times with these profiles?

Print: nothing extra. Time every test print above.

Look at: the real time from the start of the first layer to the end, against Orca Slicer's estimate for the same slice. Note the printer's preparation before the first layer separately, since it is not known whether the estimate includes it.

Adjusts: no setting. It says how far the times on this page can be trusted, and whether the costs and savings in the cost table hold in proportion.

### Strength of the Structural profile

Question: are six walls and 40% infill more than an elevator block needs, given that four walls already match the wall thickness of Bambu Lab's 0.20mm Strength print settings? And does gyroid earn its extra time over cubic?

Print: one elevator block with Structural and one or two lighter variants. Their sliced cost on the largest block: four walls with 40% gyroid, 198 minutes and 112 g; five walls with 30% gyroid, 188 minutes and 112 g; six walls with 40% cubic, 194 minutes and 125 g; against Structural's 208 minutes and 124 g.

Look at: load each block the way it is loaded in use, until it fails or clearly exceeds the load it will see, and note where it breaks: through the walls around a bore, or between layers.

Adjusts: Wall loops, Sparse infill density and Sparse infill pattern in Structural. A block that breaks between layers points at the part-cooling fan (below) rather than at walls or infill.

### A real mount

Question: does a camera mount printed with Mount hold a camera steady?

Print: a real camera mount with Mount; none was among the sliced parts.

Look at: whether the camera's picture shakes when the machine moves, and whether the inserts hold when the screws are tightened.

Adjusts: Wall loops and Sparse infill density in Mount, though a mount that shakes is more likely to need a stiffer shape than a different setting.

### The part-cooling fan

The profiles leave the part-cooling fan as Generic PETG sets it: between 40 and 90 percent, with 90 percent on overhangs. Some sources favour less fan for stronger bonds between layers:

- A published test. CNC Kitchen writes that part cooling usually lowers layer adhesion. In its PETG series, samples printed standing, so the load pulls the layers apart, broke at 34 MPa with standard settings, about 65 percent of the 52 MPa of samples printed lying down. Printed hot, slowly and with no fan they reached 44 MPa, about 75 percent of what those settings reached lying down, and a set with the fan at 30 percent reached over 80 percent ([CNC Kitchen, transparent prints are stronger](https://www.cnckitchen.com/blog/transparent-fdm-3d-prints-are-clearly-stronger)). That series changed temperature, speed, layer height (0.12 mm) and flow along with the fan, on other equipment, so it does not say what the fan alone does on the H2S. Within it, 30 percent fan beat no fan, so it argues for a low fan, not for none.
- Makers' recommendations. Polymaker recommends the fan off to 20 percent for PolyLite PETG. Bambu Lab's data sheet for PETG Basic gives 0 to 60 percent, and Bambu Lab's own filament profiles on the H2S run the fan from 20 to 60 percent (PETG Basic) and 20 to 50 percent (PETG HF). Prusa advises turning the fan off for the toughest PETG parts, and otherwise cooling PETG to keep detail and reduce stringing ([Prusa, PETG](https://help.prusa3d.com/article/petg_2059)).

The same sources show what the fan is for: detail, overhangs and less stringing. None measured what less fan gains or costs on the H2S with 0.62 mm lines. So the fan stays as it is in the built-in profiles. You can lower it for your own parts on the Filament tab of advanced settings; see [Advanced settings, and every setting you can change](advanced-settings.md#the-two-tabs).

Question: does a lower part-cooling fan make the bonds between layers stronger on the H2S, and what does it cost on overhangs and bridges?

Print: a thin bar printed standing upright, so bending it pulls its layers apart, with Structural. Several as the profile makes them and several with the fan lowered, since single bars scatter. A Structural elevator block is not the right specimen: at 75 to 124 g with six walls it cannot be broken by hand. One elevator block with the fan lowered shows the cost.

Look at: clamp each bar the same way at its foot and load its free end with hung weights or a luggage scale until it breaks. Record the load and whether it broke between layers. On the elevator block, look at the overhangs and bridges, since they are what a lower fan puts at risk.

Adjusts: nothing in the four profiles as they are. Bars that break at a clearly higher load with the lower fan, with overhangs that still print, would be the evidence for changing the fan, and would give the range to try first.
