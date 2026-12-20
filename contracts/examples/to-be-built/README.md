# Examples of shapes not yet built

The examples of the shapes that a contract fixes under a heading "To be built" and that no
component builds yet ([Shapes not yet built](../../README.md#shapes-not-yet-built)). No
component's test reads them as built. The pull request that builds a shape moves its example
over the as-built one of the same path under [examples/](../), deletes it here and deletes
its row below. A row naming two pull requests is a shape the first builds in part: the first
moves a copy holding only what it builds, as the contract that names the example says, and
leaves the example here; the second moves it as it stands and deletes it.

Every shape of
[the plan for printer delivery after the first prints](../../../docs/plans/2026-12-04-printer-after-first-prints-plan.md#the-pull-requests),
of [the build plan for a printer that cannot be connected to](../../../docs/plans/2026-12-08-printer-unreachable-plan.md),
of [the build plan for the last print's ending](../../../docs/plans/2026-12-08-last-print-ending-plan.md)
and of stages 1 and 2 of [the plan before other Onshape groups](../../../docs/plans/2026-12-17-before-other-groups-plan.md#units)
is built. Stage 3 of that plan fixes one shape before it is built, the page's line
`config_file_chosen`, whose example is below until unit 3D moves it.

`python3 contracts/scripts/check_to_be_built.py` holds this folder to the table: every file
here has its row, and every row its file.

| File | What it is | Built in |
|---|---|---|
| `wizard-front/report-failure-config-file-chosen.json` | The page's line `config_file_chosen` ([the wizard and the front server](../../wizard-front-server.md#to-be-built-stage-3-of-the-plan-before-other-onshape-groups)) | stage 3: unit 3A (the front server and the page's sender), 3W4 (the page writes it) |
