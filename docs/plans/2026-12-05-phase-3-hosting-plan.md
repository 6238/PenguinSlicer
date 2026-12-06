# Phase 3: the plan for hosting PenguinSlicer on Railway

Written Sat 2026-12-05, Pacific time, for [the hosting design](../specs/2026-12-05-phase-3-hosting-design.md)
(the design), which it builds. It gives no time estimates. The owner decided that evening
against a staging environment: everything here is the one hosted environment, the Railway
project's `production`.

## What the other lanes built

Each is described in its record and its component's documents; this plan builds on them.

- **The front server, hosted** ([record](../orchestration/phase-3/records/front-hosting.md)):
  the R2 form of the buckets, the health route, finishing work in flight at a stop, the
  client's address from Railway's header, the image, the log reader, the deploy check, the
  hosted measurements.
- **Signing in with Onshape** ([record](../orchestration/phase-3/records/front-signin.md)) and
  **the wizard's part** ([record](../orchestration/phase-3/records/wizard.md)).
- **The slice service, hosted** ([record](../orchestration/phase-3/records/slice.md)) and
  **its image on Railway** ([record](../orchestration/phase-3/records/slice-image.md)).

## What this lane builds

1. **Two front servers at once** (design, "The front service"): only the newest front server
   does background work; what both may write is harmless twice; the relay reads the bucket
   for what it does not know; a stopping front server starts no new background work.
2. **The slice service across its deploy** (design, "The slice service at Railway"): the
   front server's client gives up its connections and tries once more on a new one after a
   stopping answer or a failed connection, for requests safe to repeat; the slice service's
   health route; its version on its start and once-a-minute lines; its stop's own bound
   (`PENGUIN_SLICE_STOP_S`), under the draining time, with no wait to be gathered when set.
3. **The sign-in cookie's `__Host-` prefix** when hosted, the deploy check given each
   service's commit, and each image's version from the commit the deploy command records.
4. **`deploy/`**: the settings file (`deploy/settings.toml`, every non-secret setting, the one
   place each is written, with the folders each image is built from) and the commands
   `setup`, `deploy` and `check` (`python -m penguin_deploy`), with a fast suite against
   stand-ins for Railway and Cloudflare. Where the record of the running commit lives: the
   variable `PENGUIN_RELEASE_COMMIT` on each service at Railway, set by the deploy command and
   read by the image's build.
5. **The procedures**: [the hosting guide](../guides/hosting.md).
6. **The living documents** brought to the design: its "Differences from the documents as
   written".
