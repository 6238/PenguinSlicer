# PETG print profiles for the robot's parts: the record

The record of the work on the owner's request of Sat 2026-12-05 for PETG profiles that suit
the robot's real parts on the H2S, done Sun 2026-12-06 on the branch `print-profiles`. The
research and its figures are
[PETG print profiles for the robot's parts](../../research/2026-12-05-print-profiles-for-robot-parts.md).

## Look at this first

The built-in default's PETG now offers these four profiles, in this order, each with
supports on (tree supports placed automatically) and the filament profile Generic PETG:

| Profile | Purpose | Orca process profile | Key values | On its real part, against stock |
|---|---|---|---|---|
| Structural | bearing blocks, brackets and other parts that carry load | 0.24 mm Balanced Quality | 6 walls, 40% gyroid, 5 top and bottom layers; supports 0.24 mm under, 0.5 mm beside | Elevator Block Bottom Inner: 208 min, 123.8 g against 137 min, 69.3 g |
| Pulley | pulleys, gears and sprockets, where the teeth must be true | 0.18 mm Balanced Quality | 4 walls inner, outer, inner; outer wall 60 mm/s; 40% gyroid, 5 top and bottom; supports 0.5 mm beside | Pulley v3: 30 min, 4.25 g against 30 min, 3.79 g |
| Mount | camera and electronics mounts, stiff, with room for inserts | 0.24 mm Balanced Quality | 4 walls, 30% gyroid, 5 top and bottom; supports 0.24 mm under, 0.5 mm beside | Clamp Plate Inner: 20 min, 9.35 g against 18 min, 7.79 g |
| Draft | a quick check of shape and fit, with the least filament | 0.30 mm Standard | 2 walls, 10% lightning, 2 bottom layers; supports past 25 degrees, no bottom interface | Elevator Block Top: 70 min, 37.6 g against 89 min, 53.1 g |

PLA keeps its one Standard profile. On
[cooling for stronger layers](../../research/2026-12-05-print-profiles-for-robot-parts.md#cooling-for-stronger-layers)
the owner decided (Sat 2026-12-05) that the fan stays as the filament profile has it; the
test print that would show what less fan gains, and the feature it would justify, are an
entry of the plan's
[known future work](../../plans/penguin-slicer-plan.md#known-future-work), "Cooling for
stronger PETG layers".

## What changed

- **The built-in default** ([contracts/examples/configuration-default.json](../../../contracts/examples/configuration-default.json)
  and the front server's byte-for-byte copy `front/src/penguin_front/default_configuration.json`):
  PETG's Standard, Structural, Draft and Fine replaced by Structural, Pulley, Mount and
  Draft. No contract's shape changed: a profile's overrides already reach every process
  setting the four need.
- **The slice service's fast suite**, `slice/tests/test_configuration_profiles.py`: every
  profile of the three configuration examples names catalog profiles fitting the printer and
  overrides the slice service accepts; every profile of the built-in default slices with
  supports on, of an automatic type, not only on the plate and not only under critical
  regions; and a test that plants each of those faults and sees it found.
- **The slice service's real-Orca suite**, `slice/tests_orca/test_configuration_profiles.py`:
  each profile of the built-in default slices the Pulley v3 through the HTTP interface, with
  every override in the sliced file, supports laid, and no warning.
- **A measurement script**, `slice/scripts/compare_profiles.py`: real parts sliced with a
  configuration's profiles and with the stock process profiles they start from, through the
  HTTP interface; outside every suite.
- **The wizard's tests** that named the old profiles (PETG · Standard first, Fine,
  Structural's 4 walls) now name the new ones; the shared plates' test uses a plain profile of
  its own, since its point is the instances, not a profile's overrides. No wizard code
  changed.
- **Documents:** the configuration's contract (the built-in default's table, supports, the
  size), the front server's guide and details, the wizard's guide and details, the slice
  service's details (the two tests and the script), and the plan's item "Profiles for the
  real printer".
- **The slices**, one JSON line each: [slices-2026-12-06.jsonl](slices-2026-12-06.jsonl)
  (83 slices: the four profiles and the three stock profiles on five real parts, the
  variants weighed on the way, and the Pulley again after precise wall was turned off).

## Rulings

1. **The four replace the old PETG profiles**, by the owner's "update our profiles to match".
   A plate kept with the old Standard or Fine falls back to Structural with the wizard's
   notice.
2. **Structural is first**, so a plate whose user picks nothing is printed strong; Draft is
   last. Structural also names the slice service's default set's process profile, so the
   contract's statement that the default's first profile matches the default set still holds.
3. **Names**: Structural, Pulley, Mount, Draft: the kind of part, short, no sport. "Mount"
   rather than "Camera mount", since electronics mounts are the same use.
4. **Generic PETG stays the filament profile.** The H2S reported its spool as PolyLite PETG
   (GFG60), whose Orca profile differs from Generic PETG only in its flow limit (11.5 against
   12 mm³/s).
5. **No contract change.** Cooling would need one (a filament setting). The owner decided to
   keep the fan as it is; the experiment and the feature are in the plan's known future work.
6. **Gyroid over cubic** for Structural and the others, at 7 percent more time on the largest
   block: the evidence does not separate them, gyroid is the same in every direction, and it
   is what most sources name.
7. **0.24 mm layers for Structural and Mount, not 0.20 mm** as the web brief suggested: no
   process profile of the 0.6 mm nozzle has 0.20 mm, 0.24 mm is inside the tested strong range
   (40 percent of the nozzle), and Bambu names it its strength profile.
8. **Pulley at 0.18 mm, where Orca supports the top flange** (46 percent of the pulley's
   filament, outside the teeth), rather than 0.24 mm, where it leaves the flange's 1.6 mm ledge
   bare: the owner asked for supports, and the teeth are untouched either way.
9. **Inner, outer, inner walls for Pulley with precise wall off**: Orca ignores precise wall
   with that order and warns on every slice; off, the slice is the same and the warning goes.
10. **Draft's threshold 25 degrees**, inside Bambu's 20-degree overhang limit for PETG with a
    margin; supports stay on.
11. **No hole compensation anywhere**: no value suits every printer and spool; a test print
    sets it.
12. **No profile added** beyond the four: no source showed a common kind of PETG part they do
    not serve.

## What only printing can show

- The bearings' press fit in the blocks, inserts in a mount, a pulley's bore: what X-Y hole
  compensation they need.
- Whether the Pulley profile's teeth mesh better than stock, and the flange after its
  supports come off.
- Whether supports at a one-layer gap and 0.5 mm beside the part come off PETG cleanly.
- Whether Draft's lightning infill holds the blocks' long top faces.
- Layer strength at the filament profile's 40 to 90 percent fan (the experiment in the plan's known future work).
- Real print times against Orca's estimates.

## Suites

All on Sun 2026-12-06, in this worktree:

```
make -C slice test                 # 2,149 passed
make -C front test                 # 2,416 passed
make -C wizard test                # 1,520 page tests and 348 tools tests passed
python3 contracts/scripts/check_user_words.py; python3 contracts/scripts/check_to_be_built.py
python3 contracts/scripts/check_no_old_name.py; python3 contracts/scripts/make_nesting_plates.py --check
python3 contracts/scripts/make_settings_bounds.py --check
flock /var/tmp/penguin-locks/real-orca.lock slice/.venv/bin/pytest -q -p no:randomly slice/tests_orca/test_configuration_profiles.py   # 5 passed
make -C together test-orca         # 3 passed (takes the lock itself)
PLAYWRIGHT_BROWSERS_PATH=~/.cache/ms-playwright wizard/.venv/bin/python -m pytest wizard/tests_browser/test_storage.py \
    wizard/tests_browser/test_settings_step.py wizard/tests_browser/test_invalidation.py \
    wizard/tests_browser/test_panel.py wizard/tests_browser/test_layout_step.py   # 132 passed
```

The web sources were read by a research agent whose brief is not kept; every claim used is
cited in the research with its address.
