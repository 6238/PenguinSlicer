# The built-in profiles, and why each setting is what it is

PenguinSlicer comes with a [built-in default](glossary.md#built-in-default): a short list of filaments, each with a few named [profiles](glossary.md#profile). A profile is a starting point for a kind of part. It names a set of Orca Slicer's print settings through its [Layers](glossary.md#layers) (Thin, Medium or Thick) and changes a handful of settings on top of them. You pick a profile on the Settings step, and you can still change any setting for the parts in front of you in [advanced settings](glossary.md#advanced-settings).

The built-in default offers four profiles for PETG: Structural, Pulley, Mount and Draft. PETG comes first because it is a common choice for functional parts.

Two things to keep in mind before reading any figure here:

- Every print time and filament weight below is Orca Slicer's estimate from slicing with Orca Slicer 2.4.2. None is a measurement of a real print. Nobody has confirmed whether the time estimate includes the printer's preparation before the first layer (heating, levelling).
- The settings rest on published tests, on the recommendations of filament and printer makers, on the print settings Bambu Lab ships with Orca Slicer, and on reasoning from those. Where a setting rests on reasoning alone, the text says so.

## The four profiles

| Profile | For | Layers | Orca Slicer's print settings on the H2S's 0.6 mm nozzle |
|---|---|---|---|
| Structural | bearing blocks, brackets and other parts that carry load | Medium | 0.24mm Balanced Quality |
| Pulley | pulleys, gears and sprockets, where the teeth must be true | Thin | 0.18mm Balanced Quality |
| Mount | camera and electronics mounts, stiff, with room for inserts | Medium | 0.24mm Balanced Quality |
| Draft | a quick check of shape and fit, with the least filament | Thick | 0.30mm Standard |

The For column is each profile's purpose. PenguinSlicer shows it as the tooltip of the profile's entry in the Profile menu. Structural is first in the menu and Draft is last. A new set of parts starts on PETG with Structural.

Check the Preview step before you send, and look closely at your first print with each profile.

### What Layers means

A profile does not name Orca Slicer's print settings directly. It names Layers, and PenguinSlicer looks up which of Orca Slicer's print settings that Layers means for the printer and nozzle the parts are sliced for. On the Bambu Lab H2S with its 0.6 mm nozzle, Thin is 0.18mm Balanced Quality, Medium is 0.24mm Balanced Quality and Thick is 0.30mm Standard. Bambu Lab made these print settings for that printer and nozzle, and Orca Slicer ships them unchanged. The rest of the page calls them the stock print settings.

Choose Thin when the outline must be as true as possible, such as gear teeth, and accept a longer print. Choose Thick for a quick check of shape. In PETG, Thick barely prints faster than Medium, because the flow limit holds the speed down (see [The flow limit](built-in-profiles.md#the-flow-limit)).

On [printer types](glossary.md#printer-type) other than the H2S, PenguinSlicer picks the print settings for each Layers by a rule. On a small nozzle Thin can take the same print settings as Medium, because Orca Slicer ships too few to fill all three. The profile's own changes are the same on every printer. Everything below about wall thickness and speed assumes the H2S's 0.6 mm nozzle and its 0.62 mm lines. On another nozzle the same counts of walls and layers give different thicknesses.

### On a Prusa MK3S+

Every built-in profile also slices for the Prusa MK3S+, with the same changes. What they start from is different. With a 0.4 mm nozzle it is:

| Layers | Profiles | Orca Slicer's print settings on the MK3S+ |
|---|---|---|
| Thin | Pulley | 0.15mm Quality |
| Medium | Structural, Mount, and Standard of PLA and of G-Flex PETG | 0.20mm Speed |
| Thick | Draft | 0.30mm Draft |

- Walls are thinner, because a profile sets a number of walls and a 0.4 mm nozzle draws a narrower line. Structural's six walls are about 2.7 mm thick here, against about 3.7 mm on the H2S's 0.6 mm nozzle. If a part needs the thickness, raise the number of walls on the Settings step.
- Pulley prints its outer wall at 60 mm/s, as on every printer. That is slow for an H2S but faster than the 25 mm/s Orca Slicer's own settings use on this printer at these layers. If the teeth do not come out true, lower Outer wall, under Speed, in advanced settings.
- PETG prints at 240 °C, and at 230 °C for the first layer. G-Flex PETG prints at 230 °C throughout. The build plate is at 85 °C.

### On the other Prusa models

Every built-in profile also slices for the Prusa MK3.5, MK4, MK4S, MINI+, XL, CORE One and CORE One L, on every
nozzle PenguinSlicer offers for them. The temperatures and speeds are Orca Slicer's own for each model. With a
0.4 mm nozzle the layers are these, in millimetres:

| Model | Thin | Medium | Thick |
|---|---|---|---|
| MK3.5, MINI+ | 0.10 | 0.15 | 0.20 |
| MK4 | 0.16 | 0.20 | 0.24 |
| MK4S, CORE One, CORE One L | 0.10 | 0.15 | 0.20 |
| MK4S, CORE One, CORE One L with a [High Flow](glossary.md#high-flow) nozzle | 0.15 | 0.20 | 0.25 |
| XL | 0.15 | 0.20 | 0.25 |

### The other built-in filaments

The built-in default also holds PLA, whose one profile, Standard, takes Medium and turns supports on, and G-Flex PETG, whose one profile, Standard, takes Medium with Structural's changes and the filament maker's lower temperature and fan. A profile an [Onshape group](glossary.md#onshape-group) adds in the [configuration area](glossary.md#configuration-area) is checked against what Orca Slicer accepts, and nobody has printed it either; see [Filaments and profiles in the configuration area](filaments-section.md).

## What every profile shares

Three things are the same in all four PETG profiles.

### The filament is Generic PETG

All four slice with the Generic PETG filament profile that Orca Slicer has for your printer. On the H2S it prints at 255 °C, runs the part-cooling fan between 40 and 90 percent, and sets Max volumetric speed, the flow limit, to 12 mm³/s. On the Prusa MK3S+ it is another profile, with 240 °C and a flow limit of 8 mm³/s ([On a Prusa MK3S+](built-in-profiles.md#on-a-prusa-mk3s)). The H2S's values are Bambu Lab's values as Orca Slicer ships them, and they are the same for a standard and a [High Flow](glossary.md#high-flow) nozzle. No PETG profile changes any filament setting.

### Supports are on

The stock print settings ship with Enable support off. Every profile turns it on and keeps the stock support type: tree supports, placed automatically.

The reasoning: Orca Slicer lays supports only under overhangs flatter than the Threshold angle, so a part with no such overhang pays nothing for supports being on. A part with one prints badly without them. A flat clamp sliced with supports on came out with no support in it at all. Bambu Lab's data sheet for its PETG Basic recommends supports on in its table of settings, without saying why ([Bambu PETG Basic data sheet, a retailer's copy](https://www.additive-x.com/shop/mpattachments/file/viewonline/id/580/product_id/2330)).

Supports on has one effect you notice outside the slice. On the Layout step, parts must stand at least 12 mm apart while supports are on, against 5 mm with them off. With every built-in profile that 12 mm applies unless you turn supports off in advanced settings. The [limits](limits.md) page lists the figures.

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

- Thicker layers do not print much faster in PETG. The same volume of plastic leaves the nozzle each second either way. On the large bearing block, 88.9 × 63.5 × 82.55 mm, the stock print settings take 137 minutes at 0.24 mm layers and 121 minutes at 0.30 mm.
- A profile that adds filament adds time too, though less than in proportion. Structural adds about 80 percent more filament for 50 to 70 percent more time on the three bearing blocks.

Pulley is the exception. Its outer wall at 60 mm/s runs below what the flow limit allows, and its thinner layers need more passes. So it takes longer for less filament: 150 minutes for 67 g on the small bearing block, against Structural's 125 minutes for 75 g.

If you change a profile to print faster, raising wall speeds in advanced settings does little in PETG on this nozzle, because the flow limit holds the speed down. Raising the flow limit itself means printing hotter or accepting worse layers, and no PETG profile does that.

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

Orca Slicer already adds top layers until the stock Top shell thickness of 0.8 mm is reached, so Top shell layers 5 probably adds one top layer at 0.24 mm and none at 0.18 mm; nobody has checked a slice.

Everything not in the table is the stock value in every profile: the 0.62 mm line width, the aligned seam, two top interface layers on supports, Elephant foot compensation of 0.15 mm, and X-Y hole compensation and X-Y contour compensation of zero.

### Structural

Structural is for parts that carry load: bearing blocks, brackets, clamps and spacers. It takes Medium.

| Setting | Why |
|---|---|
| Layer height 0.24 mm, from Medium | Bambu Lab describes these print settings as a strength profile for the 0.6 mm nozzle ([the profile's file in Orca Slicer 2.4.2](https://github.com/OrcaSlicer/OrcaSlicer/blob/v2.4.2/resources/profiles/BBL/process/0.24mm%20Balanced%20Quality%20%40BBL%20H2S%200.6%20nozzle.json)). In a published test with a 0.4 mm nozzle, printed hooks were about equally strong at every layer height up to half the nozzle's width, and at three quarters of it they carried about half as much when loaded across their layers. A layer of 0.24 mm is 40 percent of a 0.6 mm nozzle, inside the range that tested strong. That test was in PLA with another nozzle, so carrying it over to PETG at 0.6 mm is reasoning, not measurement. |
| Wall loops 6 (stock 2) | Published strength tests and Prusa's advice for PETG agree that walls add more strength than infill, but none gives a count. Bambu Lab's own 0.20mm Strength print settings for the X1 Carbon with a 0.4 mm nozzle use six walls of 0.42 mm, about 2.5 mm of wall; four of the H2S's 0.62 mm lines already match that. Six walls put about 3.7 mm of solid plastic around every bearing bore and bolt hole, which is where a part that carries load takes it. No source says six rather than four or five is needed. |
| Sparse infill density 40% (stock 15%) | Beyond about 40 percent, added infill gains less than added walls, so Structural puts its plastic in walls and stops its infill there. |
| Sparse infill pattern Gyroid (stock Cross Hatch) | Gyroid has no straight planes and nearly the same stiffness in every direction, which suits a part loaded from several sides. That is reasoning: no published test cited here settles gyroid against cubic for strength per gram. On the large bearing block, cubic takes 194 minutes against gyroid's 208, about 7 percent less, for nearly the same filament (125 g against 124 g). |
| Top shell layers 5 and Bottom shell layers 5 (stock 3 each) | Five layers of 0.24 mm are 1.2 mm of solid plastic on the faces that bolt against something. On the bottom that is two layers more than a stock slice. The value of five is reasoning alone. |
| Top Z distance 0.24 mm (stock 0.2) | Top Z distance is the gap between the top of a support and the part above it. PETG bonds strongly to PETG, and Prusa lists hard-to-remove supports among its drawbacks, so the profile uses one full layer. A bigger gap roughens the underside of the overhang, so the profile goes no further. No source backs the exact value. Orca Slicer may place the top gap in whole layers, in which case the stock 0.2 mm already becomes one layer of 0.24 mm and the setting changes nothing. |
| Support/object xy distance 0.5 mm (stock 0.35) | This is the sideways gap between a support and the part. A slightly wider gap keeps supports from bonding to the walls, for the same reason as the top gap. The value is reasoning. |

### Pulley

Pulley is for pulleys, gears and sprockets, where the shape of the teeth matters more than anything else. It takes Thin, which on the H2S's 0.6 mm nozzle is 0.18mm Balanced Quality, the finest layers Bambu Lab ships for that nozzle. Bambu Lab describes it as a high quality profile prioritising print quality and strength.

| Setting | Why |
|---|---|
| Layer height 0.18 mm, from Thin | A pulley printed with its axis upright has its whole tooth outline drawn in every layer, so the layer height shapes the edges of the flanges more than the teeth. No source backs 0.18 mm over 0.24 mm for the teeth. On one sliced pulley the layer height also decided whether Orca Slicer supported the top flange (see the next section). |
| Wall loops 4 (stock 2) | Four walls of 0.62 mm are about 2.5 mm of solid plastic, enough that the teeth are expected to be solid wall with no infill in them. |
| Walls printing order Inner/Outer/Inner (stock Inner/Outer) | Orca Slicer's documentation recommends this order for the best outer surface and dimensional accuracy, says it needs at least three walls, and names its cost: overhangs print worse, because the outer wall has no inner wall next to it to lean on ([Orca Slicer wiki, walls and surfaces](https://www.orcaslicer.com/wiki/print_settings/quality/quality_settings_wall_and_surfaces.html)). No published test cited here checks it on pulley teeth. |
| Precise wall off (stock on) | Precise wall adjusts the spacing between the outer and inner wall in the Inner/Outer order only ([Orca Slicer wiki, precision](https://www.orcaslicer.com/wiki/print_settings/quality/quality_settings_precision.html)). With any other order Orca Slicer ignores it and warns on every slice, as quoted under the table. Turning it off changes nothing in the sliced result and removes that warning. |
| Outer wall, under Speed, 60 mm/s (stock 200 mm/s, of which about 107 mm/s is reached under the flow limit) | Sixty is the outer wall speed of Bambu Lab's 0.20mm Strength print settings for the X1 Carbon with a 0.4 mm nozzle. A slower outer wall is common advice for accurate outlines, but no published test cited here measures it against tooth accuracy, so the value is reasoning. It costs almost nothing on a small pulley: 30 minutes with the profile and 30 minutes with the stock 0.18 mm print settings. |
| Sparse infill density 40%, pattern Gyroid (stock 15% Cross Hatch) | On a small pulley the choice hardly matters, because four walls leave little room for infill: the sliced pulley takes 4.25 g with the profile and 4.10 g with four walls and 100% infill. The density matters on larger pulleys and gears, where 40% follows Structural. |
| Bottom shell layers 5 (stock 3) and Top shell layers 5 | They make the flanges and hub faces solid. |
| Support/object xy distance 0.5 mm (stock 0.35); Top Z distance left at the stock 0.18 mm | The side gap keeps supports from bonding to the teeth, for the same reason as in Structural. The stock top gap at this layer height is already one layer. |

With Precise wall left on and the Inner/Outer/Inner order, every slice would carry this warning:

Orca Slicer: "The precise wall option will be ignored for outer-inner or inner-outer-inner wall sequences."

### The top flange of a flanged pulley

The sliced pulley is a flanged belt pulley 19.05 mm across and 17.78 mm tall, printed with its axis upright. Each flange stands 1.6 mm proud of the teeth, so the underside of the top flange is a flat ledge printed over air.

At 0.18 mm layers Orca Slicer supports that ledge, with Pulley and with the stock print settings alike. With Pulley, 46 percent of the pulley's 4.25 g is support, built outside the part under the flange's rim. Sliced at 0.24 mm layers the same pulley gets little support (11 percent of 2.44 g with the stock print settings, 9 percent of 2.80 g with Structural), and the ledge is left bare.

A flat ledge over air needs support at any layer height, so the difference is not a property of 0.18 mm layers. It is how Orca Slicer detected supports on this part, seen in the slices and not explained. Another flanged pulley may slice differently. Check the Preview step for supports under a flange before you print.

A change to the design avoids the question: chamfer the flange so it needs no support, or print the flange as a separate piece. That is a change to the part in Onshape, which no profile can make.

### Mount

Mount is for camera and electronics mounts: parts that must be stiff, are loaded lightly, and often take heat-set inserts. It takes Medium, for the reasons given under Structural, and is a lighter Structural.

| Setting | Why |
|---|---|
| Wall loops 4 (stock 2) | Four walls are about 2.5 mm of solid plastic around each hole, which is what a heat-set insert melts into. The usual advice for inserts gives no wall count; it says to size the bore from a sample piece printed with the same wall and infill settings as the real part. Four is reasoning: enough solid plastic around an insert, and walls rather than infill for stiffness. |
| Sparse infill density 30%, pattern Gyroid (stock 15% Cross Hatch) | A mount's stiffness comes mostly from its shape and walls, so the infill is lower than Structural's. Gyroid suits a part shaken from every direction. No published test cited here settles the figure. |
| Top shell layers 5 and Bottom shell layers 5 (stock 3 each) | Solid faces under screw heads and against whatever the mount is bolted to. |
| Top Z distance 0.24 mm and Support/object xy distance 0.5 mm | As in Structural, with the same open point: 0.24 mm may slice the same as the stock 0.2 mm. |

One limit no profile removes: PETG is not a stiff plastic. In a published test its bending modulus was 1,900 MPa against PLA's 3,300. A camera mount that shakes needs a thicker or ribbed section in its design, not a different profile.

### Draft

Draft is for checking a part's shape and fit before printing it for real. It uses the least filament that still gives true outlines. It takes Thick, which on the H2S's 0.6 mm nozzle is 0.30mm Standard, the thickest layers Bambu Lab ships for that nozzle.

| Setting | Why |
|---|---|
| Wall loops 2 (the stock value) | A part's outline, its holes and its fit are all walls, and two walls draw the same outline as the other profiles draw. The printed holes can still differ, since the profiles print different numbers of walls and different layer heights, and more walls around a bore are expected to shrink it more. So a Draft print checks shape and clearance fits, not press fits. |
| Sparse infill density 10%, pattern Lightning (stock 15% Cross Hatch) | Lightning infill grows only where a top surface above needs something to rest on, and leaves the rest of the inside empty. On the medium bearing block, 10% Lightning takes 39.6 g where 10% Cross Hatch takes 49.0 g, everything else as 0.30mm Standard with supports on. Whether so little infill holds up long top faces in PETG is still open. |
| Bottom shell layers 2 (stock 3) | The build plate supports the bottom face, and two layers of 0.30 mm are 0.6 mm. Top shell layers stays at the stock 3, because the top faces rest on sparse infill. |
| Threshold angle 25° (stock 30°) | Overhangs flatter than the Threshold angle, measured from the build plate, are supported, so 25° supports fewer faces than 30° and uses less filament. No source backs the value. Bambu Lab's PETG Basic data sheet lists a maximum overhang angle of about 70° from upright, but does not say at what layer height or nozzle. At 0.30 mm layers a 25° slope moves each layer out by 0.64 mm, more than one 0.62 mm line, so the faces between 25° and 30° that Draft leaves unsupported are expected to print rough. |
| Bottom interface layers 0 (stock 2) | Where a support stands on the part itself, the stock print settings print two dense layers under its foot. A draft does not need them. |

Draft leaves both support gaps at the stock values. At Draft's layer height the stock top gap of 0.2 mm may slice as one whole layer, 0.30 mm; nobody has confirmed it.

## What the profiles cost

The figures come from slicing five real parts, each alone on the build plate in the orientation it would be printed in:

- Three bearing blocks: a large one (88.9 × 63.5 × 82.55 mm), a medium one and a small one.
- A flanged belt pulley, 19.05 mm across and 17.78 mm tall, printed with its axis upright.
- A flat clamp, 4.76 mm thick, with bolt holes. It would normally get Structural. It is here to show what Mount costs on a small flat part, since none of the sliced parts is a camera mount.

Each column is the same part sliced another way: with the stock 0.24mm Balanced Quality print settings and supports on, then with each of the four profiles. Each figure is Orca Slicer's estimate of print time in minutes and filament in grams, supports included. Read along a row to compare the profiles on one part.

| Part | Stock 0.24 mm | Structural | Mount | Pulley | Draft |
|---|---|---|---|---|---|
| Large bearing block | 137 min, 69.3 g | 208 min, 123.8 g | 182 min, 105.5 g | 259 min, 112.7 g | 102 min, 47.8 g |
| Medium bearing block | 100 min, 53.7 g | 161 min, 95.1 g | 140 min, 80.9 g | 195 min, 85.6 g | 70 min, 37.6 g |
| Small bearing block | 73 min, 40.7 g | 125 min, 75.1 g | 107 min, 63.4 g | 150 min, 67.0 g | 54 min, 28.5 g |
| Flat clamp | 18 min, 7.8 g | 21 min, 9.9 g | 20 min, 9.4 g | 25 min, 9.4 g | 16 min, 6.7 g |
| Flanged belt pulley | 19 min, 2.4 g | 20 min, 2.8 g | 20 min, 2.8 g | 30 min, 4.3 g | 16 min, 2.2 g |

What the table shows:

- Structural is the heaviest profile on every part. On the bearing blocks it takes 51 to 72 percent more time than the stock print settings and 77 to 84 percent more filament. That is the price of six walls and 40% infill.
- Mount sits between the stock print settings and Structural. On the bearing blocks it takes about a third to a half more time than stock, and about 13 percent less time and 15 percent less filament than Structural. On the flat clamp it costs two minutes and a gram and a half over stock.
- Pulley is the slowest profile on a large part, slower than Structural with less filament: its 0.18 mm layers and slow outer wall cost time, not plastic. On the flanged belt pulley it takes 30 minutes against stock's 19 at 0.24 mm, and nearly half of its 4.3 g is the support under the top flange. Against the stock print settings at its own 0.18 mm layers, Pulley costs no extra time and half a gram (stock at 0.18 mm is 30 minutes and 3.8 g).
- Draft is the fastest and lightest on every part. On the bearing blocks it takes under half of Structural's time and under two fifths of its filament, and a quarter to three tenths less time and filament than stock. On small parts it saves little.

The practical reading: on a large part, the choice of profile can double the print time. Use Draft while the design is still moving, and Structural only for parts that really carry load.

## What is left out

### Hole compensation

X-Y hole compensation and X-Y contour compensation stay at zero in every profile. Orca Slicer's documentation says to find their values by calibration for your own printer and filament ([Orca Slicer wiki, precision](https://www.orcaslicer.com/wiki/print_settings/quality/quality_settings_precision.html)), so no value is right before a test print. Because no profile sets them, a hole in a Draft print gets the same compensation as the same hole in a Structural print, though the printed holes can still differ (see Draft above). If your press fits come out tight, set X-Y hole compensation in advanced settings, or in your own profile.

### Changes to the filament profile

The PETG profiles change print settings only. Temperature, flow limit and the part-cooling fan stay as Generic PETG has them; [What tests would settle](built-in-profiles.md#what-tests-would-settle) says why the fan is still an open point.

### Where the profiles do not slice

Every built-in profile is refused at the Preview step on the H2S's 0.8 mm nozzle. Orca Slicer refuses their supports there, and since every built-in profile has supports on, none of them slices on that nozzle. To print on it, set the **Supports** menu on the Settings step to Off: the same profiles then slice. See [The H2S's 0.8 mm nozzle](settings-step.md#the-h2ss-08-mm-nozzle) and [Errors and warnings](errors.md#a-slice-that-fails).

### Limits no profile removes

These are limits of the material, the nozzle and the part's design, not of settings:

- PETG softens early. The makers give a heat deflection temperature at 1.8 MPa (the temperature at which a loaded test bar has bent by a set amount) of 65 °C for Bambu PETG Basic and 75 °C for PolyLite PETG ([the Bambu data sheet](https://www.additive-x.com/shop/mpattachments/file/viewonline/id/580/product_id/2330), [Polymaker, PolyLite PETG data sheet](https://wiki.polymaker.com/polymaker-products/more-about-our-products/documents/technical-data-sheets/petg-pet/polylite-tm-petg)). A pulley where a belt skips or rubs heats up from the friction, and a pulley or bracket that gets that hot needs another material.
- Structural makes a part as strong as these settings allow in PETG. It does not make every part strong enough: a part that takes shock loads or carries a bearing under heavy load needs a test print before you rely on it.
- Teeth of 2 mm pitch are too small for a 0.62 mm line to draw well. Pulley suits larger pitches.

## What tests would settle

What is still open, one point each, with the setting it bears on. Nobody has run a test print for any of them.

- Whether Top Z distance 0.24 mm slices any differently from the stock 0.2 mm, which a slice alone would show: Top Z distance in Structural and Mount.
- How many top layers a stock slice has at each layer height: Top shell layers.
- Whether bearings press into a press-fit bore, inserts seat in a Mount part and a shaft fits the pulley's bore, and how far a Draft hole differs from a Structural one: X-Y hole compensation, and Elephant foot compensation for a bore tight only at the bottom.
- Whether supports come off PETG by hand with the wider gaps, and how rough the surface above them is: Top Z distance and Support/object xy distance.
- Whether Pulley's teeth fit the belt better than those of the stock 0.18 mm print settings, and whether the top flange is clean: Walls printing order and Outer wall in Pulley.
- Whether 10% Lightning infill holds long top faces in PETG without sagging: Sparse infill density and pattern in Draft.
- Whether faces sloped between 25° and 30°, which Draft leaves unsupported, print well enough for a fit check: Threshold angle in Draft.
- Whether six walls and 40% gyroid are more than a load-carrying part needs (four walls with 40% gyroid slice at 198 minutes and 112 g on the large bearing block, against Structural's 208 minutes and 124 g): Wall loops, Sparse infill density and pattern in Structural.
- Whether a real camera mount printed with Mount holds a camera steady and its inserts hold: Wall loops and Sparse infill density in Mount.
- How far Orca Slicer's time estimates are from the H2S's real times: no setting, but the cost table.
- The part-cooling fan: a published PETG test and the makers' own lower fan ranges (Polymaker 0 to 20 percent, Bambu Lab 0 to 60 percent for PETG Basic) suggest that less fan makes stronger bonds between layers, at a cost to overhangs, bridges and detail. Nobody has measured either on the H2S, so the profiles keep Generic PETG's 40 to 90 percent, and you can lower it for your own parts on the Filament tab of [advanced settings](advanced-settings.md#the-two-tabs).
