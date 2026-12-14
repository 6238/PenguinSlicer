# A filament profile for Polymaker G-Flex PETG on the H2S

Polymaker G-Flex PETG is a blend of PETG and TPU, launched in November 2026: a part of it
bends and takes impacts without breaking, and the filament still feeds like a rigid one. A
spool of it was in slot 2 of the H2S's AMS on Sun 2026-12-13, set on the printer's screen to
Generic PETG, because the printer's own list has no entry for it. This document collects
what Polymaker publishes about printing it and proposes a filament profile for the slice
service. Nothing here has been printed: the profile is a proposal until a test print at the
H2S shows it.

Each claim carries one of four marks:

- **[vendor]**: Polymaker's own figure, from its product page or its preset.
- **[seen]**: read from the printer's messages in the front server's log, Sun 2026-12-13.
- **[catalog]**: the slice service's profile catalog, as the pinned Orca 2.4.2 holds the profile.
- **[inference]**: this document's own reasoning from the others.

## The answer

The proposed profile is Orca's `Generic PETG @BBL H2S` with the values of the table under
[The proposed profile](#the-proposed-profile) replaced. The three that matter most:

- **Nozzle 245 °C, not 255 °C.** Every PETG profile of the built-in default prints at
  255 °C [catalog]. Polymaker's range for G-Flex PETG is 230 to 240 °C, and its H2S preset
  prints at 245 °C through a High Flow nozzle [vendor]. A plate sliced with a PETG profile
  of today and sent to the G-Flex spool prints it 10 °C hotter than Polymaker's hottest
  figure.
- **The fan from 10 to 90 percent, with layers as short as 4 seconds**, where Generic PETG
  runs 40 to 90 percent and slows any layer under 12 seconds [vendor, catalog].
- **A flow limit of 24 mm³/s is Polymaker's figure**, where Generic PETG has 12 [vendor,
  catalog]; the first prints keep 12 ([What the flow limit is worth](#what-the-flow-limit-is-worth)).

One thing only a print can settle: Polymaker advises against a High Flow nozzle for this
filament, and the H2S has one ([The nozzle](#the-nozzle)).

## What Polymaker publishes

From [Polymaker's page for G-Flex PETG](https://wiki.polymaker.com/polymaker-products/polymaker-filaments/prime-materials/petg/polymaker-g-flex.md),
read Sun 2026-12-13 [vendor]:

| Item | Polymaker's figure |
|---|---|
| Nozzle temperature | 230 to 240 °C |
| Bed | 70 °C on PEI, no glue; not a cold-print plate |
| Part-cooling fan | 0 to 90 percent |
| Speed | up to 300 mm/s |
| Flow limit | up to 24 mm³/s, "set 24 mm³/s as the maximum volumetric speed" |
| Flow ratio | 1.00 to 1.02 |
| Nozzle | "Use a standard nozzle. High-flow nozzles are not recommended because they can reduce interlayer toughness." |
| Supports | G-Flex PETG itself, or PLA as the interface |
| Feeders | tested with Bambu Lab's AMS and AMS 2 Pro |
| Drying, when it strings | 70 °C for at least 6 hours in an oven; 65 °C for 24 hours in an AMS 2 Pro |
| Hardness | Shore 65D (from [the launch report](https://3dprinting.com/news/polymaker-g-flex-petg-elastic-petg-tpu-blend/), quoting Polymaker) |
| Starting profile where no preset exists | Bambu PLA Silk, for a Bambu Lab printer |

Polymaker publishes no data sheet for it yet: no modulus, no elongation at break and no
heat-deflection temperature were found. The page gives no retraction and no pressure
advance; the preset below gives the retraction.

Polymaker also publishes a preset for the H2S,
`Polymaker G-Flex PETG @BBL H2S`, in
[its preset repository](https://github.com/Polymaker3D/Polymaker-Preset) (commit
`43695958` of Mon 2026-11-02, the folder `preset/Polymaker G-Flex PETG/BBL/H2S/BambuStudio`)
[vendor]. It is written for Bambu Studio 2.7, inherits `Generic PETG @BBL H2S`, names only
the 0.4 mm nozzle as compatible, and carries a value for each of the two nozzle kinds:

| Setting | Standard nozzle | High Flow nozzle |
|---|---|---|
| Nozzle temperature, every layer | 230 °C | 245 °C |
| Flow ratio | 1.00 | 0.95 |
| Flow limit | 12 mm³/s | 40 mm³/s |
| Retraction | 1 mm | 0.4 mm |
| Slowest speed when slowing a layer to cool | 30 mm/s | 20 mm/s |

The preset and the page disagree in three places. The preset's 245 °C for a High Flow
nozzle is above the page's range. Its 40 mm³/s for a High Flow nozzle is above the page's
24, and its 12 for a standard nozzle is half of it. Its fan reaches 100 percent where the
page says 90.

## The nozzle

The H2S reports its nozzle as 0.6 mm of type `HH01` [seen], which Orca's table reads as
High Flow, hardened steel
([the research on the printer's messages](2026-12-05-bambu-printer-messages.md)). The
built-in default's printer is the same, and every slice takes the High Flow value of a
filament profile [catalog].

Polymaker's advice is a standard nozzle, for the strength between layers [vendor]. Its own
H2S preset still carries High Flow values, hotter by 15 °C than the standard ones, so
Polymaker expects the filament to be printed that way and answers the nozzle's shorter melt
path with heat [inference]. The proposal follows the preset's High Flow column for the
temperature, the flow ratio and the retraction, and takes the page's 24 mm³/s as the flow
limit, the lower of Polymaker's two figures for this nozzle: a slower flow gives the melt
longer in the nozzle, which is the direction Polymaker's warning points [inference]. No
source prints G-Flex PETG through a 0.6 mm nozzle; Polymaker's preset names 0.4 mm only.

## The proposed profile

`Generic PETG @BBL H2S` [catalog] with these values replaced. Each is the High Flow value
of Polymaker's preset unless the note says otherwise; where a setting holds one value for
each nozzle kind, both of the preset's are kept.

| Orca's setting | Generic PETG | Proposed | Note |
|---|---|---|---|
| `nozzle_temperature`, `nozzle_temperature_initial_layer` | 255, 255 | 230, 245 | 245 °C is what the H2S prints at |
| `nozzle_temperature_range_low`, `_high` | 220, 270 | 220, 240 | the pinned Orca checks the range only between two filaments of one plate, so 245 raises no warning (seen Sun 2026-12-13) |
| `filament_max_volumetric_speed` | 12, 12 | 12, 24 | the page's 24, not the preset's 40 |
| `filament_flow_ratio` | 0.95, 0.95 | 1, 0.95 | |
| `filament_retraction_length` | 0.4, 0.4 | 1, 0.4 | |
| `fan_min_speed`, `fan_max_speed` | 40, 90 | 10, 90 | the most speed is the page's 90, not the preset's 100 |
| `overhang_fan_speed` | 90 | 100 | |
| `additional_cooling_fan_speed` | 0 | 50 | the fan at the side of the chamber |
| `slow_down_layer_time` | 12 | 4 | a layer shorter than this many seconds is slowed |
| `slow_down_min_speed` | 20 | 20 | the pinned Orca holds one value; the preset's High Flow value is the parent's |
| `filament_density` | 1.27 | 1.25 | the weight a sliced file reports |
| `temperature_vitrification` | 70 | 90 | the preset's figure; Polymaker publishes no softening temperature to check it by |
| `supertack_plate_temp`, `_initial_layer` | 70 | 60 | the smooth PEI and textured plates stay at 70 °C |
| `filament_vendor`, `filament_id` | Generic, `GFG99` | Polymaker, `PMPE20` | |
| `filament_cost` | 30 | 24.99 | |

The preset also changes the hole and counterbore compensation figures (`hole_coef_*`,
`counter_coef_*` and their limits), the prime volume (50 against 45), the wipe and the
tower figures. They are Polymaker's and can be taken with the rest. 33 of the preset's
settings are not in the catalog's Generic PETG. 30 of them are Bambu Studio 2.7's (the
drying figures for an AMS, the overhang speeds of the filament, `cooling_slowdown_logic`),
which the pinned Orca 2.4.2 does not know: sliced with them, it left no trace of them in the
file (seen Sun 2026-12-13). The other three it knows: `enable_overhang_bridge_fan` and
`filament_cooling_before_tower`, at Orca's own defaults, and `filament_change_length`, 4
against Orca's 10, which acts only at a change of extruder, and the H2S has one extruder.
The proposal leaves all 33 out.

The process profiles need no change for a first print: the bed, the walls, the infill and
the supports of the four PETG profiles hold for a material that prints as PETG does
[inference]. Polymaker's PLA as the support interface needs a second filament in one
plate, which the wizard does not offer.

## What the printer shows for the spool

On Sun 2026-12-13 the AMS's four slots read [seen]:

| Slot | Material | Profile id | Colour | Nozzle range |
|---|---|---|---|---|
| 1 | PETG | `GFG60` (PolyLite PETG) | `161616` | 220 to 270 °C |
| 2 | PETG | `GFG99` (Generic PETG) | `C1C1C1` | 220 to 270 °C |
| 3 | PETG | `GFG60` | `161616` | 220 to 270 °C |
| 4 | PETG | `GFG60` | `161616` | 220 to 270 °C |

Slot 2 holds the G-Flex PETG. Nothing the printer sends tells it from Generic PETG: the
material is PETG and the profile id is Generic PETG's. The check of a plate's filament
against the chosen source compares the material, so a plate sliced for any PETG is accepted
for slot 2. Until the printer's list has an entry for G-Flex PETG, the person choosing the
source is the only one who knows which spool is which. The ordinary spools in slots 1, 3
and 4 are Polymaker PETG, set on the printer's screen to PolyLite PETG
([Polymaker's ordinary PETG](#polymakers-ordinary-petg-for-comparison)).

## What the flow limit is worth

Where a move asks for more plastic than the filament profile's flow limit, Orca slows the
move to fit it. Structural's process asks for about 45 mm³/s on inner walls and infill, far
over any PETG profile's limit, so the limit sets the speed of those moves. Orca's estimate
for the elevator's top bearing block with Structural's settings, Generic PETG with only the
flow limit changed (sliced with the pinned Orca, Mon 2026-12-14):

| Flow limit | Estimated print | Against 12 |
|---|---|---|
| 12 mm³/s | 3 h 21 min | |
| 15 mm³/s | 3 h 8 min | 13 min less |
| 20 mm³/s | 2 h 57 min | 24 min less |
| 24 mm³/s | 2 h 54 min | 27 min less |

Doubling the limit shortens this part by about a seventh: most of its time goes to moves
the limit does not govern. No measured property of G-Flex PETG stands behind Polymaker's 12,
24 or 40; the owner chose 12 for the first prints
([the design](../specs/2026-12-13-g-flex-petg-filament-design.md)).

## Polymaker's ordinary PETG, for comparison

The owner's ordinary PETG spools are Polymaker PETG, the new formula that replaces PolyLite
PETG (the owner, Mon 2026-12-14). The printer reports them as PolyLite PETG only because
that is the entry its screen gives a slot set to PETG; the spools carry no tag. They are
sliced with Orca's Generic PETG. What Polymaker says of its PETG filaments [vendor], pages
read Mon 2026-12-14:

| | [PolyLite PETG](https://wiki.polymaker.com/polymaker-products/polymaker-filaments/prime-materials/petg/polylite-petg.md) | [Polymaker PETG](https://wiki.polymaker.com/polymaker-products/polymaker-filaments/prime-materials/petg/polymaker-tm-petg-new.md) | [PolyMax PETG](https://wiki.polymaker.com/polymaker-products/polymaker-filaments/prime-materials/petg/polymax-petg.md) | G-Flex PETG |
|---|---|---|---|---|
| Standing | being discontinued | replaces PolyLite | the tough one | new |
| Nozzle | 230 to 260 °C | 240 to 260 °C | 230 to 260 °C | 230 to 240 °C |
| Bed | 70 to 80 °C | 60 to 70 °C | 70 to 80 °C | 70 °C |
| Fan | off to 20% | 20 to 60% | off to 20% | 0 to 90% |
| Flow limit, page | 15 mm³/s or lower | up to 22 on a stock Bambu, 32 with a high-flow hot end | 15 mm³/s or lower | up to 24 mm³/s |
| Flow limit, H2S preset, standard nozzle | no preset | 20 | 8 | 12 |
| High Flow nozzle | not mentioned | "high-flow formulation" | not mentioned | "not recommended" |

Polymaker's H2S preset for Polymaker PETG (`PMPE06`, for the 0.4 mm nozzle, standard-nozzle
values only) against Generic PETG: 260 °C against 255, 20 mm³/s against 12, fan 30 to 50
percent against 40 to 90, the fan at the side of the chamber at 70 percent against 0, flow
ratio 1 against 0.95, density 1.30 against 1.27. On the bearing block above, 20 mm³/s with
the preset's temperature and fan is estimated at 2 h 56 min against 3 h 21 min. The larger
difference is the fan, about half of Generic PETG's, which bears on
[cooling for stronger layers](2026-12-05-print-profiles-for-robot-parts.md#cooling-for-stronger-layers).
The owner decided on Mon 2026-12-14 not to add a filament profile for it now.

## What only printing shows

- Whether layers hold through the 0.6 mm High Flow nozzle at 245 °C and 24 mm³/s: print one
  part, bend it across its layers by hand, and compare with one printed at a lower flow
  limit.
- Whether it strings at 0.4 mm of retraction, and whether the spool needs drying.
- Whether the AMS feeds and retracts it without trouble over many changes.
- Whether the blend grips the textured PEI plate too hard at 70 °C, and whether PETG's
  support gaps release from it.

The pinned Orca 2.4.2 slices with the profile as proposed (the sample part, Sun 2026-12-13).
The design that adds the filament is
[Polymaker G-Flex PETG as a filament](../specs/2026-12-13-g-flex-petg-filament-design.md),
which is the reference for the profile's values where the two differ.
