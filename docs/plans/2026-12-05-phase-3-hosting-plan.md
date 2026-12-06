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
7. **The hosted service brought up** as far as it goes without the owner's secrets: the
   buckets, both services with their settings and generated keys, the custom domain and its
   DNS records, both images built at Railway. The front server then refuses to start, naming
   the first missing secret, and the health check keeps it from taking over.

## What waits for the owner

1. The PenguinSlicer Onshape app: its secret in the Keychain as
   `PENGUINSLICER_ONSHAPE_CLIENT_SECRET`, and its client identifier, which is not a secret,
   written into `deploy/settings.toml`.
2. The two R2 credentials, in the Keychain as `PENGUINSLICER_R2_ACCESS_KEY_ID`,
   `PENGUINSLICER_R2_SECRET_ACCESS_KEY`, `PENGUINSLICER_LOG_R2_ACCESS_KEY_ID` and
   `PENGUINSLICER_LOG_R2_SECRET_ACCESS_KEY`.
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
| R2's conditional writes and listings as the front server relies on them | `front/tests/bucket_interface.py` against the fake of R2 | `make -C front test`; **real R2 only**, the calibration run, made by an agent on a throwaway bucket of its own with the agents' Cloudflare token: `make -C front test-r2`; the owner's credentials themselves are tried by `python -m penguin_deploy setup` |
| The front server never starts with the development identity on Railway ("Security invariants") | `front/tests/test_dev_identity_hosted.py` | `make -C front test` |
| Both servers listen on IPv6 and IPv4 together, since Railway's health check comes over IPv6 ("Where it runs") | `front/tests/test_hosting.py::test_listening_on_every_address_takes_both_ipv4_and_ipv6`; `slice/tests/test_cli.py::test_on_the_ipv6_any_address_serve_answers_ipv4_and_ipv6` | `make -C front test`, `make -C slice test`; **hosted only**: `railway ssh ... -- /app/slice/container/check-container.sh` |
| Each server runs as an unprivileged Unix user, and Orca as a third ("The images") | `slice/tests/test_orca_user.py`; the slice container's checks (`slice/container/check_confinement.py`, SEEN at Railway); the front server's image check (`front/scripts/image_check.py`, needs docker) | `make -C slice test`; **hosted only**: `railway ssh ... -- /app/slice/container/check-container.sh`; with docker: `make -C front image-check` |
| The keys are made only when the front service is created, and never shown; a missing secret is named | `deploy/tests/test_setup.py` (`test_a_front_service_that_exists_without_a_key_is_refused_never_given_a_new_one`, `test_keys_are_kept_when_present`, `test_an_owner_secret_absent_stops_it_before_anything_changes`) | `make -C deploy test` |
| The slice service at Railway never has a public domain | `deploy/tests/test_setup.py::test_a_slice_service_reachable_from_outside_fails_the_setup` | `make -C deploy test`; **hosted only**: `python -m penguin_deploy setup` |
| The settings file is the one place; a change by hand is put back; folders to images written once | `deploy/tests/test_setup.py::test_run_again_it_changes_nothing`, `test_a_setting_changed_by_hand_is_put_back`; `deploy/tests/test_settings.py::test_each_dockerfile_copies_only_from_its_folders_in_the_settings_file` | `make -C deploy test` |
| Deploy: the services whose folders changed, slice first, Railway's outcome, a plain report, nothing rolled back, the record of the running commit | `deploy/tests/test_deploy.py` | `make -C deploy test` |
| Railway's limit on requests is kept | `deploy/tests/test_deploy.py::test_the_wait_for_a_deploy_asks_every_poll_interval_and_gives_up_at_its_bound`, `test_the_command_stops_plainly_when_railway_says_it_was_asked_too_often`; `deploy/tests/test_clients.py::test_the_requests_left_are_read_and_a_floor_kept` | `make -C deploy test` |
| The deploy check: each service at its commit, the joints front to R2 and front to slice | `front/tests/test_deploy_check.py`; `deploy/tests/test_deploy.py::test_the_check_is_given_the_log_buckets_read_only_credential_and_both_commits` | `make -C front test`; **hosted only**: `python -m penguin_deploy check` |
| The walk after every deploy: the hosted service used as a signed-in user would, as the test identity, the cookie made by the front server's own code with the key read at Railway, a tiny part sliced and downloaded; a failed walk fails the deploy command, a busy slicer is reported apart; the key never in any output ("The walk") | `deploy/tests/test_walk.py`; `front/tests/test_walk_identity.py`; joined: `together/tests/test_deploy_walk.py`, with the real Orca `together/tests_orca/test_real_orca_deploy_walk.py` | `make -C deploy test`, `make -C front test`, `make -C together test`, `make -C together test-orca`; **hosted only**: `python -m penguin_deploy walk` |
| The test identity can never be a real user nor act for a real group, and its lines are left out of the log's reports of who uses the service ("Security invariants") | `front/tests/test_walk_identity.py`, `front/tests/test_log_reading_walk.py` | `make -C front test` |
| No request fails at a deploy of the front service; a progress stream ends cleanly and the page reconnects | Railway's behaviour (SEEN, the trial, E); the page's reconnecting: the wizard's suite | **hosted only**: `make -C front measure-hosted ARGS="stream ..."` across a deploy |
| Real Onshape sign-in | the stand-in, `front/tests/test_onshape.py` | **hosted only**, the calibration run: [the guide](../guides/hosting.md), "The first real sign-in" |
