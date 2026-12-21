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
and of the three stages of [the plan before other Onshape groups](../../../docs/plans/2026-12-17-before-other-groups-plan.md#units)
is built. [The build plan of the user documentation](../../../docs/plans/2026-12-21-documentation-plan.md)
fixes the page's two help lines before they are built; their examples are below until its
unit `documents` moves them.

`python3 contracts/scripts/check_to_be_built.py` holds this folder to the table: every file
here has its row, and every row its file.

| File | What it is | Built in |
|---|---|---|
| `wizard-front/report-failure-screen-help-opened.json` | The page's line `screen_help_opened` ([the wizard and the front server](../../wizard-front-server.md#the-pages-help-lines)) | the user documentation: unit `serving` (the front server), unit `help` (the page writes it) |
| `wizard-front/report-failure-screen-help-link-followed.json` | The page's line `screen_help_link_followed` ([the wizard and the front server](../../wizard-front-server.md#the-pages-help-lines)) | the user documentation: unit `serving` (the front server), unit `help` (the page writes it) |
