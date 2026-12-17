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
of [the build plan for a printer that cannot be connected to](../../../docs/plans/2026-12-08-printer-unreachable-plan.md)
and of [the build plan for the last print's ending](../../../docs/plans/2026-12-08-last-print-ending-plan.md)
is built. The examples here are those of stage 1 of
[the plan before other Onshape groups](../../../docs/plans/2026-12-17-before-other-groups-plan.md#units),
each built by the unit its row names; that stage's documents unit, 1D, moves each over the
as-built path (or beside it, for a file whose name says it is new) and deletes its row.
The units' tests read them here while the stage is built (the plan's decision 9).

`python3 contracts/scripts/check_to_be_built.py` holds this folder to the table: every file
here has its row, and every row its file.

| File | What it is | Built in |
|---|---|---|
| `configuration-default-2.json` | The built-in default in format 2, equal to `front/src/penguin_front/default_configuration_2.json` ([the configuration](../../configuration.md#to-be-built-format-2-an-onshape-groups-differences)) | 1A (the file), 1F (its read) |
| `configuration-differences.json` | An Onshape group's differences, format 2 | 1F |
| `configuration-file.json` | The configuration file History's Download saves and Put back from a file reads | 1H, 1F |
| `plate-configuration-phase-2.json` | The phase 2 plate configuration with `nozzle_flow` and `filament_overrides` ([the plate configuration](../../plate-configuration.md#to-be-built-the-nozzles-flow-and-the-filaments-changes)) | 1A (the form), 1B, 1C |
| `settings-table-2.json` | The table of settings, format 2 ([the table of settings](../../settings-table.md#to-be-built-format-2)) | 1B, 1C |
| `sliced-file.json` | The summary with `printer_model` ([the sliced file](../../sliced-file.md#to-be-built-the-printer-type-sliced-for)) | 1B |
| `slice-http/catalog-entries-request.json` | The body of `POST /catalog/entries`, with `process_names` ([the slice service's HTTP interface](../../slice-http-interface.md#to-be-built-the-wider-catalog-and-profiles)) | 1B |
| `slice-http/catalog-entries.json` | Its answer: one lost alias, one lost set of Orca print settings, two rows of the table of layers, one with `thin_as_medium` | 1B |
| `slice-http/catalog-offered.json` | The answer to `GET /catalog/offered`: four aliases, one with `no_high_flow_form` | 1B |
| `slice-http/filament-values.json` | The answer to `GET /filament-values` | 1C |
| `slice-http/unknown-filament.json` | `slice.unknown_filament` | 1C |
| `slice-http/bad-filament-overrides.json` | `slice.bad_filament_overrides` for a setting not offered | 1C |
| `slice-http/profiles-check-request.json` | The body of `POST /profiles/check` for the Settings step | 1C |
| `slice-http/profiles-check.json` | Its answer: a value past the table's bound and one past the A1's limit (`slice.setting_past_printer_limit`) | 1C |
| `wizard-front/configuration-new.json` | The answer to `GET /api/configuration?shape=new` for the differences of `configuration-differences.json` ([the wizard and the front server](../../wizard-front-server.md#to-be-built-the-configuration-format-2-its-history-and-the-catalog)) | 1F |
| `wizard-front/configuration-unusable.json` | The same read for unusable stored differences | 1F |
| `wizard-front/configuration-save-request.json` | The body of `PUT /api/configuration`, format 2 | 1F |
| `wizard-front/configuration-save-from-file-request.json` | The same with `from_file` | 1F |
| `wizard-front/configuration-saved.json` | Its `200` answer | 1F |
| `wizard-front/configuration-save-repeated.json` | Its `200` answer to a repeat after another user's save | 1F |
| `wizard-front/configuration-invalid.json` | `front.configuration_invalid`, now a failure of the service | 1F |
| `wizard-front/configuration-file-invalid-rule.json` | `front.configuration_file_invalid` with `why` `"rule"` | 1F |
| `wizard-front/configuration-file-invalid-value.json` | `front.configuration_file_invalid` with `why` `"value"` | 1F |
| `wizard-front/configuration-file-preview-request.json` | The body of `POST /api/configuration/file-preview` | 1F |
| `wizard-front/configuration-file-preview.json` | Its answer | 1F |
| `wizard-front/configuration-history.json` | The answer to `GET /api/configuration/history` | 1H |
| `wizard-front/configuration-history-entry.json` | The answer to `GET /api/configuration/history/<entry>` | 1H |
| `wizard-front/configuration-save-unknown.json` | `front.configuration_save_unknown` | 1H |
| `wizard-front/profiles-check-request.json` | The body of `POST /api/profiles/check` | 1F |
| `wizard-front/slice-submit.json` | A submit with `config_filament_id` and `config_profile_id` | 1F, 1W |
