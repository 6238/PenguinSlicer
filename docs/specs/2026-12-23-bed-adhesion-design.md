# Bed adhesion: design

**Wed 2026-12-23.** The Settings step's fourth quick change is **Bed adhesion**, a menu with a
brim or a raft. A **brim** is a flat rim round an instance's first layer. A **raft** is a few printed
layers under the whole instance. The **raft lift** is how far a raft lifts an instance off the plate.

## What a user sees

| Entry | What is printed | What it writes |
|---|---|---|
| Auto | A brim where Orca finds one is needed, the built-in default | Brim type Auto |
| Brim | A brim round every instance | Brim type Outer brim only |
| Raft | A raft under every instance, and no brim | Raft layers 3, and what a raft needs (below) |
| Off | Neither | Brim type No-brim |

A user who touches nothing gets the G-code of before: Auto is the profile's own value and writes
nothing. The menu always shows what will be printed. A profile that carries a raft shows Raft, and a
brim of another kind (Mouse ear) shows as an extra entry at the top, as on every quick change. The
changes box names the change in the menu's words: "Support › Bed adhesion: Raft (profile Auto)".

The screen recommends neither kind. What each is for is in
[the user page](../user/pages/settings-step.md#bed-adhesion) and the step's help text.

## What Raft writes, and why

- **Three raft layers.** Orca's documentation calls 2 to 4 enough. Three gives one layer on the
  plate and two under the part.
- **The gap under the part as wide as the one over a support in the same profile** (0.24 mm in
  Structural). Orca's own value is 0.1 mm; Bambu Lab's advice for a raft of the part's own filament
  is about 0.2 mm.
- **A support tip as wide as a line of support, on the 0.8 mm nozzles only.** Orca refuses the
  raft otherwise.

The gap and the tip follow for as long as Raft is chosen: whatever is changed after it (the nozzle,
the profile's own values, another setting), and when a stored plate is opened with another nozzle,
they are worked out again for what will be sliced. Choosing another profile clears Raft with every
other change.

The raft's width past the part (3.5 mm) and its first layer stay Orca's. A gap or tip the user or
the profile has set is left alone. Any other entry takes back what Raft set and nothing else, so a
raft and a brim are never both on through this menu.

## What a raft changes elsewhere

- **Height.** A part may stand that much less tall as the raft lifts it: about 0.7 mm on a 0.2 mm
  nozzle, 1.3 to 1.5 mm on 0.6 mm and 2.0 mm on 0.8 mm. Both placement checks work it out from the
  settings with [one formula](../../contracts/plate-configuration.md#a-raft).
- **Room between instances.** 8 mm with supports off, since two rafts that meet are refused; with
  supports on the 12 mm holds. At the plate's edge the 3 mm margin is enough.
- **A part resting on an edge.** Orca slices it with supports and a raft, and with neither alone.
  With a raft alone Orca's own words point at a gap in the part, which is wrong; the user reads the
  true cause and that Supports are missing.
- **The layer preview** draws the raft in the supports' colour, named "Supports, brim and raft",
  because Orca labels a raft as support. Time, filament and layers are Orca's own figures and
  include the raft.

## Kept work and older pages

The menu writes ordinary settings. A stored plate also keeps which of them Raft set, and one
without that opens as before. A stored plate or a profile keeps its
meaning and shows as it will be printed. A page opened before the deploy goes on sending what it
sent; a raft it set in advanced settings is now checked for height and room before Orca runs.

## Seen and believed

**Seen with the pinned Orca 2.4.2,** 74 slices with the values above and no failure: a small part on
each of the 36 printer types and nozzles; every profile of the built-in default (PETG, PLA, G-Flex
PETG) on the H2S's 0.6 mm nozzle, on a small foot, a block and a slab, with supports on and off; and
Structural with supports on the H2S's 0.8 mm nozzle, also as Raft chosen on the 0.6 mm nozzle leaves
it after the change to 0.8 mm, which the real-Orca suite now keeps. In each the raft was drawn, no brim was, and the
part began at the height the formula gives. The other filaments a group can add were not sliced on a
raft.

**Believed, since no raft has been printed:** that a part holds better on it, and that it comes off
cleanly with this gap. A first real print looks at both, and at the face that lay on the raft.

## Limits

- A profile saved with a raft in it, by Save as profile or in the configuration area, keeps the gap
  and tip it was saved with. One saved on a smaller nozzle is refused on the 0.8 mm nozzle, unless
  its tip is made wider there; every built-in profile is refused there too while its supports are on.
- A raft made wider in advanced settings needs more than 8 mm. The placement check does not know
  that; Orca then refuses the plate and the message names the pair.

## What changes from the design before

The menu was Brim, with Auto, Off and Outer only
([decision 12](../mockups/print-wizard/DECISIONS.md#settings-step-step-2)). The mockup keeps it.