7. **The hosted service brought up** without the owner's secrets, in its stated reduced form
   (the owner's decision of Sat 2026-12-05): the buckets, both services with their settings
   and generated keys, the custom domain and its DNS records, both images built at Railway;
   the front server serving with signing in not set up and its buckets on the container's
   own disk, saying so at every start and at the top of the deploy check's report.

## What waits for the owner

1. The PenguinSlicer Onshape app: its secret in the Keychain as
   `PENGUINSLICER_ONSHAPE_CLIENT_SECRET` (its client identifier, which is not a secret, is
   written into `deploy/settings.toml` already).
2. The R2 credential, in the Keychain as `PENGUINSLICER_R2_ACCESS_KEY_ID` and
   `PENGUINSLICER_R2_SECRET_ACCESS_KEY`.
3. The choice of what starts a deploy (design, "The owner's choice").

The steps of the first two are [the owner's steps](../orchestration/phase-3/owner-steps.md).

Then one command finishes the setup and one deploys: [the guide](../guides/hosting.md),
"The first time the owner's secrets exist".

## Verification

Each guarantee of the design, the test that holds it and the command that runs it. The
suites: `make -C deploy test`, `make -C front test`, `make -C slice test`,
`make -C delivery test`, `make -C together test`. Where a guarantee can be shown only on the
hosted service, the documented command is named and marked **hosted only**.

| Guarantee (design section) | Held by | Command |
|---|---|---|
| Only the project, environment, services, buckets and DNS records of PenguinSlicer are touched ("Where it runs", "Cloudflare") | `deploy/tests/test_settings.py` (`test_a_service_not_penguinslicers_is_refused`, `test_an_environment_but_production_is_refused`, `test_a_bucket_not_penguinslicers_or_the_trials_is_refused`, `test_only_the_hosted_addresss_dns_names_pass`, `test_a_settings_file_naming_anything_else_is_refused`); `deploy/tests/test_clients.py` (`test_only_penguinslicers_services_ids_are_held`, `test_the_projects_other_environment_is_never_named`, `test_a_bucket_not_penguinslicers_is_never_asked_for`) | `make -C deploy test` |
| Health check on both services, region, restart policy, serverless off, draining times, Dockerfile paths ("What a deploy does") | `deploy/tests/test_setup.py::test_from_nothing_it_makes_the_buckets_services_variables_domain_and_records`, `test_a_setting_changed_by_hand_is_put_back`; `deploy/tests/test_settings.py::test_the_draining_times_and_stop_bounds_fit_together` | `make -C deploy test`; at Railway **hosted only**: `python -m penguin_deploy setup` prints nothing to change |
| A release that cannot start never takes over | Railway's behaviour (SEEN, [the trial](../orchestration/phase-3/trials/railway.md), A); the health route answers only once the server serves: `front/tests/test_hosting.py`; the slice service's: `slice/tests/test_web.py` | **hosted only**: Railway's deploy view after `python -m penguin_deploy deploy` |
| Two front servers at once: only the newest does background work; a stored record never replaced by lost; the log's position decides whose lines are written; a delivery job's permission given once; the relay reads the bucket for what it does not know; a slice job submitted through the old one followed by the new one | `front/tests/test_two_front_servers.py`; `front/tests/test_stopping.py::test_once_asked_to_stop_it_starts_no_following_gathering_collecting_or_sweep`; the relay's in `delivery/relay/tests/` | `make -C front test`, `make -C delivery test` |
| A stopping answer or failed connection is tried once more on a new connection, for requests safe to repeat ("The slice service at Railway") | `front/tests/test_slice_client.py` | `make -C front test` |
| The slice service's stop ends within its bound and does not wait to be gathered when hosted | `slice/tests/test_cli.py::TestRunUntilStopped` (`test_the_stops_own_bound_stops_as_a_second_stop_does`, `test_a_drain_before_the_bound_cancels_it`) and the serve tests of the bound | `make -C slice test` |
| The slice service's health route and version | `slice/tests/test_web.py`, `slice/tests/test_version_file.py` | `make -C slice test`; **hosted only**: `railway ssh ... -- /app/slice/container/check-container.sh` ([the slice service's checks](../../slice/README-details.md#the-slice-containers-checks)) |
| The front server's version from the commit the deploy command records | `front/tests/test_image.py` | `make -C front test` |
| The client's address is Railway's header, never Cloudflare's | `front/tests/test_hosting.py`; the setup command refuses a settings file without the setting: `deploy/tests/test_settings.py` | `make -C front test`, `make -C deploy test` |
| The sign-in cookie carries `__Host-` when hosted | `front/tests/test_signing_in.py` | `make -C front test` |
| Scripts name themselves to Cloudflare | `deploy/tests/test_clients.py::test_every_request_names_itself_and_carries_the_token`; the front server's in `front/tests/test_r2.py` and `test_deploy_check.py` | `make -C deploy test`, `make -C front test` |
| The buckets with their rules; the custom domain and its two DNS records | `deploy/tests/test_setup.py::test_from_nothing_...`, `test_the_dns_records_railway_asks_for`, `test_a_quoted_txt_record_is_the_same_record` | `make -C deploy test` |
| R2's conditional writes and listings as the front server relies on them | `front/tests/bucket_interface.py` against the fake of R2 | `make -C front test`; **real R2 only**, the calibration run, made by an agent on a throwaway bucket of its own with the agents' Cloudflare token: `make -C deploy r2-calibration` (`deploy/tests/test_r2_calibration.py`); the owner's credentials themselves are tried by `python -m penguin_deploy setup` |
| The front server never starts with the development identity when hosted ("Security invariants") | `front/tests/test_dev_identity_hosted.py`; `front/tests/test_settings.py::test_the_development_identity_on_an_https_address_stops_the_start`; `deploy/tests/test_settings.py::test_the_development_identity_is_refused_in_the_settings_file` | `make -C front test`, `make -C deploy test` |
| A missing value the owner makes is never silent: the reduced form starts, says so at start, in the report of the joints and at the top of the deploy check, which `--whole` (passed by the deploy command once it holds the owner's values) fails; the keys and half an R2 credential still stop the start ("Secrets and settings") | `front/tests/test_settings.py` (`test_hosted_without_the_owners_values_it_starts_reduced`, `test_one_r2_value_without_the_other_still_stops_the_start_naming_the_missing_one`, `test_the_keys_still_stop_a_hosted_start_when_absent`); `front/tests/test_joints.py::test_the_reduced_form_is_named_in_the_report_and_at_start`; `front/tests/test_signing_in_limits.py::test_in_the_reduced_form_a_sign_in_answers_at_once_and_a_cookie_still_works`; `front/tests/test_deploy_check.py::test_the_reduced_form_passes_and_is_said_first_and_whole_makes_it_fail`; `deploy/tests/test_deploy.py::test_the_deploy_command_makes_the_check_fail_a_reduced_front_server_once_it_holds_the_values` | `make -C front test`, `make -C deploy test` |
| Failed sign-ins are limited, by address (an IPv6 one by its /64) and for the whole service ("Onshape") | `front/tests/test_signing_in_limits.py`; the relay's limits by address: `delivery/relay/tests/test_relay_limits.py::test_an_ipv6_address_is_counted_by_its_64` | `make -C front test`, `make -C delivery test` |
| Nothing of PenguinSlicer's reads another product's Onshape names; the calibration run serves on port 6238 ("Onshape") | `front/tests/test_settings.py::test_no_file_of_the_code_reads_another_products_onshape_names`, `test_another_products_onshape_names_are_never_read`; `front/tests/test_calibration.py` | `make -C front test` |
| The cookie keys are held to the relay's keys' form ("Secrets and settings") | `front/tests/test_settings.py::test_a_cookie_key_not_of_the_relays_keys_form_stops_the_start_unquoted` | `make -C front test` |
| Both servers listen on IPv6 and IPv4 together, since Railway's health check comes over IPv6 ("Where it runs") | `front/tests/test_hosting.py::test_listening_on_every_address_takes_both_ipv4_and_ipv6`; `slice/tests/test_cli.py::test_on_the_ipv6_any_address_serve_answers_ipv4_and_ipv6` | `make -C front test`, `make -C slice test`; **hosted only**: `railway ssh ... -- /app/slice/container/check-container.sh` |
| Each server runs as an unprivileged Unix user, and Orca as a third ("The images") | `slice/tests/test_orca_user.py`; the slice container's checks (`slice/container/check_confinement.py`, SEEN at Railway); the front server's image check (`front/scripts/image_check.py`, needs docker) | `make -C slice test`; **hosted only**: `railway ssh ... -- /app/slice/container/check-container.sh`; with docker: `make -C front image-check` |
| The keys are made in one change only for a front service never deployed, and never shown; a missing value is named, with what the service will lack; each command checks what it needs before it changes anything | `deploy/tests/test_setup.py` (`test_a_front_service_that_exists_without_a_key_is_refused_never_given_a_new_one`, `test_a_run_cut_short_before_the_keys_is_taken_up_by_the_next`, `test_a_deployed_front_service_without_either_key_is_refused`, `test_keys_are_kept_when_present`, `test_the_client_id_left_empty_is_said_with_what_the_service_lacks_and_it_goes_on`); `deploy/tests/test_deploy.py::test_without_what_it_needs_each_command_stops_naming_it_before_anything` | `make -C deploy test` |
| The slice service at Railway has no public domain and no TCP proxy, and an answer that cannot be read fails ("Security invariants") | `deploy/tests/test_setup.py` (`test_a_slice_service_reachable_from_outside_fails_the_setup`, `test_a_slice_service_with_a_tcp_proxy_fails_the_setup`, `test_an_answer_about_the_slice_services_domains_that_cannot_be_read_fails_closed`, `test_an_answer_about_tcp_proxies_that_cannot_be_read_fails_closed`) | `make -C deploy test`; **hosted only**: `python -m penguin_deploy setup` |
| The DNS zone and names are the code's constants; the setup command's output names no secret and not the account; variables not in the settings file are reported | `deploy/tests/test_settings.py::test_the_dns_names_and_the_zone_are_constants_of_the_code_not_of_the_file`, `test_a_settings_file_whose_address_is_not_penguinslicers_is_refused`; `deploy/tests/test_setup.py::test_settings_naming_another_site_reach_neither_railway_nor_cloudflare`, `test_from_nothing_...`, `test_variables_the_settings_file_does_not_name_are_reported_and_left`; `deploy/tests/test_clients.py::test_no_refusal_of_cloudflares_names_the_account` | `make -C deploy test` |
| The owner's R2 credential is tried before anything is given to Railway | `front/tests/test_credentials_check.py`; `deploy/tests/test_setup.py::test_the_owners_credentials_are_tried_before_railway_is_touched` | `make -C front test`, `make -C deploy test`; **real R2 only**: `python -m penguin_deploy setup` |
| The settings file is the one place; a change by hand is put back; folders to images written once | `deploy/tests/test_setup.py::test_run_again_it_changes_nothing`, `test_a_setting_changed_by_hand_is_put_back`; `deploy/tests/test_settings.py::test_each_dockerfile_copies_only_from_its_folders_in_the_settings_file` | `make -C deploy test` |
| Deploy: the services whose folders changed, slice first, Railway's outcome, a plain report, nothing rolled back, the record of the running commit | `deploy/tests/test_deploy.py` | `make -C deploy test` |
| Railway's limit on requests is kept | `deploy/tests/test_deploy.py::test_the_wait_for_a_deploy_asks_every_poll_interval_and_gives_up_at_its_bound`, `test_the_command_stops_plainly_when_railway_says_it_was_asked_too_often`; `deploy/tests/test_clients.py::test_the_requests_left_are_read_and_a_floor_kept` | `make -C deploy test` |
| The walk after every deploy: the hosted service used as a signed-in user would, as the test identity, the cookie made by the front server's own code with the key read at Railway, a tiny part sliced and downloaded, against the front server's reduced form as against the whole; a failed walk fails the deploy command, a busy slicer is reported apart; the key never in any output ("The walk") | `deploy/tests/test_walk.py`; `front/tests/test_walk_identity.py`; joined: `together/tests/test_deploy_walk.py`, with the real Orca `together/tests_orca/test_real_orca_deploy_walk.py` | `make -C deploy test`, `make -C front test`, `make -C together test`, `make -C together test-orca`; **hosted only**: `python -m penguin_deploy walk` |
| The test identity can never be a real user nor act for a real group, and its lines are left out of the log's reports of who uses the service ("Security invariants") | `front/tests/test_walk_identity.py`, `front/tests/test_log_reading_walk.py` | `make -C front test` |
| The deploy check: each service at its commit, the joints front to R2 and front to slice, from the front server's report of its joints on its own clock, with no credential | `front/tests/test_deploy_check.py`; `front/tests/test_joints.py`; `deploy/tests/test_deploy.py::test_the_check_is_given_both_commits_and_no_credential` | `make -C front test`; **hosted only**: `python -m penguin_deploy check` |
| The record of the running commit is written only after Railway reports success; changed paths are read whole | `deploy/tests/test_deploy.py` (`test_an_interrupt_during_the_upload_leaves_the_record_and_both_are_deployed_again`, `test_the_request_floor_met_during_the_wait_leaves_the_record`); `deploy/tests/test_clients.py::test_the_paths_changed_with_real_git_a_move_a_deletion_and_odd_names` | `make -C deploy test` |
| No request fails at a deploy of the front service; a progress stream ends cleanly and the page reconnects | Railway's behaviour (SEEN, the trial, E); the page's reconnecting: the wizard's suite | **hosted only**: `make -C front measure-hosted ARGS="stream ..."` across a deploy |
| Real Onshape sign-in | the stand-in, `front/tests/test_onshape.py` | **hosted only**, the calibration run: [the guide](../guides/hosting.md), "The first real sign-in" |
