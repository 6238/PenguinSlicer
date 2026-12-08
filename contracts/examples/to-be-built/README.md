# Examples of shapes not yet built

The examples of the shapes that a contract fixes under a heading "To be built" and that no
component builds yet ([Shapes not yet built](../../README.md#shapes-not-yet-built)). No
component's test reads them as built. The pull request that builds a shape moves its example
over the as-built one of the same path under [examples/](../), deletes it here and deletes
its row below. A row naming two pull requests is a shape the first builds in part: the first
moves a copy holding only what it builds, as the contract that names the example says, and
leaves the example here; the second moves it as it stands and deletes it.

Every shape of
[the plan for printer delivery after the first prints](../../../docs/plans/2026-12-04-printer-after-first-prints-plan.md#the-pull-requests)
and of [the build plan for a printer that cannot be connected to](../../../docs/plans/2026-12-08-printer-unreachable-plan.md)
is built. The examples here are those of
[the build plan for the last print's ending](../../../docs/plans/2026-12-08-last-print-ending-plan.md).

`python3 contracts/scripts/check_to_be_built.py` holds this folder to the table: every file
here has its row, and every row its file.

| File | What it is | Built in |
|---|---|---|
| `wizard-front/printer-free-news-failed.json` | Free; another user's print failed ten minutes ago: news, exact. Replaces `printer-failed.json`, which is deleted | The last print's ending |
| `wizard-front/printer-free-news-finished-yours.json` | Free; the user's own print finished: news, exact | The last print's ending |
| `wizard-front/printer-free-stopped-from-page.json` | Free; a print stopped from the page, read from `fail_reason` | The last print's ending |
| `wizard-front/printer-free-at-printer-news.json` | Free; a print started on the printer's screen failed: news, exact | The last print's ending |
| `wizard-front/printer-free-span.json` | Free; an ending learned after the printer connector was silent: a span | The last print's ending |
| `wizard-front/printer-free-bound.json` | Free; an ending learned after a restart in a silence: a bound | The last print's ending |
| `wizard-front/printer-free-printer-word.json` | Free; the printer's word alone, a stop | The last print's ending |
| `wizard-front/printer-free-notice.json` | Free with a printer notice | The last print's ending |
| `wizard-front/printer-free-not-followed.json` | Free; the last ending a delivery job no longer followed | The last print's ending |
| `wizard-front/report-failure-last-ending-badge.json` | The page's line when it first draws a badge | The last print's ending |
| `wizard-front/report-failure-last-ending-seen.json` | The page's line when an ending is seen | The last print's ending |
| `relay-caller/paired-printer-record-last-ending.json` | The paired-printer record with its last ending | The last print's ending |
| `relay-caller/log-line-printer-ending.json` | The relay's line for an ending | The last print's ending |
| `relay-caller/log-line-printer-notice.json` | The relay's line when a printer notice comes | The last print's ending |
