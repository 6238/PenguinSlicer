# Polymaker G-Flex PETG as a filament: the plan

Builds [the design the owner approved on Mon 2026-12-14](../specs/2026-12-13-g-flex-petg-filament-design.md).
The design is the reference for every value, rule and sentence; this plan cuts the work
into units that do not depend on each other, fixes what passes between them, and maps each
guarantee of the design to the test that holds it.

## Units

Each unit is built test-first in its own worktree on its own branch, and joined on
`feature/g-flex-petg-filament`. A unit states outcomes; the technique is the builder's.

| Unit | Branch | What it delivers | Where it works |
|---|---|---|---|
| Catalog | `feature/g-flex-catalog` | Own filament profiles in the profile catalog with their build rules; the G-Flex filament profile; the catalog, the table of settings and the table of filament profile names written again; the built-in default's third filament with its Standard configuration profile | `slice/`, [contracts/configuration.md](../../contracts/configuration.md), [contracts/sliced-file.md](../../contracts/sliced-file.md), `contracts/examples/configuration-default.json`, `contracts/examples/filament-profile-names.json`, the front server's copy of the default and the relay's copy of the names (data files only), the slice service's and the front server's guide and details where they describe the catalog or the default |
| Send log | `feature/g-flex-sendlog` | The relay's line `send` with `needs`, `sources`, `nozzle`, `preselected`, `print_from` and `changed`; the log reader's report of sends; printer delivery's guide on the one case where filament profiles of one material are not interchangeable | `delivery/`, [contracts/relay-caller.md](../../contracts/relay-caller.md), `front/src/penguin_front/log_reading.py` with its tests and the front server's details on the log |
| Page line | `feature/g-flex-page` | The page's line `source_chosen`, accepted and written by the front server | `wizard/`, `front/src/penguin_front/reports.py` with its tests, [contracts/wizard-front-server.md](../../contracts/wizard-front-server.md) |
| Records | `feature/g-flex-records` | What the print of Sun 2026-12-13 showed of an AMS, in what the H2S sends and the checklist of the session at the H2S; the plan's backlog entries; the component table of [CLAUDE.md](../../CLAUDE.md) | `docs/`, [CLAUDE.md](../../CLAUDE.md) |

The Send log and the Page line units both work in `front/`, in different files.

## What passes between units

A **place** is the contract's own: `{"kind": "external"}` or
`{"kind": "ams", "unit": <int>, "slot": <int>}`.

**The relay's line `send`** (the Send log unit writes it; nothing else reads it but the
report of sends), added to the fields it has, for a send accepted, repeated or refused:

| Field | Value |
|---|---|
| `needs` | the plate's `material`, `filament_id`, `nozzle_diameter_mm`, `nozzle_flow`, as the relay's own object of a plate's needs gives them; `null` when the sliced file's summary has none |
| `sources` | a list, one entry a filament source the printer reported: `place`, `material`, `profile_id`, `identified`, `loaded`, `can_choose`; `null` when the printer has sent no report |
| `nozzle` | the printer's reported `diameter_mm` and `flow`; `null` when not reported |
| `preselected` | the place the relay's rule preselects for this plate from those sources at this moment; `null` when none |
| `print_from` | the place the send named; `null` when it named none |
| `changed` | `true` when `print_from` is not `preselected`, comparing the two as written (both `null` is `false`) |

**The page's line `source_chosen`** (the Page line unit): a `what` of the page's reports
about itself, sent when the user picks a source other than the preselected one on the Send
step, with `preselected` (a place or `null`), `picked` (a place) and `slice` (the slice
job's id). Written by the front server as the page's other lines are.

**The report of sends**, `--report sends` of the log reader: one line a send from the
relay's `send` lines, with the time, the plate's filament profile (its short name from the
table of filament profile names where the id is known, else the id), the preselected
place, the place sent, and whether it was changed; a count of sends and of changed ones at
the end.

## Verification

Every guarantee of the design, the test that holds it and the command that runs it. A test
named here that does not exist is written by its unit.

| Guarantee | Test | Command |
|---|---|---|
| An own filament profile is its parent with the replaced settings, the name and the printers written over it | the catalog build on a made-up tree with a folder of own filament profiles | `make -C slice test` |
| The build refuses, naming the fault: a setting the parent lacks; a value of the wrong form or length; a value equal to the parent's; a name or a `filament_id` of an Orca filament profile; a missing parent; a printer the parent does not fit | one case each, same file | `make -C slice test` |
| Every own filament profile checked in equals its parent's catalog file with the own file written over it | derived from the files, no value typed again | `make -C slice test` |
| The built-in default's Standard configuration profile for G-Flex PETG names profiles of the catalog, has accepted overrides and supports on; PETG and Structural stay first | the existing checks of the configurations' profiles | `make -C slice test` |
| The table of settings lists 137 filaments | the count test | `make -C slice test` |
| The table of filament profile names holds `PMPE20` in the contract's example and the relay's copy | the two existing checks | `make -C slice test`, `make -C delivery test` |
| The front server's copy of the built-in default is the contract's example | the existing check | `make -C front test` |
| The checked-in catalog is what the script writes from the installed Orca, own filament profiles included | the existing real-Orca check | `make -C slice test-upstream` |
| A plate of the Standard configuration profile for G-Flex PETG slices and prints at 245 °C | the real-Orca slice of a real part with each configuration profile of the default, with the assertion added | `make -C slice test-upstream` |
| The line `send` holds `needs`, `sources`, `nozzle`, `preselected`, `print_from`, `changed`, for a send accepted and for one refused | the relay's tests of the send | `make -C delivery test` |
| With the AMS of Sun 2026-12-13 (slots 1, 3, 4 `GFG60`, slot 2 `GFG99`, nothing loaded), a Generic PETG plate sent to slot 1 reads `preselected` slot 2 and `changed` true | same | `make -C delivery test` |
| A send with no report from the printer holds `sources` `null` and does not fail | same | `make -C delivery test` |
| The line holds nothing but places, materials, ids of Orca's and figures: no colour, no spool name, no access code | same, by the line's exact keys | `make -C delivery test` |
| Picking another source than the preselected one writes `source_chosen` once with both places; picking the preselected one writes nothing | the wizard's tests of the Send step and of its reports | `make -C wizard test` |
| The front server accepts `source_chosen` with its fields and refuses a malformed one as it refuses the page's other lines | the front server's tests of the page's reports | `make -C front test` |
| The report of sends prints one line a send and the two counts, from a log folder | the log reader's tests | `make -C front test` |
| The contracts' words and examples hold | the five check scripts, run by every fast suite | `make -C onshape test` |
| The real parts still agree | the joined suite, unchanged | `make -C together test` |

Outside systems: the pinned Orca is run by the real-Orca suite, under the real-Orca lock.
The printer's report in the relay's tests is the simulated printer's form with the values
seen on Sun 2026-12-13; no fake changes. No joined test is added: nothing here is shown
only by real processes together.

## Order of integration

The four branches are merged into `feature/g-flex-petg-filament` after `origin/main`, the
whole is reviewed once by someone who built none of it, the sweep and every suite are run
on the joined result, and one pull request takes it to `main`. Then both services are
deployed, the slice service first.
