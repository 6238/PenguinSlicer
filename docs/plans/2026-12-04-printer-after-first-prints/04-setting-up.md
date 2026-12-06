# PR-4 to PR-7: setting up, the connector's screen, and from the log to a test

Part of [the plan](../2026-12-04-printer-after-first-prints-plan.md). None of these four
pull requests rests on a believed fact about the H2S. PR-4 and PR-5 are what the owner's
Windows computer meets first.

---

## PR-4: the connector served by the front server; any address; pairing in seconds

Builds [One file, short commands](../../specs/2026-12-03-printer-after-first-prints-design.md#one-file-short-commands)
and [Pairing](../../specs/2026-12-03-printer-after-first-prints-design.md#pairing); record
items 3 and 4; the owner's decisions "any address" and "the connector's code is fetched from
the front server at each start". Three of its four subjects were not adversarially reviewed:
read [that section of the plan](../2026-12-04-printer-after-first-prints-plan.md#the-four-parts-the-owners-review-added)
before building.

**Order.** T4.1 then T4.2 (they share `delivery/tests/link_faults.py`,
`delivery/together/__main__.py` and `test_connector_cli.py`). In parallel with them: T4.4,
T4.8. Then T4.3 (after T4.2), T4.5 (after T4.4), T4.6 (after T4.3, with T4.3's interface
it can start beside it). T4.7 after T4.3 (both edit `__main__.py`). T4.9, T4.10, T4.11
last, in that order.

### T4.1 The connector takes any address, and follows no redirect (first)

**Files:** `delivery/connector/penguin_delivery_connector/config.py` (`check_backend_url`
105-120, `ConnectorConfig.dev` 63, `load_config` 139-141), `__main__.py` (163-177, 418-422,
511, the `--dev` option 644-645), `run_loop.py:883-892` (`preflight`'s check and warning),
`relay_client.py:204-206` (`_request` passes `allow_redirects=False`; an answer of status
300 to 399 is a failure of its own, whose line says the server redirected and never
names the place), `together/joined/printer.py:12, 143` (the joined connector is started
without `--dev`), and every other place `grep -rn -e "--dev" delivery together` finds.
Tests: `test_connector_config.py` (94-107, 127-141, 162-170), `test_connector_cli.py`
(243-255, 338, 590-616, 791, 879-884), `test_connector_run_loop.py:732`,
`test_connector_relay_client.py`.

**Tests first**
- `test_an_http_address_is_taken_as_an_https_one_with_no_option_and_no_warning`
- `test_an_address_that_is_not_http_or_https_with_a_host_is_refused` (`ftp://x`, `http://`,
  `localhost:8600`, an address with a path, with a quote, with a line break). An address
  has no path: PenguinSlicer is served at the root of its address (the plan's decision
  88).
- `test_a_redirect_is_not_followed_and_is_a_failure_of_its_own` (a sync, a download and a
  telemetry request each answered `302` to another host: nothing is asked of that host,
  and the failure is not reported under another route's words)
- `test_a_settings_file_that_still_holds_dev_is_read_without_error`
- `test_the_settings_file_holds_exactly_the_documented_keys` (no `dev`)

**Why this could not be the relay's:** the refusal is the connector's own code, and it is
the connector's own client that decides where its token and a download's secret go.

- [ ] Tests seen to fail; built; `make -C delivery test` and `make -C together test` pass
      (the joined suite starts the connector, so the removed option is met there);
      committed

### T4.2 The relay takes plain HTTP (after T4.1)

**Files:** `delivery/relay/penguin_delivery_relay/connector_app.py` (`https_refused` 102-105
and its three uses), `contract.py:98` (`RelaySettings.dev` removed),
`front/src/penguin_front/relaying.py:289`, `front/src/penguin_front/server.py:214-222` (the
warning's sentence no longer says the relay accepts plain HTTP only then). Tests:
`test_relay_service.py:1768, 1831` and `test_relay_telemetry.py:317` are replaced by
`test_a_valid_token_over_plain_http_is_served_on_every_token_route`; every `dev=True`
loses the argument in each file that `grep -rl "dev=True" delivery front together`
lists (18 files on Fri 2026-12-04, among them `delivery/tests/link_faults.py`,
`delivery/together/caller.py`, `delivery/together/__main__.py`,
`delivery/tests/test_versions_together.py`, `front/tests/test_real_relay.py`,
`front/tests/test_relay_start.py` and `front/tests/relay_fake.py`); the commit message
lists them.

- [ ] Tests seen to fail; built; `make -C delivery test`, `make -C delivery test-together`,
      `make -C front test`, `make -C front coverage` and `make -C together test` pass;
      committed

### T4.3 The entry that `connector.py` calls, and the commands as each system takes them (after T4.2)

**Files**
- Create: `delivery/connector/penguin_delivery_connector/entry.py`, `commands.py`
- Modify: `config.py:21-31` (`PAIR_COMMAND`, `FIRST_PAIR_COMMAND`, `NO_ADDRESS` give way to
  `commands`), every sentence that names a command (`__main__.py:185, 269-271, 308-309, 415,
  491, 536, 549, 574`; `config.py:204, 208`; `run_loop.py:582, 639`), `paths.py`
  (`default_home` is no longer what a person meets; `--home` stays for the suites),
  `__main__.py` (`--backend` stays as an option of `python -m`, which no sentence names),
  `pyproject.toml` (`[project.scripts]` removed).
- Test: `delivery/connector/tests/test_connector_entry.py` (new), `test_connector_cli.py:279`,
  `test_connector_config.py:264`, `test_connector_review_fixes.py:39-66`,
  `test_connector_pairing.py:307, 413`, `delivery/tests/test_pairing_together.py:179`.

**Interfaces (produces)**
- `entry.run(*, address: str, script: str, home: str, fetched: bool,
  fetch_error: str | None, argv: list[str]) -> int`
  The contract's frozen call. `address` is the server the file came from; `script` the
  file's path as started; `home` the settings folder; `fetched` whether this start's fetch
  of the code succeeded; `fetch_error` the last lines of `uv`'s error when it did not.
  Before anything else it imports every module of the package and `bambulabs_api`
  (`entry.MODULES`, a tuple that a test holds equal to the package's files), so that
  a later reinstall of the package beside a running `run` changes no code that `run`
  goes on to use. It sets `sys.stdout` and `sys.stderr` to `errors="backslashreplace"`,
  then runs the command. `fetched`, `fetch_error` (cut to 400 characters, cleaned as a
  telemetry report's text is) and the wheel's `code_of` go into the `connector_started`
  telemetry report.
- `commands.Commands(script: str, platform: str, executable: bool)` with
  `.pair`, `.run`, `.status`. `<name>` is the file's own name as saved. The forms, exactly:
  on `win32`, `uv run connector.py pair`, and for a name with a space or a parenthesis
  `uv run "connector (1).py" pair` (double quotes, which `cmd.exe` and PowerShell both
  take); elsewhere, when the file is executable, `./connector.py pair` and
  `./'connector (1).py' pair`, and when it is not, `uv run connector.py pair` and
  `uv run 'connector (1).py' pair`. A name holding `"`, `'`, `$`, a backquote or `%`
  (which no browser writes) is not printed: the sentence says to rename the file
  `connector.py` first.

**Rules.** The address is always the one `connector.py` gives; `pair` writes it. `run` with
settings paired to another address says so and stops, naming the pair command. A settings
folder that cannot be made or written is a sentence, never a traceback.

**Tests first**
- `test_the_entry_accepts_exactly_the_contracts_keyword_arguments` (reads
  `contracts/examples/to-be-built/connector-relay/connector-entry.json`)
- `test_pair_takes_its_address_from_the_entry_and_asks_for_none`
- `test_run_refuses_settings_paired_to_another_address_and_says_how_to_pair`
- `test_each_sentence_gives_the_command_in_the_form_the_system_takes`: the exact text of
  each form above (Windows; macOS with and without the execute bit; a file named
  `connector (1).py`; a folder with a space and with a non-ASCII letter; a name holding a
  `$`) (Review Focus 4)
- `test_the_entry_imports_every_module_before_it_runs_a_command`, and
  `test_no_module_of_the_package_imports_inside_a_function` (a scan of the package's
  syntax trees, hooked as the words test is; today `printer.py:697` and `:716` import
  inside functions and are moved to the top)
- `test_connector_started_carries_fetched_the_fetch_error_and_the_codes_mark`
- `test_a_settings_folder_that_cannot_be_written_is_a_sentence` (Review Focus 4)
- `test_a_printer_name_outside_the_consoles_code_page_does_not_stop_a_line`
- `test_no_sentence_names_python_m_or_backend`

**Why this could not be the relay's:** it is how the code starts on that computer.

- [ ] Tests seen to fail; built; `make -C delivery test` passes; committed

### T4.4 The connector's code packed as one wheel (parallel)

**Files**
- Create: `delivery/relay/penguin_delivery_relay/connector_files.py`
- Modify: `delivery/relay/penguin_delivery_relay/__init__.py` (exports), `delivery/Makefile`
  (the `connector-tarball` target and its help line removed).
- Test: `delivery/relay/tests/test_relay_connector_files.py` (new);
  `delivery/connector/tests/test_connector_package.py:108-115` (`test_the_versions_agree`
  also asserts the version is `1.1.0`, with the reason in its message).

**Interfaces (produces)**
- `pack_connector(folder: Path) -> ConnectorFiles`; `ConnectorFiles(script_template: str,
  wheel_name: str, wheel: bytes, code_of: str)`; `ConnectorUnusable(Exception)`.
- `WHEEL_NAME = "penguin_delivery_connector-1.1.0-py3-none-any.whl"`
- `ADDRESS_PLACEHOLDER = "__PENGUINSLICER_ADDRESS__"`

**How.** The wheel is written with the standard library (`zipfile`): every `.py` of
`penguin_delivery_connector/`, and a `dist-info` with `METADATA` (name, version,
`Requires-Python`, one `Requires-Dist` for each dependency of `connector/pyproject.toml`,
read with `tomllib`), `WHEEL` and `RECORD` (SHA-256 of each file). Files are added in sorted
order with a fixed time, so two packings of one folder are the same bytes. No tests, no
`__pycache__`, no `connector.py`. One file is written by the packing and is not in the
folder: `penguin_delivery_connector/_code_of.py`, holding `CODE_OF = "<12 hexadecimal
digits>"`, the start of the SHA-256 over the package's files in sorted order (their names
and bytes). `ConnectorFiles.code_of` holds the same value, so the relay can say in a line
whether a connector's `connector_started` names the code this deploy serves. Run from the
checkout, where no such file exists, the connector reports `code_of` as null.

**Tests first**
- `test_two_packings_of_one_folder_are_the_same_bytes`
- `test_the_codes_mark_is_the_same_for_the_same_files_and_changes_with_one_byte`
- `test_the_wheel_holds_every_module_and_no_test_and_no_cache`
- `test_record_names_every_file_with_its_true_hash`
- `test_metadata_names_the_five_pins_exactly_as_pyproject_does`
- `test_a_folder_without_the_package_or_without_the_template_or_whose_template_lacks_the_placeholder_is_unusable`
- `test_the_template_names_no_upstream_version` (the existing guard walks the folder)

- [ ] Tests seen to fail; built; `make -C delivery test` passes; committed

### T4.5 The front server serves `connector.py` and the wheel (after T4.4)

**Files**
- Create: `front/src/penguin_front/connector_files.py`
- Modify: `front/src/penguin_front/app.py` (registered only with a relay; packed once in
  `create_app`), `settings.py` (`PENGUIN_CONNECTOR_DIR`, default `CHECKOUT / "delivery" /
  "connector"`), `errors.py` if a new start failure needs its line.
- Test: `front/tests/test_connector_files.py` (new), `front/tests/test_identity.py:135-152`
  (`NO_SIGN_IN`), `front/tests/test_rules.py:112-116`.

**Interfaces (produces):** `GET` and `HEAD` `/connector.py` and `/connector/<WHEEL_NAME>`.

**Rules.** The address written into the file is `settings.base_url`, never anything of the
request. It is checked again against the strict form (scheme `http` or `https`, a host of
letters, digits, dots, hyphens or a bracketed IPv6 literal, an optional port; no path;
nothing else) and written with `json.dumps`.

The front server knows its address twice: where it listens, and `PENGUIN_BASE_URL`, whose
default is `http://127.0.0.1:8600` whatever the port. A `connector.py` that names that
default, run on another computer, would fetch its code from that computer itself. So:
`Settings` gains `base_url_was_set: bool`; `/connector.py` answers the file only when
`PENGUIN_BASE_URL` was set, and only when the request's `Host` header equals the
setting's host and port (the scheme's own port counting as given; the header is compared
and never written). Otherwise it answers `409` with a plain-text sentence: "This
PenguinSlicer has not been told its own address, so it cannot hand out the printer
connector. Set PENGUIN_BASE_URL to the address this page was opened at and start it
again." The front server says the same in one line at its start when a relay runs and
the setting was not set. The wheel's route needs no such check: it holds no address. Both answers carry `Cache-Control: no-store`,
`X-Content-Type-Options: nosniff`; `connector.py` carries `Content-Disposition: attachment;
filename="connector.py"` and `text/x-python; charset=utf-8`; the wheel
`application/octet-stream`. A folder that cannot be packed stops the start, as an unusable
page folder does. No limit is put on these requests (an 80 kB answer from memory).

**Tests first**
- `test_connector_py_is_served_without_a_cookie_and_names_the_settings_address`
- `test_the_address_is_never_taken_from_the_request`: a `Host` header of
  `evil"; import os #` leaves the file's bytes unchanged
- `test_connector_py_is_not_served_when_the_address_was_not_set` (the sentence names the
  setting; the start line is written)
- `test_a_request_at_another_address_is_refused_with_the_settings_name` (the setting names
  one host, the request's `Host` another; and `example.org` against `example.org:443`
  under `https` is the same address)
- `test_a_base_url_that_fails_the_strict_form_stops_the_start` (one with a path among
  them)
- `test_the_served_file_parses_as_python_and_its_metadata_block_names_the_wheels_route`
  (`ast.parse`, and PEP 723's own regular expression)
- `test_the_wheel_is_the_packing_of_the_folder_at_start_and_does_not_change_while_running`
- `test_after_a_start_with_the_folder_changed_the_wheel_has_changed`
- `test_head_is_answered`, `test_the_headers`, `test_neither_is_offered_without_a_relay`
- `test_a_folder_that_cannot_be_packed_stops_the_start_with_its_line`
- `test_no_other_path_under_connector_is_served` (`/connector/../settings.py`,
  `/connector/other.whl`)

- [x] Tests seen to fail; built; `make -C front test`, `make -C front coverage` pass;
      committed

### T4.6 `connector.py` (after T4.3's interface)

**Files**
- Create: `delivery/connector/connector.py` (the template; standard library only)
- Test: `delivery/connector/tests/test_connector_file.py` (new): the template is loaded
  with the placeholder filled, and its one function is called with the child process, the
  clock and the import injected.

**The file.** A shebang `#!/usr/bin/env -S uv run --quiet --script`; a PEP 723 block with
`requires-python = ">=3.11,<3.15"`, one dependency,
`penguin-delivery-connector @ __PENGUINSLICER_ADDRESS__/connector/<WHEEL_NAME>`, and
`[tool.uv]` with `required-version = ">=0.8.14"` (the only version this file's behaviour
was seen at: `uv sync --script`, a script's environment kept by the file's path,
`UV_HTTP_TIMEOUT` and `UV_HTTP_RETRIES`; an older `uv` then stops with its own sentence
naming the version, for `uv run --script` and for `uv sync --script` alike); then
`main(run_child=subprocess.run, importer=importlib.import_module, wall=time.time,
out=sys.stderr) -> int`, which:
1. takes its folder from `os.path.abspath(__file__)` and the settings folder
   `printer-connector` beside it;
2. runs `[os.environ.get("UV") or "uv", "sync", "--quiet", "--script", <itself>,
   "--reinstall-package", "penguin-delivery-connector"]` with `UV_HTTP_TIMEOUT=10` and
   `UV_HTTP_RETRIES=1` in the child's environment, output captured, never piped to the
   screen;
3. on a failure, a missing `uv` or Ctrl-C during the fetch, writes one dated line, "Could
   not fetch the printer connector's latest code; running the copy on this computer.",
   and goes on (Ctrl-C ends with status 130 and no traceback). The line names no culprit:
   the fetch asks PenguinSlicer for the wheel and the public package index for the
   wheel's five pins, and either may be the one that did not answer. The last five lines
   of `uv`'s captured error, at most 2,000 characters, are kept as `fetch_error`;
4. imports `penguin_delivery_connector.entry` and returns `run(address=, script=, home=,
   fetched=, fetch_error=, argv=sys.argv[1:])`.
It does nothing else, and it does the same for every command: no command's name is in it.
Every line of it is frozen in each copy downloaded.

**Tests first**
- `test_a_fetch_that_succeeds_calls_the_entry_with_fetched_true_and_says_nothing`
- `test_a_fetch_that_fails_says_one_dated_line_and_calls_the_entry_with_fetched_false_and_the_last_lines_of_the_error`
- `test_the_fallback_line_names_neither_penguinslicer_nor_the_package_index`
- `test_the_metadata_block_names_the_lowest_uv` (read with PEP 723's own regular
  expression and `tomllib`)
- `test_the_fetch_is_asked_with_reinstall_and_the_short_waits`
- `test_the_commands_own_exit_status_is_returned_and_the_fetch_is_not_tried_twice`
- `test_the_settings_folder_is_beside_the_file_whatever_the_working_folder`
- `test_ctrl_c_during_the_fetch_is_no_traceback`
- `test_the_file_holds_none_of_the_old_words_and_states_no_pins_version`

**Why this could not be the relay's:** it is the one piece that must exist on the user's
computer before any of the connector does. It is kept to fetching and handing over because
it can never be changed from the server.

- [ ] Tests seen to fail; built; `make -C delivery test` passes; committed

### T4.7 An offer every six seconds, with no option (after T4.3)

**Files:** `run_loop.py:61` (`EXCHANGE_INTERVAL = 6.0`), `__main__.py` (608-616, 652-655:
`--pairing-offer-seconds` and `_offer_seconds` removed), `together/joined/printer.py`
(40-44, 138-163: no option for the offers; T4.1 already took `--dev` out), `together/tests/test_printer.py:745-768` (the
connector is held with `hold_up()` across the restart, the code typed while it is held is
refused, then `let_go()` and the offer waited for). Tests:
`test_connector_run_loop.py:87-125`, `test_connector_cli.py:440-455`.

**Tests first:** `test_an_unpaired_connector_offers_every_six_seconds`;
`test_a_429_offer_waits_its_retry_after`; `test_run_takes_no_option_for_the_offers_rhythm`;
`test_the_connector_syncs_within_a_second_of_collecting_its_token`.

**Why this could not be the relay's:** the connector calls out; only it sets its rhythm.
Holding offers in the relay was decided against by the owner.

- [ ] Tests seen to fail; built; `make -C delivery test` passes; committed

### T4.8 The page asks every second after a pairing (parallel)

**Files:** `wizard/src/page-constants.js` (`PAIRED_POLL_S = 1`, `PAIRED_POLL_FOR_S = 30`),
`wizard/src/printer.js` (`createPrinterStatus` gains `quickly()`), `wizard/src/pairing.js`
(called at the `201` branch, lines 107-111, and at the two lost-answer recoveries, 117 and
129). Test: `wizard/tests/printer-status.test.js`, `pairing.test.js`,
`wizard/tests_browser/test_printer_icon.py`.

**Tests first** (fake clock)
- `after a right code the page asks every second until the state is no longer not_heard_from, then every ten`
- `it stops after thirty seconds with the grey dot still showing`
- `a change of group ends it`; `the lost-answer recovery starts it too`
- `an unpairing and a refused code never start it`
- `a 429 while asking quickly is waited out with nothing shown`

- [x] Tests seen to fail; built; `make -C wizard test`, `make -C wizard test-browser` pass;
      committed

### T4.9 With the real `uv`: fetched, changed, and with the server not answering (after T4.6)

**Files**
- Create: `delivery/connector/tests/uv/test_connector_file_with_uv.py` (marker `uv`, never
  in the fast suite), `delivery/connector/tests/uv/toy/` (a package whose `entry.run`
  prints a mark, with one dependency, `toydep==1.0`, a second toy package), and
  `delivery/connector/tests/uv/index/` (a folder the test fills with `toydep`'s wheel and
  gives `uv` as its only place to find packages, standing for the public package index)
- Modify: `delivery/Makefile` (target `test-uv`), `delivery/pyproject.toml` (the marker)

**The test** serves the toy's wheel and the filled template from a loopback server on a
port the system picks, with `UV_CACHE_DIR` in the test's folder, `UV_PYTHON` the test's own
interpreter and `UV_PYTHON_DOWNLOADS=never`, so nothing but loopback is reached.
- `test_the_file_fetched_and_run_prints_the_first_mark`
- `test_started_again_with_the_code_changed_it_prints_the_new_mark`
- `test_started_with_the_server_stopped_it_says_the_fallback_line_and_prints_the_last_mark`
- `test_started_with_the_server_answering_and_the_packages_folder_gone_it_says_the_fallback_line_and_the_entry_is_given_the_reason`
  (the case of a network that blocks the package index: the toy's mark shows
  `fetched=False` and a `fetch_error` that is not empty)
- `test_a_new_wheel_that_adds_a_dependency_is_picked_up`
- `test_a_file_that_asks_for_a_later_uv_than_the_one_installed_stops_with_uvs_own_sentence`
  (the template filled with `required-version = ">=99"`)
- `test_uv_run_connector_py_and_dot_slash_connector_py_both_work` (the second after
  `chmod +x`, skipped on Windows)
- `test_a_folder_with_a_space_and_another_projects_pyproject_changes_nothing` (Review
  Focus 4)

- [ ] `make -C delivery test-uv` passes; its first run's time and `uv --version` go into
      the build record, with the note that a later `uv` may keep a script's environment
      differently and that this target, run with whatever `uv` is installed, is the only
      check of it; committed

### T4.10 Joined: the real connector from the real front server (after T4.5, T4.9)

**Files:** create `together/tests/test_connector_file.py` (marker `connector_file`);
`together/Makefile` (target `test-connector-file`, outside `test`: it needs the public
package index for the five pins); `together/joined/printer.py` (a `FetchedConnector` that
downloads `/connector.py` from the running front server and starts it with `uv run`);
`together/joined/servers.py` (10, 133-140, 280-284: `FrontServer` gains
`with_its_address=True`, which gives the process `PENGUIN_BASE_URL`. The joined front
server listens on a port the system picks, so the address is not known before it
starts: it is started once, its port read, stopped, and started again on that port with
the setting; a start that finds the port taken begins again from the first step).

- `test_connector_py_is_refused_by_a_front_server_that_was_not_told_its_address` (the
  joined front server as every other joined test starts it)

- `test_connector_py_is_downloaded_without_sign_in_and_pairs_and_prints`
- `test_after_the_front_server_restarts_from_changed_code_the_next_start_runs_it` (the
  connector folder is a scratch copy with one changed screen line)
- `test_with_the_front_server_stopped_the_connector_starts_from_its_copy_and_says_so`

- [ ] `make -C together test-connector-file` passes; whether it ran with the index reached
      or from `uv`'s cache goes into the build record; committed

### T4.11 Documents and the page "How to pair a printer" (last)

- `docs/guides/how-to-pair-a-printer.md` (what it gains beyond the new words and commands
  is the plan's decision 97): the new words; `uv` from its maker, one line for
  each system, and that it must be version 0.8.14 or later (with the one command that
  brings an installed `uv` up to date); that a start brings the printer connector up to
  date only when both PenguinSlicer's address and the public package index can be
  reached, and otherwise says one line and runs the copy on that computer; download `connector.py` from "PenguinSlicer's address followed by
  `/connector.py`" (for macOS and Linux one line that downloads it and sets the execute
  bit); `./connector.py pair`, `run`, `status` and `uv run connector.py …` on Windows; no
  address typed, no `--dev`; bringing it up to date is stopping and starting it; where to
  put the file (not a folder that is synced to a cloud: the settings folder holds the
  access code); where the H2S shows each value (the record's "Other things found"). Only
  what the build makes untrue changes besides. It must not say "server"
  (`wizard/tests/sending.test.js:120`). The heading "When the printer connector is out of
  date" changes `UPDATE_GUIDE` (`wizard/src/printer-model.js:20`) and
  `printer-status.test.js:330-340`; `sending.test.js:94-121` follows the new headings and
  commands.
- `delivery/README.md` ("What the administrator does, once", "How a group and a connector
  are paired", "Windows"), `delivery/README-details.md` ("Running the connector", "Try it on
  one machine", "Pairing", the settings table, the sentence on room for unpaired connectors
  behind one address: at six seconds one unpaired connector uses the whole limit).
- `front/README.md` and `front/README-details.md`: "Which requests need a signed-in user",
  "Security" (the front server now serves code that runs on users' computers; it comes only
  from the checkout at start; and, in these words or plainer: "Over a plain address,
  one that begins `http://`, the printer connector's code is fetched unencrypted, so
  whoever can see the connection can change the code the printer connector runs at its
  next start. A plain address is for a network trusted end to end, such as a tailnet."),
  "The printer on one machine" with a part "A connector on another computer" (the front
  server listening on an address that computer reaches, `PENGUIN_BASE_URL` set to it, and
  that the printer connector is not handed out until it is set; the same sentence on a
  plain address; the development identity's warning; plain `http://` over Tailscale; that
  the connector follows no redirect; no Mac-only tool in any command), hosted packaging
  (the image holds `delivery/connector/`; phase 3 builds it), "By phase".
- The pull request's description puts the plan's section "What the owner is shown before
  the build goes on" in front of the owner: the code in clear over a plain address, the
  package index and the lowest `uv`, and that `PENGUIN_BASE_URL` must be set.
- `wizard/README.md`, `wizard/README-details.md`: pairing's waits ("a few seconds"), the
  Constants table.
- `CLAUDE.md`: the gotcha on pairing across real processes (six seconds; the page asks each
  second); the `delivery/` and `together/` rows (targets `test-uv`, `test-connector-file`;
  no `connector-tarball`).
- Contracts: the rows built here move out of "To be built".
- The spec's "What this changes": "How the connector is installed", "The front server",
  "The connector's offer of its pairing code", "The page after a pairing", and of "The pair
  and status commands" the address and `--dev`.

- [ ] Every fast suite, `test-sim`, `test-together`, `test-uv` and the joined suite pass

---

## PR-5: the connection check

Builds [The connection check](../../specs/2026-12-03-printer-after-first-prints-design.md#the-connection-check);
record items 1 and 5. The macOS row is seen; the Windows row is not known and stays empty.

**Order.** T5.1, T5.2, T5.3 in parallel; T5.4 after T5.2; T5.5 after T5.3 and T5.4; T5.6,
T5.7 last.

### T5.1 The simulated printer can fail each step on purpose (parallel)

**Files:** `delivery/simulator/printer.py` (`_serve_mqtt` 352-408 keeps each connection's
topics and `publish` sends only to a connection subscribed to `device/<serial>/report`;
scenario keys `listen`: `both`, `status_only`, `files_only`; `tls`: `fail` beside `1.2` and
`1.3`; `file_login`: `refuse`; the default serial becomes `0930SIM00000001`),
`delivery/simulator/scenarios/` (one small scenario for each), its README. Test:
`delivery/simulator/tests/test_simulated_printer.py`.

**Tests first:** `test_a_connector_subscribed_under_another_serial_hears_nothing`;
`test_one_port_only_listens`; `test_a_failed_handshake_is_a_tls_failure_to_the_client`;
`test_the_file_port_refuses_a_login_the_status_port_takes`.

- [x] Tests seen to fail; built; `make -C delivery test-sim` passes; committed

### T5.2 One question for every system: is something on this computer in the way? (parallel)

**Files:** create `delivery/connector/penguin_delivery_connector/system_check.py`; test
`delivery/connector/tests/test_connector_system_check.py`.

**Interfaces (produces)**
- `in_the_way(platform: str, failure: OSError | None, host: str, port: int, run_tool) ->
  Finding | None`; `Finding(system: str, sentence: str)`.
- A table keyed by the system: `darwin` (evidence: the failure is "no route", compared by
  `errno` names and never by a number, and `/usr/bin/nc -z -G 3 <host> <port>` opens the
  port; the sentence is the spec's macOS row), `win32` (no evidence known: always `None`),
  `linux` (always `None`). Adding a system is adding a row.

**Tests first:** the four macOS cases (no route or another failure, the tool opens the port
or does not: only the first of the four is a finding); Windows and Linux find nothing
whatever the failure; a tool that is missing or hangs past its limit finds nothing; no
sentence names a kind of network.

**Why this could not be the relay's:** only the connector's computer can tell what its own
system refuses.

- [ ] Tests seen to fail; built; `make -C delivery test` passes; committed

### T5.3 The relay keeps the connection check's reports (parallel)

**Files:** `delivery/relay/penguin_delivery_relay/telemetry.py` (`EVENTS`:
`connection_checked`, `before_pairing` true), the fixture `events.json`,
`delivery/connector/penguin_delivery_connector/telemetry.py` (`EVENTS`). Tests:
`test_relay_telemetry.py`, `test_connector_telemetry.py:123`.

**Why this could not be the relay's:** the relay's table is changed here too; the
connector's own table of events must list what the connector sends, and a test holds the
two tables to one fixture.

- [ ] `test_a_connection_checked_report_without_a_token_is_kept` seen to fail; built;
      `make -C delivery test` passes; committed

### T5.4 The six steps (after T5.2)

**Files:** create `delivery/connector/penguin_delivery_connector/connection_check.py`;
modify `test_connector_package.py:117-135` (`paho` joins the allowed imports); tests
`delivery/connector/tests/test_connector_connection_check.py`,
`tests/upstream/test_upstream_printer_library.py` (pins: user `bblp`, the topic's form, the
two ports).

**Interfaces (produces)**
- `check(address, serial, access_code, ports, *, connect, tls, mqtt, ftps, system, clock,
  first_message_wait_s) -> list[Step]`; `Step(name, outcome, reason, took_ms)`; stops at the
  first failure and marks the rest `not_reached`.
- `sentence(step: Step, finding: Finding | None, commands) -> tuple[str, str]`: the code
  and the sentence of the spec's table for that step.
- Steps in order: `ports` (both opened, each with a 5 s limit), `system` (asked only when
  `ports` failed), `tls`, `login`, `first_message` (subscribe under the serial, ask for a
  whole report), `file_port` (the secure connection and login on the file port, one
  listing).

**Tests first** (every network piece a fake the test orders)
- one test for each step failing first, asserting its code and that later steps are
  `not_reached`
- `test_a_failure_to_reach_with_something_in_the_way_says_the_systems_sentence_not_the_networks`
- `test_a_timeout_never_blames_the_system` (the Tailscale case)
- `test_no_steps_failure_is_reported_under_anothers_words` (each code's sentence is
  distinct, and each holds the words of its row)
- `test_all_six_ok`

**Why this could not be the relay's:** the relay cannot reach the printer.

- [ ] Tests seen to fail; built; `make -C delivery test`, `test-upstream` pass; committed

### T5.5 `pair` and `status` run it and tell the server (after T5.3, T5.4)

**Files:** `__main__.py` (`cmd_pair` 140-272: the paragraph at 209-226 gives way to the
check; `_choose_printer` 91-124; `cmd_status` 481-557 runs it always; both build a
`Telemetry` without a token and flush before they end). Tests: `test_connector_cli.py`
(257-264, 317-336, 344-358, 818-833).

**Rules.** `pair` runs the check when the printer does not answer; `status` always. When
`pair` hears no printer announce itself it asks for the address, and runs the check on that
address before any other question; if the check finds something on this computer in the
way, that sentence comes first. Reports go without the token even when the connector is
paired, so that a `status` beside a running `run` does not replace the relay's telemetry
key for that connector.

**Tests first**
- `test_pair_says_the_first_failing_steps_sentence` (one for each step, on the screen)
- `test_status_runs_every_step_and_says_all_six_passed`
- `test_each_steps_outcome_is_a_report_from_pair_without_a_token`
- `test_status_beside_a_paired_run_sends_its_reports_unproven`
- `test_pair_never_says_the_old_paragraph_or_names_a_kind_of_network`

**Why this could not be the relay's:** as T5.4.

- [ ] Tests seen to fail; built; `make -C delivery test` passes; committed

### T5.6 Against the simulated printer, and joined (after T5.1, T5.5)

- `delivery/simulator/tests/test_simulated_connection_check.py` (new, marker `simulator`):
  each of `ports` (one port), `tls`, `login`, `first_message` (a wrong serial; and a
  printer that takes the login and sends nothing), `file_port` fails on purpose and the
  screen shows that step's sentence.
- `together/tests/test_printer.py`: `test_a_pair_that_fails_at_the_login_is_read_from_the_log_folder`.

- [ ] `make -C delivery test-sim` and `make -C together test` pass; committed

### T5.7 Documents

`delivery/README.md` ("What the administrator does, once", "Connector telemetry"),
`delivery/README-details.md` (the codes' table at about 1242-1295, "Supportable from the
server", "To be built"), the page "How to pair a printer" (the one answer to every failure
gives way to "the printer connector says what it found"), the contract's rows out of "To be
built", the spec's row "The pair and status commands" (complete with PR-4). The Windows
row of the table in `README-details.md` says "not known; filled in from the first run on
Windows".

---

## PR-6: what the printer connector shows while it runs

Builds [What the printer connector shows while it runs](../../specs/2026-12-03-printer-after-first-prints-design.md#what-the-printer-connector-shows-while-it-runs);
record item 14.

**Order.** T6.1, then T6.2a, T6.2b, T6.2c in that order (all in `run_loop.py`), each with
its own reviewer, then T6.3 and T6.4 in parallel, then T6.5, T6.6.

### T6.1 One function for everything the connector says

**Files:** create `delivery/connector/penguin_delivery_connector/telling.py`; modify
`telemetry.py` and the relay's `telemetry.py` (`EVENTS` gains `note`: `kind`, a word, and
cleaned fields) and the fixture `events.json`; tests
`delivery/connector/tests/test_connector_telling.py`, `test_relay_telemetry.py`.

**Interfaces (produces)**
- `Telling(screen, log_file, telemetry, wall)`
  - `.say(text: str) -> None`: a dated line on the screen and in the log file
  - `.note(kind: str, text: str, **fields) -> None`: a dated line in the log file, and a
    telemetry report: the event `kind` with `fields` when `kind` is in `EVENTS`, else the
    event `note` with `kind` and the fields. The line's text never travels. So everything
    the log file holds can be read from the server, as the spec asks.
  - `.lasting(key: str, began: str, ended: Callable[[float], str])`: returns an object
    whose `.begin()` says one line the first time and whose `.end()` says one line with the
    time it lasted, however many times `begin` was called between
- The date's form on the screen: `2026-12-04 20:51:07`, that computer's clock.

**Tests first:** each line dated from the injected clock; `lasting` says one line at the
start and one at the end of 1, 2 and 500 tries; `ended` words "after 12 minutes" and "after
40 seconds"; a `note` whose kind is not an event reaches the log file and goes to the
server as the event `note`; `test_every_note_of_the_log_file_reaches_telemetry` (a scan,
hooked where the words guard is hooked, over every `note` the whole suite makes: each
made a telemetry report).

**Why this could not be the relay's:** it is the connector's own screen.

- [ ] Tests seen to fail; built; committed

### T6.2 The run loop says only what the person needs (after T6.1), in three tasks

`run_loop.py` is 1,855 lines with about forty places that say something. Moving them is
three reviewed changes, by area, in this order. Each moves only the lines of its area;
until T6.2c is done, a line not yet moved goes on as today.

- **T6.2a Starting, pairing and stopping.** `__main__.py` (`cmd_run` builds the `Telling`;
  the start line), `run_loop.py` 423-526 and 820-911, `printer.py:538-539` (the library's
  warnings go to `note`). Tests: `test_connector_pairing.py`,
  `test_connector_run_loop.py:212`.
- **T6.2b The sync, and the two silences.** `run_loop.py` 581-789, `telemetry.py`
  (`PrinterWatch`'s lines 637-668, `RelayWatch` 568-592 gain the `lasting` hook). Tests:
  `test_connector_run_loop.py` (487-535 and every `self.lines(...)`),
  `test_connector_review_fixes.py:179-236`.
- **T6.2c A delivery job's steps.** `run_loop.py` 942-1246 and 1309-1725. Tests:
  `test_connector_job_flow.py`, `test_connector_start_record.py`. The scans over the
  whole suite (the first two tests below) are added here, when no line is left unmoved.

**The screen's lines, all of them** (each through `say` or `lasting`):
started, with the PenguinSlicer address and the printer's name; the pairing code while one
waits; paired; unpaired in PenguinSlicer; "PenguinSlicer has not answered since 8:51 pm" and
"PenguinSlicer is answering again, after 12 minutes"; "The printer has not answered since …"
and its end; a print arrived; "The print could not be sent to the printer." with the
connector's own few words for the step that failed (the file could not be fetched; the
printer did not take the file; the printer was busy; the filament source was empty), for a
delivery job that ends before it prints; stopping. Every other line of today goes to
`note`. The idle line "nothing sent to print" goes to `note` only.

**Tests first**
- `test_a_silence_of_the_server_is_one_line_at_its_start_and_one_at_its_end_however_many_tries`
- `test_no_screen_line_holds_a_route_a_delivery_jobs_id_or_a_files_name` (a scan over every
  screen line the whole suite produces, hooked where the words guard is hooked)
- `test_every_screen_line_begins_with_a_date_and_a_time`
- `test_while_its_own_print_goes_no_line_says_nothing_was_sent`
- `test_a_delivery_job_that_ends_before_it_prints_says_one_line_with_the_step_that_failed`
  (one case for each of the four)
- `test_each_try_and_each_step_of_a_delivery_job_is_in_the_log_file`
- `test_a_traceback_goes_to_the_log_file_only`

**Why this could not be the relay's:** as T6.1.

**Must not touch:** when anything is sent or done; only where each line goes.

- [ ] For each of T6.2a, T6.2b, T6.2c: its tests seen to fail; built; `make -C delivery
      test`, `test-together` pass; committed; checked by its own reviewer

### T6.3 A print started, and how it ended (parallel with T6.4)

**Files:** create `delivery/connector/penguin_delivery_connector/print_sighting.py`; modify
`run_loop.py` (the main loop hands every snapshot to it); tests
`delivery/connector/tests/test_connector_print_sighting.py`.

**Interfaces (produces)**
- `PrintSighting(telling, clock)`; `.sees(snapshot: dict, whole: bool, fresh: bool) -> None`;
  `.current -> Watch | None`; `Watch(name: str, began: float, ours: bool)`. The class is
  named apart from the existing `PrinterWatch` (`telemetry.py:595`), which watches for the
  printer's silence and is a different thing one letter away.
  A watch begins when a whole, fresh snapshot shows a print going or waiting and none was
  watched or the name changed; it breaks on a snapshot not whole or not fresh, a
  reconnection, a state neither going nor waiting, or another name. PR-11 gives each watch
  its id.
- Screen lines for a print this connector sent: "The print started." and one of "The print
  finished.", "The print ended at the printer.", "The printer connector lost sight of the
  print." The connector knows only the class of the ending; the relay's sentence is not
  available to it.

**Tests first:** a print of ours shown, then finished, is two lines; a print not ours is no
line; a break while going says "lost sight" once; the same name seen again after an end is
a new watch.

**Why this could not be the relay's:** the screen's line must be said while the server
cannot be reached, and the print stop's rule (PR-11) needs the same watch on the
connector's side.

- [ ] Tests seen to fail; built; `make -C delivery test` passes; committed

### T6.4 The guards read both writers (parallel with T6.3)

**Files:** `delivery/tests/secret_guard.py:164-201` (hooks `Telling`, screen and log file,
in place of `RunLoop.log`), `delivery/conftest.py:117-120`, `delivery/tests/test_words.py`,
`delivery/tests/wall_clock.py:314-337` (the screen's date is formatted from the injected
clock, so no new stamp is listed).

- [ ] `test_a_secret_in_a_log_file_line_fails_the_test_that_wrote_it` and
      `test_an_old_word_on_the_screen_fails_the_test_that_wrote_it` seen to fail; built;
      `make -C delivery test` passes; committed

### T6.5 The joined suite waits on the log file and the log folder (after T6.2)

**Files:** `together/joined/printer.py` (`Connector.wait_for_logged(pattern)` reads the
connector's log file; `Connector.screen()` the process's output),
`together/tests/test_printer.py` (242, 308, 506, 651, 779), `test_browser_printer.py:327`,
`together/joined/wizard_printer.py:83`.

**Tests first:** `test_across_a_restart_of_the_front_server_the_screen_has_one_line_for_the_silence_and_one_for_its_end`;
`test_every_line_of_a_real_runs_screen_is_dated_and_holds_no_route_id_or_file_name`.

- [ ] `make -C together test` passes; committed

### T6.6 Documents

`delivery/README.md` ("What the connector keeps on its computer", "The log, and connector
telemetry"), `delivery/README-details.md` ("The connector's side of a delivery job",
"Supportable from the server", "The words", "To be built"), `together/README.md`, the
spec's row "The connector's screen while it runs".

---

## PR-7: from the log to a test

Builds "From the log to a test" of
[The printer's messages, kept](../../specs/2026-12-03-printer-after-first-prints-design.md#the-printers-messages-kept).
It comes here so that every pull request after it can replace an invented scenario by one
cut from the H2S's messages.

**Order.** T7.1 and T7.2 in parallel; T7.3 last.

### T7.1 Scenarios made of whole messages (parallel)

**Files:** `delivery/simulator/printer.py` (`load_scenario`, play), `__main__.py`
(`--as-recorded` uses each message's `after_s`), `scenarios/README.md`; test
`delivery/simulator/tests/test_simulated_printer.py:875-879` and new tests.

**The form.** Beside today's `idle` and `print`: `source` (`invented` or `from the log`),
`messages_before_start` and `messages_after_start`, each a list of `{"after_s": number,
"message": {…}}`, played through `publish_message`, the first list at start or on `step()`
before a start, the second one per `step()` after a start. `{serial}`, `{subtask}`,
`{file}`, `{other}` are filled; a literal brace in a value is doubled in the file.

**Tests first:** `test_a_scenario_of_whole_messages_plays_them_in_order_as_written`;
`test_a_value_with_a_brace_survives`; `test_every_scenario_says_whether_it_is_invented_or_from_the_log`.

- [x] Tests seen to fail; built; `make -C delivery test-sim` passes; committed

### T7.2 The command that cuts a stretch of the log into a scenario (parallel)

**Files:** `delivery/scripts/printer_messages.py` (a third command), `delivery/Makefile`
(`scenario-from-log`); test `delivery/tests/test_printer_messages_tool.py`.

**Interface:** `make -C delivery scenario-from-log LOG=<folder> CONNECTOR=<id> FROM=<time>
TO=<time> OUT=<file> [SETTINGS=<the connector's settings folder>]`. The access code is
read as `printer-messages-secret` reads it (T3.13): from the environment variable
`PENGUIN_PRINTER_ACCESS_CODE`, or else from the connector's own settings file; no file is
made to hold it.

**Rules.** It takes that connector's printer messages in the stretch, in order; splits them
at the connector's `start_sent` report when the stretch holds one; replaces the printer's
serial number wherever it stands as a value by `{serial}`, each unit's serial (`sn`) and
each spool's `tag_uid` and `tray_uuid` by a fixed made-up value, the uploaded file's name
by `{subtask}` and `{file}`, any other print's name by `{other}`, and any IPv4 address by
`192.0.2.1`; doubles literal braces; fails, naming the field and never the code, if the
access code occurs anywhere (a `raw_base64` payload decoded first); prints first of all
each message of the stretch marked `access_code_found`, with its key path; writes `source: from the log` and prints, for the owner to
read first, every key path whose value it replaced and every text value it left as it was.

**Tests first:** on a fixture log folder: the serial is nowhere in the output; the split is
at `start_sent`; a stretch with no start is all `messages_before_start`; the access code
anywhere fails it; an address is replaced; the output loads and plays in the simulator.

- [x] Tests seen to fail; built; `make -C delivery test` passes; committed

### T7.3 Documents

`delivery/simulator/scenarios/README.md` ("Replacing an invented sequence with one from the
log"), `delivery/README-details.md`, `CLAUDE.md` (the gotcha names the command and that an
agent who did not cut the scenario reads its output and the scenario before it is
committed, the owner not a step), the `delivery/` row's targets.
