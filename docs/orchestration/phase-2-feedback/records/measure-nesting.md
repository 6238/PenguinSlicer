# Record of batch measure-nesting: nested parts with the real Orca (feedback item 14)

Measured on Wed 2026-12-02 between 13:37 and 13:56 PT, in the worktree `fb-integrate` on
the branch `feedback/phase-2-review`, for item 14 of
[the owner's feedback](../../../phase-2-review-feedback.md#14-the-spacing-rule-should-follow-the-printed-shape-so-that-l-shaped-parts-nest):
before the spacing rule moves from convex hulls to true outlines, measure what the item
lists as not known. Nothing in the slice service's code was changed; this batch builds no
rule and changes nothing a user sees, so there are no pictures.

## How it was measured

- **Orca:** the pinned OrcaSlicer 2.4.2 (linux-aarch64), the slice service's default set
  of profiles (`slice/src/penguin_slice/profiles/`), on an aarch64 Linux machine with 8
  processors, one Orca at a time under the real-Orca lock. Supports on means the overrides
  the slice service's real-Orca suite uses: `enable_support` 1, `support_type` `tree(auto)`.
- **The script:** [measure_nesting.py](../../../../slice/trials/nesting/measure_nesting.py).
  It writes each plate with the slice service's own `plate_3mf.write_plate_3mf` and slices it
  with `slicer.slice_plate`, as `slice/scripts/measure_plate.py` does, so the placement check
  never sees the plate. It builds the synthetic parts as STL files in plate coordinates (one
  STL per instance), so every gap is exact, and places the real parts as the slice service
  places an instance. `--plate all --dry` prints every plate's figures without slicing.
- **Repeated:** the 55 runs of the first list were sliced twice (13:38 to 13:41 PT and
  13:52 to 13:55 PT); every outcome, warning and path figure was the same both times. Four
  more plates of ledges were sliced once at 13:55 to 13:56 PT. The table's times are from the
  second pass.

### What each column means

- **Shadows:** the least distance between two instances' true outlines seen from above,
  their shadows on the plate (the union of every triangle of the placed part projected
  down), or how much two shadows overlap. This is the measure item 14 names.
- **Hulls:** the same for the convex hulls, the measure of the placement check today
  (overlap means the present rule refuses the plate at any spacing).
- **Outcome:** sliced, or refused with Orca's return code -101 ("gcode path conflicts found
  between A and B" in its debug log, `slice.orca_too_close`). No other refusal happened.
- **Warnings:** Orca's warnings in the sliced file's summary. *too close* is
  "<instance> is too close to others, and collisions may be caused."; *cantilever* is "It
  seems object <instance> has floating cantilever. Please re-orient the object or enable
  support generation.", true of those parts printed without supports.
- **Paths:** read from the sliced G-code. Every extruding move is assigned to its instance
  (Orca's `; printing object` blocks) and to a class: support, brim, or the part itself.
  *Paths, any layer* is the least distance between the centre lines of two different
  instances' extrusions on one layer, with the layer; *layer 2 up* leaves out the first
  layer. *Support–support* and *support–part* are the same least distance between one
  instance's supports and another instance's supports, or another instance's own walls and
  infill. A line is 0.62 mm wide, so centre lines closer than 0.62 mm mean the two
  extrusions touch, and 0 means they cross. *Support into the other's shadow* is the least
  distance from one instance's supports, at any height, to another instance's shadow; 0
  means the supports stand inside it.
- Time is the wall time of `slice_plate`; peak is Orca's peak memory as the slice service's
  watchdog read it.

### The plates

- **L row:** three L prisms, 60 x 40 x 10 mm with 15 mm arms, all the same way round, each
  one's corner in the hollow of the last, the gap between true outlines as given (the
  owner's "series of L's"). Their convex hulls overlap: the present rule refuses them at
  any spacing.
- **L pair, interlocked:** two L prisms, the second turned 180 degrees into the first's
  hollow. Their hulls do not overlap but come to about half the gap between outlines.
- **L-table row and pair:** the same layouts with L-shaped tables: the L as a 5 mm slab 25
  to 30 mm up, on a stem the L less 5 mm all round, so the slab overhangs 5 mm everywhere
  and needs supports. Its shadow is the L.
- **Ring and disk:** a ring 100 mm across, 20 mm wide and 10 mm high, with a disk in its
  hole, the clearance all round as given; the tall disk is 40 mm high.
- **Ledges:** two 30 x 30 mm blocks the given distance apart at the plate, each with a slab
  at its top that overhangs towards the other by the given amount: the first slab 20 to 25
  mm up, the second 30 to 35 mm up, so the parts never touch while their shadows come
  closer by twice the overhang, or overlap.
- **Real parts, bricked:** the three Elevator Blocks of
  [the real parts](../../../../contracts/examples/parts/real/README.md) (the slice
  service's own copy of them) seen from above in their printed orientation are T's: a bar
  across their whole 88.9 mm and a tongue 47.4 mm wide, with a pocket 19 to 20.5 mm wide on
  each side of it. Two of one block nest like bricks: the second turned 180 degrees, its
  tongue in the first one's pocket. The script slides the second along the diagonal until
  the gap between shadows is the one given (to 0.001 mm). The other five real parts cannot
  nest: their shadows fill their hulls but for holes smaller than any part (`--probe-real`).

## The table

| Plate | Supports | Shadows (mm) | Hulls (mm) | Outcome | Warnings | Paths, any layer | Paths, layer 2 up | Support–support | Support–part | Support into the other's shadow | Time (s) | Peak (MB) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| L row | off | 5 apart | overlap 267 mm² | sliced | none | 5.62 (layer 2) | 5.62 | | | no supports | 0.3 | 102 |
| L row | off | 3 apart | overlap 372 mm² | sliced | none | 3.62 (layer 2) | 3.62 | | | no supports | 0.2 | 102 |
| L row | off | 2 apart | overlap 431 mm² | sliced | none | 2.62 (layer 2) | 2.62 | | | no supports | 0.2 | 103 |
| L row | off | 1 apart | overlap 495 mm² | sliced | none | 1.62 (layer 2) | 1.62 | | | no supports | 0.2 | 102 |
| L row | off | 0.5 apart | overlap 528 mm² | sliced | none | 1.12 (layer 2) | 1.12 | | | no supports | 0.2 | 102 |
| L pair, interlocked | off | 5 apart | 2.4 apart | sliced | none | 5.65 (layer 2) | 5.65 | | | no supports | 0.1 | 97 |
| L pair, interlocked | off | 3 apart | 1.5 apart | sliced | none | 3.67 (layer 2) | 3.67 | | | no supports | 0.1 | 96 |
| L pair, interlocked | off | 2 apart | 1.0 apart | sliced | none | 2.69 (layer 2) | 2.69 | | | no supports | 0.1 | 97 |
| L pair, interlocked | off | 1 apart | 0.5 apart | sliced | none | 1.73 (layer 2) | 1.73 | | | no supports | 0.1 | 96 |
| L pair, interlocked | off | 0.5 apart | 0.2 apart | sliced | none | 1.28 (layer 2) | 1.28 | | | no supports | 0.2 | 96 |
| L-table row | off | 5 apart | overlap 267 mm² | sliced | cantilever | 5.62 (layer 105) | 5.62 | | | no supports | 0.4 | 123 |
| L-table row | off | 1 apart | overlap 495 mm² | sliced | cantilever | 1.62 (layer 105) | 1.62 | | | no supports | 0.3 | 123 |
| L-table row | on | 12 apart | overlap 36 mm² | sliced | none | 3.25 (layer 1) | 7.58 | 3.25 | 12.89 | 7.43 | 1.4 | 377 |
| L-table row | on | 8.5 apart | overlap 125 mm² | sliced | none | 1.30 (layer 1) | 5.62 | 1.30 | 9.39 | 3.93 | 1.3 | 373 |
| L-table row | on | 5 apart | overlap 267 mm² | sliced | none | 0 (layer 1) | 1.51 | 0 | 5.89 | 0.42 | 1.4 | 375 |
| L-table row | on | 3 apart | overlap 372 mm² | sliced | none | 0 (layer 1) | 0 | 0 | 3.89 | 0 | 1.4 | 369 |
| L-table row | on | 1 apart | overlap 495 mm² | sliced | none | 0 (layer 1) | 0 | 0 | 1.89 | 0 | 1.4 | 370 |
| L-table pair, interlocked | on | 12 apart | 5.8 apart | sliced | none | 7.00 (layer 1) | 11.23 | 7.00 | 15.25 | 8.41 | 1.0 | 290 |
| L-table pair, interlocked | on | 8.5 apart | 4.1 apart | sliced | none | 3.97 (layer 1) | 8.15 | 3.97 | 11.97 | 5.22 | 1.0 | 292 |
| L-table pair, interlocked | on | 5 apart | 2.4 apart | sliced | none | 0.52 (layer 1) | 4.68 | 0.52 | 8.76 | 1.88 | 1.0 | 293 |
| L-table pair, interlocked | on | 3 apart | 1.5 apart | sliced | none | 0 (layer 1) | 2.72 | 0 | 6.98 | 0 | 1.0 | 290 |
| L-table pair, interlocked | on | 1 apart | 0.5 apart | sliced | none | 0 (layer 1) | 0.78 | 0 | 5.34 | 0 | 1.0 | 296 |
| Ring and disk | off | 5 clear | overlap 1,963 mm² | sliced | too close | 5.43 (layer 4) | 5.43 | | | no supports | 0.4 | 130 |
| Ring and disk | off | 3 clear | overlap 2,289 mm² | sliced | too close | 3.43 (layer 11) | 3.43 | | | no supports | 0.4 | 132 |
| Ring and disk | off | 2 clear | overlap 2,462 mm² | sliced | too close | 2.43 (layer 3) | 2.43 | | | no supports | 0.4 | 132 |
| Ring and disk | off | 1 clear | overlap 2,641 mm² | sliced | too close | 1.43 (layer 8) | 1.43 | | | no supports | 0.4 | 132 |
| Ring and disk | off | 0.5 clear | overlap 2,733 mm² | sliced | too close | 0.93 (layer 3) | 0.93 | | | no supports | 0.4 | 133 |
| Ring and disk | on | 5 clear | overlap 1,963 mm² | sliced | too close | 5.43 (layer 4) | 5.43 | | | no supports | 0.4 | 131 |
| Ring and tall disk | off | 5 clear | overlap 1,963 mm² | sliced | too close | 5.43 (layer 13) | 5.43 | | | no supports | 0.6 | 160 |
| Ring and tall disk | on | 5 clear | overlap 1,963 mm² | sliced | too close | 5.43 (layer 13) | 5.43 | | | no supports | 0.6 | 159 |
| Ledges 5 apart, overhang 1.5 | off | 2 apart | 2 apart | sliced | none | 4.12 (layer 84) | 4.12 | | | no supports | 0.2 | 106 |
| Ledges 5 apart, overhang 2.5 | off | 0, touching | 0, touching | sliced | none | 3.12 (layer 84) | 3.12 | | | no supports | 0.2 | 107 |
| Ledges 5 apart, overhang 4 | off | overlap 90 mm² | overlap 90 mm² | sliced | too close | 1.62 (layer 84) | 1.62 | | | no supports | 0.2 | 108 |
| Ledges 5 apart, overhang 1.5 | on | 2 apart | 2 apart | sliced | none | 4.12 (layer 84) | 4.12 | | | none made | 0.2 | 106 |
| Ledges 5 apart, overhang 2.5 | on | 0, touching | 0, touching | sliced | none | 3.12 (layer 84) | 3.12 | | | none made | 0.2 | 106 |
| Ledges 5 apart, overhang 4 | on | overlap 90 mm² | overlap 90 mm² | **refused**, -101, Ledge #1 and Ledge #2 | too close | | | | | | 0.1 | |
| Ledges 12 apart, overhang 1.75 | on | 8.5 apart | 8.5 apart | sliced | none | 10.87 (layer 84) | 10.87 | | | none made | 0.2 | 106 |
| Ledges 12 apart, overhang 3 | on | 6 apart | 6 apart | sliced | none | 0 (layer 1) | 1.01 | 0 | 2.93 | 0 | 0.3 | 137 |
| Ledges 12 apart, overhang 6 | on | 0, touching | 0, touching | sliced | none | 0 (layer 1) | 0.14 | 0 | 1.04 | 0 | 0.4 | 149 |
| Ledges 12 apart, overhang 8 | on | overlap 120 mm² | overlap 120 mm² | **refused**, -101, Ledge #1 and Ledge #2 | too close | | | | | | 0.1 | |
| Ledges 14.5 apart, overhang 3 | on | 8.5 apart | 8.5 apart | sliced | none | 0 (layer 1) | 2.95 | 0 | 5.43 | 1.97 | 0.4 | 135 |
| Ledges 18 apart, overhang 3 | on | 12 apart | 12 apart | sliced | none | 1.32 (layer 1) | 5.49 | 1.32 | 8.93 | 5.47 | 0.3 | 135 |
| Ledges 28.5 apart, overhang 10 | on | 8.5 apart | 8.5 apart | sliced | none | 8.30 (layer 1) | 9.29 | 8.30 | 9.29 | 7.74 | 0.4 | 167 |
| Ledges 32 apart, overhang 10 | on | 12 apart | 12 apart | sliced | none | 11.66 (layer 1) | 12.79 | 11.66 | 12.79 | 11.24 | 0.4 | 167 |
| Two Tops, bricked | off | 5 apart | overlap 423 mm² | sliced | too close, cantilever | 5.62 (layer 16) | 5.62 | | | no supports | 2.0 | 322 |
| Two Tops, bricked | off | 1 apart | overlap 690 mm² | sliced | too close, cantilever | 1.71 (layer 33) | 1.71 | | | no supports | 2.0 | 319 |
| Two Bottom Inners, bricked | off | 5 apart | overlap 314 mm² | sliced | too close, cantilever | 5.62 (layer 45) | 5.62 | | | no supports | 2.1 | 343 |
| Two Bottom Inners, bricked | off | 1 apart | overlap 560 mm² | sliced | too close, cantilever | 1.62 (layer 47) | 1.62 | | | no supports | 2.1 | 338 |
| Two Carriages, bricked | off | 5 apart | overlap 222 mm² | sliced | too close, cantilever | 5.62 (layer 45) | 5.62 | | | no supports | 1.9 | 269 |
| Two Carriages, bricked | off | 1 apart | overlap 440 mm² | sliced | too close, cantilever | 1.62 (layer 45) | 1.62 | | | no supports | 1.9 | 271 |
| Two Tops, bricked | on | 12 apart | 0.6 apart | sliced | none | 1.93 (layer 1) | 6.15 | 1.93 | 6.15 | 2.61 | 3.2 | 478 |
| Two Tops, bricked | on | 8.5 apart | overlap 181 mm² | sliced | too close | 0 (layer 1) | 2.18 | 0 | 2.65 | 0 | 3.0 | 493 |
| Two Tops, bricked | on | 5 apart | overlap 423 mm² | **refused**, -101, Elevator_Block_Top #1 and #2 | too close | | | | | | 1.7 | |
| Two Bottom Inners, bricked | on | 12 apart | overlap 7 mm² | sliced | too close | 8.00 (layer 1) | 12.20 | 8.00 | 12.00 | 9.85 | 4.4 | 541 |
| Two Bottom Inners, bricked | on | 8.5 apart | overlap 140 mm² | sliced | too close | 4.39 (layer 1) | 8.61 | 4.39 | 7.89 | 6.35 | 3.5 | 528 |
| Two Bottom Inners, bricked | on | 5 apart | overlap 314 mm² | sliced | too close | 0.97 (layer 1) | 5.13 | 0.97 | 4.32 | 2.85 | 3.8 | 529 |
| Two Carriages, bricked | on | 12 apart | 1.9 apart | sliced | none | 9.12 (layer 1) | 12.62 | 9.12 | 11.78 | 10.40 | 2.1 | 337 |
| Two Carriages, bricked | on | 8.5 apart | overlap 71 mm² | sliced | too close | 5.62 (layer 1) | 9.12 | 5.62 | 7.81 | 6.44 | 2.3 | 332 |
| Two Carriages, bricked | on | 5 apart | overlap 222 mm² | sliced | too close | 2.13 (layer 1) | 5.62 | 2.13 | 4.26 | 2.89 | 2.2 | 336 |

## The answers to what item 14 lists as not known

1. **Nested L's, supports off.** Orca slices them at every gap tried, 5, 3, 2, 1 and
   0.5 mm between true outlines, in a row whose convex hulls overlap and as an interlocked
   pair, with no warning. It never refused and never warned of closeness on these; the
   least distance between the two instances' wall centre lines is the gap plus one line
   width (5.62 mm at 5 mm). The real blocks nested like bricks slice at 5 and 1 mm too,
   with Orca's warning "too close to others" (see below). So
   nesting changes nothing for Orca with supports off: as side by side, 1 mm slices.
2. **Supports on, nested, 12 and 8.5 mm.** Every nested plate slices at both. At 12 mm
   no support touches or enters another instance: the least distance from one instance's
   supports to another instance's part is 6.15 mm (centre lines, the two Tops), the
   supports stay at least 2.61 mm outside the other's shadow, and the nearest two
   instances' supports come is 1.32 mm (centre lines, 0.7 mm clear, the first layer of the
   ledges with 3 mm overhangs). At 8.5 mm Orca still slices every plate, but the supports
   meet: the two bricked Tops' supports cross each other on the first layer and stand
   inside each other's shadow, and the supports of the ledges with 3 mm overhangs cross
   each other on the first layer (staying 1.97 mm outside the other's shadow); no support
   touches the other part itself (least 2.65 mm, centre lines, the Tops). Of the nested
   plates with supports on, Orca refused only the bricked Tops at 5 mm, and let the
   L-tables through at 5, 3 and 1 mm although their supports cross on the first layer (at
   3 and 1 mm on the second as well). **Orca's refusal is not a guard against supports
   meeting.**
3. **A part in the hole of a ring.** It slices, with 5, 3, 2, 1 and even 0.5 mm clear all
   round, supports off and on, a low disk and a tall one. Orca warns "Disk #1 is too close
   to others, and collisions may be caused." every time, 5 mm clear included.
4. **Parts 5 mm apart at the plate that overhang towards each other.** With supports off,
   Orca slices them even when their shadows overlap (by 3 mm over 30 mm, 90 mm²): it looks
   at each layer, where the parts are 1 mm apart, and warns "too close to others" only once
   the shadows overlap. With supports on, overlapping shadows are refused (-101), at 5 mm
   and at 12 mm apart at the plate. Shadows that only touch slice, but then one ledge's
   supports stand 1.04 mm (centre lines, about 0.4 mm clear) from the other ledge's part,
   and the two ledges' supports cross on the first layer. So with supports off the measure
   could be less than the whole shadow (each layer's outline); with supports on it cannot:
   supports stand on the plate under every overhang, so they need the room measured from
   the shadow of the whole part, and they spread further than the shadow at their foot.

## Orca's warning "too close to others"

Orca added "<instance> is too close to others, and collisions may be caused." on every ring
plate, on every bricked pair whose convex hulls overlap, and on the ledges whose shadows
overlap; never on the L rows or L-table rows, whose hulls overlap too, nor on any plate
whose hulls stay apart. What decides it inside Orca was not found. It is only a warning:
every plate that carried it with supports off sliced. Once the rule lets parts nest, a
user who nests a ring and a disk, or two blocks, gets this warning in the sliced file's
summary on a plate that prints well.

## Decisions made

1. The measurement bypasses the placement check by calling `write_plate_3mf` and
   `slice_plate` directly, as `slice/scripts/measure_plate.py` does, rather than lowering
   `SPACING_MM` in a test; nothing of the slice service's code changed.
2. The script lives at
   [slice/trials/nesting/measure_nesting.py](../../../../slice/trials/nesting/measure_nesting.py),
   the place the assignment named; it is not under `slice/scripts/`, so the slice service's
   independence test (which scans `slice/scripts/`) is not asked to cover it. It reads the
   real parts from the slice service's own copy in `slice/tests/fixtures/frc-parts/`, the
   same bytes as `contracts/examples/parts/real/`.
3. "True outline seen from above" is measured as the shadow: the union of every triangle
   of the placed part projected onto the plate, holes kept, as item 14's reading says. The
   distances are shapely's exact polygon distances.
4. "Supports touch or cross the other part" is answered with three figures from the G-code:
   supports against the other instance's walls and infill on the same layer (touching), the
   supports' distance to the other's shadow (crossing under it), and supports against the
   other's supports on the same layer (meeting). A distance between centre lines under the
   0.62 mm line width counts as touching.
5. The real-part nest is the brick layout of two identical Elevator Blocks, the only kind of
   nest the eight real parts allow; the other five parts' shadows fill their hulls.
6. The L-table (a slab overhanging a stem by 5 mm) stands for an L that needs supports, since
   a plain L prism makes no supports at all.
7. Four plates of ledges were added after the first two passes, to see facing overhangs with
   supports at exactly 8.5 and 12 mm between shadows, which the first list lacked.

## What the rule can be

With supports off, the measurement supports any spacing down to 1 mm between true outlines
for real parts and 0.5 mm for the synthetic ones: Orca sliced every nested plate tried, as
it did side by side, and never refused one. The present 5 mm holds for nested parts with 4
mm to spare, exactly as it does for parts side by side. Measuring the shadow of the whole
part is more than Orca needs with supports off (it sliced ledges whose shadows overlap),
but it is safe, and it is the one measure that also holds with supports on. With supports
on, the smallest spacing the measurement supports is 12 mm between shadows: at 12 mm no
support touched another part, entered another's shadow or met another's supports, though
the nearest pair came 0.7 mm from meeting on the first layer. 8.5 mm, which sliced every
pair side by side, is not enough for nested parts: Orca slices them, but the bricked Tops'
supports, and the supports of ledges with short overhangs, cross each other on the first
layer, and the Tops' stand inside each other's shadow. So the present 12 mm holds for nested parts,
measured between the shadows of the whole parts, and should not be lowered; the shadow is
what must be measured with supports on, because supports stand on the plate under every
overhang.

## Targets missed

None of the four questions is left open. The cause of Orca's "too close to others" warning
was not found (Orca's source is not in this worktree); its occurrences are recorded above.

## Not done

Nothing of the assignment. The rule itself is built by other batches.

## Needed from another lane

- The batches that change the placement check (the slice service and the wizard) should
  keep 5 mm and 12 mm, measured between the shadows of the whole parts (see "What the rule
  can be"), and update the slice service's guide and details, whose "Spacing" text says
  8.5 mm sliced every pair tried: true side by side, not nested.
- The guide's sentence for the "too close to others" warning: a nested plate that prints
  well will carry it (see "Orca's warning 'too close to others'"). Whoever handles warnings
  shown to users (item 16) should know.
- An upstream check for the new rule could pin two plates from this record: the bricked
  Tops 12 mm apart with supports on (slices) and the L row 5 mm apart with supports off
  (slices, no warning).

## For the owner to look at

- At 8.5 mm between nested parts with supports on, Orca slices without complaint while
  two parts' supports cross on the first layer. The rule's 12 mm prevents this; Orca would
  not.
- Nesting a part in a ring, or two blocks, brings Orca's warning "is too close to others,
  and collisions may be caused." onto a plate that prints well.
