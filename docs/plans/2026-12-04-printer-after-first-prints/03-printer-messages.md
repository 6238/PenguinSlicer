# PR-3: printer messages in telemetry

Part of [the plan](../2026-12-04-printer-after-first-prints-plan.md). Builds
[The printer's messages, kept](../../specs/2026-12-03-printer-after-first-prints-design.md#the-printers-messages-kept),
the abilities of
[Old and new together](../../specs/2026-12-03-printer-after-first-prints-design.md#old-and-new-together)
as far as the first ability, and the log file of
[What the printer connector shows while it runs](../../specs/2026-12-03-printer-after-first-prints-design.md#what-the-printer-connector-shows-while-it-runs).
Record items: 10 (the log holds the printer's codes, because it holds every message) and
the part of 14 that is the log file.

**What it must be at its end:** deployable alone. The owner starts a connector of this
pull request paired with the H2S, installed as today, and the front server's log folder
fills with the H2S's printer messages. Everything after is checked against them.

**The wire is fixed before this is built.** How printer messages travel (their own list,
their own `seq`, their own acknowledgement) is in the contract from T2.6, and is the
plan's decisions 81 to 85. Printer messages are not telemetry reports and never take a
telemetry report's number `n`.

**Order.** T3.1 and T3.2 in parallel; T3.3 after both. Then two strands in parallel:
the relay strand T3.4 then T3.5; the connector strand T3.6, T3.7, T3.8, T3.9 in that order
(T3.7 needs T3.4's fixture). Beside both: T3.10 then T3.11 (the front server's log; T3.10
after T3.5, which touches `relaying.py`), T3.12 (the simulator, after T3.8), T3.13 (the
reading tool). T3.14 and T3.15 last.

---

### T3.1 Abilities, the relay's side (parallel with T3.2)

**Files**
- Create: `delivery/relay/penguin_delivery_relay/abilities.py`
- Modify: `connector_app.py` (read the header on every route, write it on every answer;
  remove `padded`, `outdated_refused` and the `403 outdated` answer at lines 73-88, 133,
  201), `contract.py` (remove `current_connector_version` at 130 and
  `oldest_connector_version` at 137), `service.py` (`_Heard` keeps `abilities`; `heard`
  at 1925-1933 takes them; `_outdated` at 1215-1218 becomes "the relay lists an ability
  the connector does not"; `version` stays on lines and in the printer object, deciding
  nothing).
- Test: `delivery/relay/tests/test_relay_abilities.py` (new);
  `test_relay_versions.py` (the tests at 43-114 of the oldest-version refusal are removed;
  33 and 119 change), `test_relay_service.py:1056`, `test_relay_telemetry.py:325`.

**Interfaces (produces)**
- `abilities.HEADER = "X-PenguinSlicer-Abilities"`
- `abilities.RELAYS: tuple[str, ...] = ("printer_messages",)` (each later pull request adds
  its name here)
- `abilities.parse(header: str | None) -> frozenset[str]` (unknown names dropped, at most
  512 characters read)
- `abilities.write(names) -> str` (alphabetical, joined by commas)
- `Relay.connector_can(connector_id: str, ability: str) -> bool` (false when the connector
  has not been heard from since the relay started)

**Tests first**
- `test_every_answer_of_every_connector_route_lists_the_relays_abilities`
- `test_a_connector_that_sends_no_header_has_no_abilities`
- `test_a_name_the_relay_does_not_know_is_ignored_and_a_long_header_is_cut`
- `test_the_printer_object_says_outdated_when_the_connector_lacks_an_ability_the_relay_lists`
  and `..._not_outdated_when_it_lists_them_all`
- `test_no_version_is_refused`: a request with `User-Agent: penguinslicer-connector/0.0.1`
  is answered as any other.
- `test_after_a_restart_of_the_relay_a_connector_is_not_called_outdated_before_it_is_heard`

**Must not touch:** `telemetry.py` (T3.4); the connector.

- [ ] Tests written and seen to fail
- [ ] Built; `make -C delivery test` passes; committed

---

### T3.2 Abilities, the connector's side (parallel with T3.1)

**Files**
- Create: `delivery/connector/penguin_delivery_connector/abilities.py`
- Modify: `relay_client.py` (the header on every request, lines 122-126; the answer's header
  read into `RelayClient.relays_abilities`; `Outdated` at 55-66 and its handling in
  `run_loop.py:659-661, 801-803` removed); `__init__.py` (the comment on `VERSION`, which
  names the removed `RelaySettings.current_connector_version`, rewritten: "the connector's
  version, sent in its User-Agent and kept for display; it decides nothing (abilities do)").
- Test: `delivery/connector/tests/test_connector_abilities.py` (new);
  `test_connector_versions.py` (the `Outdated` tests removed).

**Interfaces (produces)**
- `abilities.OURS: tuple[str, ...] = ("printer_messages",)`
- `RelayClient.relay_can(ability: str) -> bool` (false until an answer has been read)

**Tests first**
- `test_every_request_carries_the_connectors_abilities` (offer, sync, ack, start gate,
  telemetry, ping, download)
- `test_the_relays_abilities_are_read_from_each_answer_and_replace_the_last`
- `test_a_relay_that_lists_none_is_asked_for_nothing_new`

**Why this could not be the relay's:** each side must say what it can do itself; the relay
cannot know what code a connector started before a deploy is running.

- [ ] Tests written and seen to fail
- [ ] Built; `make -C delivery test` passes; committed

---

### T3.3 Abilities, across the two halves and through the front server (after T3.1, T3.2)

**Files**
- Modify: `delivery/tests/previous_connector.py` (`PreviousVersionClient` becomes
  `NoAbilitiesClient`: a client that sends no header), `test_versions_together.py`
  (renamed `test_abilities_together.py`; the oldest-version test is removed),
  `test_deploys_together.py:293-310`, `test_keys_together.py:61-85`.
- Modify: `front/tests/test_connector_routes.py`: a test that the header passes through
  `connector_routes.routing` in both directions; fix `_to_relay` if it drops it.
- Modify: `contracts/connector-relay.md`: the abilities row moves out of "To be built".

**Tests first**
- `test_a_connector_that_lists_no_abilities_pairs_prints_and_is_called_out_of_date`
- `test_the_abilities_header_reaches_the_relay_and_the_connector_through_the_front_server`

- [ ] Tests written and seen to fail
- [ ] Built; `make -C delivery test`, `make -C delivery test-together` and
      `make -C front test` pass; committed

---

### T3.4 The relay takes printer messages (after T3.3)

**Files**
- Modify: `delivery/relay/penguin_delivery_relay/telemetry.py` (`parse` at 280-294 reads
  the second list; `take` at 440-480 takes it; the mark for each connector and `boot`;
  `EVENTS`; the two body limits; `Intake`'s counts), `connector_app.py` (the body limit
  per route at lines 40, 62, 158-163; the telemetry route at 345-392 reads the token and
  decides the limit before it reads the body), `contract.py:141-155`.
- Modify: `delivery/relay/tests/fixtures/telemetry/events.json` (this task owns the
  fixture; T3.7 reads it).
- Test: `delivery/relay/tests/test_relay_telemetry.py`,
  `test_relay_deliveries.py:1186`.

**Interfaces (produces)**
- `telemetry.MAX_BODY_BYTES = 32_768` stays, for a request with no token that verifies and
  for the `reports` part of any request; `telemetry.MAX_PROVEN_BODY_BYTES = 1_048_576`;
  `telemetry.MAX_PRINTER_MESSAGE_BYTES = 262_144`; `telemetry.MAX_REPORT_BYTES = 2048`
  and `MAX_REPORTS = 50` stay for telemetry reports.
- `connector_app.MAX_REQUEST_BYTES = 65_536` for every route but telemetry.
- `RelaySettings.telemetry_printer_message_day_bytes = 1_073_741_824`, counting printer
  messages only. `telemetry_reports_per_day` (5,000) and every limit without a token are
  unchanged.
- `parse` returns the list `printer_messages` (absent is empty): entries in rising `seq`
  from 1, each with `at`, `bytes` and exactly one of `message` (a JSON object) and
  `raw_base64`. With it not empty, `reports` may be empty.
- `take(..., printer_messages=)` returns both marks; the answer carries
  `accepted_through` as today and `printer_messages_through`. The mark of `seq` is kept
  for each connector and `boot`, where `taken` is kept today.
- Event `printer_messages_dropped` (`count`, `bytes`, `reason`), a telemetry report like
  any other. `printer_message` is not in `EVENTS`: it is not a telemetry report.
- The line the relay writes for each entry taken: `log("connector", "printer_message",
  {"connector": id, "boot", "seq", "connector_time": at, "bytes", "message" or
  "raw_base64", "access_code_found" when set})`.

**Rules.** The telemetry route reads the token first. With a token that verifies, a body
of up to 1,048,576 bytes is read; without one, a body whose stated length is over 32,768
bytes is refused before any of it is read, and a body with no stated length is read to
32,769 bytes at most. Printer messages are taken only from a connector whose token
verifies and that is paired; from any other they are dropped, and the mark still moves so
they are not sent again. An entry at or below the mark is passed over. Entries are taken
whatever the minute's count of telemetry reports says, and a telemetry report that waits
for that limit does not hold them back. Past the day's ceiling entries are dropped, the
mark still moves, and `telemetry_day_full` is written once for that connector and day.
With `RelaySettings.printer_messages` false (T3.5 adds the setting; until then it is
true), entries are dropped and counted in one line a minute, `printer_messages_refused`.

**Tests first**
- `test_a_printer_message_of_262144_bytes_is_taken_whole_and_one_byte_more_is_refused`
- `test_a_printer_message_is_not_cleaned`: a message holding `"0500-8061"` (which
  `PAIRING_CODE_RE` matches) and a 400-character text arrives unchanged in the line.
- `test_printer_messages_count_toward_no_limit_in_a_minute`: 600 in one minute, all taken.
- `test_a_rate_limited_telemetry_report_holds_back_no_printer_message_and_is_taken_later`:
  the 61st telemetry report of a minute waits; the printer messages of the same request
  are taken; the next minute's request carries that telemetry report again and it is
  written once.
- `test_a_request_sent_again_after_a_lost_answer_writes_each_printer_message_once`
- `test_seq_is_kept_apart_for_each_boot`: `seq` 1 of a new `boot` is taken, and the log
  line carries `boot`.
- `test_printer_messages_not_in_rising_seq_are_a_400`
- `test_a_request_with_only_printer_messages_is_taken`
- `test_the_days_ceiling_drops_printer_messages_past_it_and_writes_one_line`: with the
  setting small, entries past it are dropped, `telemetry_day_full` is written once, and
  the next UTC day (fake clock) starts again.
- `test_other_reports_are_kept_after_printer_messages_reach_the_days_ceiling`: an `error`
  telemetry report after the ceiling is written.
- `test_a_printer_message_without_a_token_is_dropped`
- `test_a_body_of_1048576_bytes_with_a_token_that_verifies_is_read_and_one_more_is_refused`
- `test_a_body_over_32768_bytes_without_a_token_that_verifies_is_refused_unread`: with no
  `Authorization`, and with one that does not verify; the body is never parsed (a fake
  stream that fails the test if read past the limit).
- `test_every_other_route_still_refuses_a_body_over_65536_bytes`
- `test_a_message_that_is_not_an_object_is_a_400` (`message` must be a JSON object; other
  payloads travel as `raw_base64`).
- `test_with_the_setting_off_a_printer_message_sent_anyway_is_dropped` (the mark moves;
  one line counts them).

**Must not touch:** how any telemetry report is numbered, limited, cleaned or cut.

- [ ] Tests written and seen to fail
- [ ] Built; `make -C delivery test` passes; committed

---

### T3.5 The relay says at each sync whether to send them (after T3.4)

**Files**
- Modify: `contract.py` (`RelaySettings.printer_messages: bool = True`), `service.py` (the
  sync answer), `front/src/penguin_front/settings.py` (`PENGUIN_PRINTER_MESSAGES`: the
  values `on` and `off`, unset meaning `on`, any other value stopping the start; read by
  its own small reader, since the existing `_flag` reads `1` or unset with unset meaning
  off), `front/src/penguin_front/relaying.py:289` (`make_relay` passes it).
- Test: `delivery/relay/tests/test_relay_abilities.py`, `front/tests/test_relay_start.py:135`,
  `front/tests/test_real_relay.py:177`, `front/tests/test_settings.py`,
  `front/tests/relay_fake.py`.

**Tests first**
- `test_the_sync_answer_says_printer_messages_true_to_a_connector_that_lists_the_ability`
- `test_it_says_nothing_of_them_to_a_connector_that_does_not`
- `test_with_the_setting_off_it_says_false`
- front: `test_the_setting_off_reaches_the_relay`, `test_unset_is_on`,
  `test_a_value_that_is_neither_on_nor_off_stops_the_start` (`1` and `0` among them)

- [ ] Tests written and seen to fail
- [ ] Built; `make -C delivery test`, `make -C front test`, `make -C front coverage` pass;
      committed

---

### T3.6 The connector hears every printer message (connector strand, first)

**Files**
- Modify: `delivery/connector/penguin_delivery_connector/printer.py` (`PrinterLink._listen`,
  lines 735-753).
- Test: `delivery/connector/tests/test_connector_printer.py`,
  `tests/upstream/test_upstream_printer_library.py`, `tests/connector_fakes.py`
  (`FakeBambuPrinter` gains a way to deliver a payload through paho's `on_message`).

**Interfaces (produces)**
- `PrinterLink(..., on_printer_message: Callable[[bytes, float], None] | None = None)`:
  called on paho's thread with the payload as sent and the wall clock's time, for every
  message on the report topic, before the library reads it. It never raises into paho and
  does no I/O.

**How.** At `_listen`, replace the paho client's `on_message` by a function that calls
`on_printer_message` inside a guard and then the library's own `_on_message` it replaced.
The library's hook (`on_message_handler`) misses a payload that is not JSON or not an
object, because the library raises first.

**Tests first**
- `test_every_message_reaches_the_hook_as_sent_before_the_library_reads_it`
- `test_a_message_that_is_not_json_still_reaches_the_hook` and
  `test_a_json_message_that_is_a_list_still_reaches_the_hook` (Review Focus 1)
- `test_a_hook_that_raises_does_not_stop_the_library_hearing_the_message`
- upstream: `test_pahos_on_message_is_the_librarys_bound_method_until_the_connector_wraps_it`

**Why this could not be the relay's:** only the connector hears the printer.

**Must not touch:** `_document_arrived`, the snapshot.

- [ ] Tests written and seen to fail
- [ ] Built; `make -C delivery test` and `make -C delivery test-upstream` pass; committed

---

### T3.7 The connector sends them (after T3.6 and T3.4)

**Files**
- Create: `delivery/connector/penguin_delivery_connector/printer_messages.py`
- Modify: `telemetry.py` (`EVENTS` equal to the fixture; `MAX_BODY_BYTES = 32_768` stays
  for the telemetry reports of every request; `MAX_PROVEN_BODY_BYTES = 1_048_576`; `_body`
  at 479-494 builds `reports` as today and then, only when the relay's last answer listed
  `printer_messages` and the connector is paired and told to send, adds the list
  `printer_messages` with as many entries as fit the larger size; the answer's handling
  at 530-562 reads `printer_messages_through` and tells the store),
  `relay_client.py:258-286` (`sync_answer` reads `printer_messages`), `run_loop.py`
  (hands the switch to the store after each sync), `__main__.py:387-394` (wiring in
  `cmd_run`).
- Test: `delivery/connector/tests/test_connector_printer_messages.py` (new),
  `test_connector_telemetry.py` (123, 621-765), `delivery/tests/test_telemetry_together.py`,
  `delivery/tests/secret_guard.py` (reads printer messages for the access code too).

**Interfaces (produces)**
- `PrinterMessages(max_bytes: int = 8_388_608, access_code: str = "")`
  - `.arrived(payload: bytes, at: float) -> None` (called on paho's thread; gives the
    message its `seq` and appends only)
  - `.told(yes: bool) -> None` (from each sync answer). Three states: **not yet told**
    (the state at start: messages are held, within `max_bytes`), **told yes** (held and
    offered for sending), **told no** (what is held is discarded and each message is
    discarded as it arrives; nothing is counted and no telemetry report is made of it)
  - `.waiting(room_bytes: int) -> list[dict]` (entries in the contract's shape, oldest
    first, as many as fit; empty unless told yes. It removes nothing)
  - `.acknowledged(through: int) -> None` (forgets entries at or below `through`: the
    only way an entry leaves but the bound)
  - `.dropped() -> dict | None` (one `printer_messages_dropped` telemetry report when
    anything was dropped since the last call)

**Rules.** `seq` counts from 1 for this run of the connector, in the order heard. A payload
that parses as a JSON object travels as `message`; any other as `raw_base64`. Before an
entry is made the access code is replaced by `[access code]` and `access_code_found` is
set: in an object, wherever its characters occur in a text, in a key, or as a number
equal to it; in any other payload, wherever its UTF-8 bytes occur in the raw bytes,
before they are encoded. An entry over 262,144 bytes is dropped (`too_large`). Held bytes
over `max_bytes` drop the oldest (`memory`). An unpaired connector holds, as one not yet
told does, and sends none; it sends what it holds once it is paired and told yes. A
request that fails, is refused (`400`), is limited (`429`) or gets no answer forgets
nothing: the same entries go again under the same `seq`. A relay that lists no
`printer_messages` ability is sent a request of today's shape and size, with no list.
Telemetry's rhythm stays one request every ten seconds.

**Tests first**
- `test_a_printer_message_is_sent_as_the_object_the_printer_sent_with_its_time_and_seq`
- `test_messages_heard_before_the_first_sync_answer_are_sent_once_it_says_yes` (the
  printer's whole report after the connection among them)
- `test_messages_heard_before_the_pairing_are_sent_after_it_and_none_before`
- `test_while_told_no_nothing_is_held_and_no_dropped_report_is_made`
- `test_a_request_that_fails_after_the_entries_were_read_loses_none_and_sends_none_twice`
- `test_a_429_and_a_400_forget_no_printer_message`
- `test_a_lost_answer_sends_the_same_seq_again`
- `test_twenty_messages_a_second_for_a_minute_reach_the_relay_with_none_dropped` (fake
  clock, 2 kB each, the relay answering)
- `test_a_message_of_the_largest_size_is_sent_and_one_byte_more_is_dropped_and_said`
- `test_a_long_silence_of_the_server_drops_the_oldest_printer_messages_first_and_says_how_many`
  (telemetry reports are kept: "that the silence happened is not lost")
- `test_the_access_code_inside_a_message_is_replaced_and_marked` (in a text, in a key,
  and as a number)
- `test_the_access_code_inside_a_payload_that_is_not_json_is_replaced_in_its_bytes_and_marked`
- `test_a_request_never_passes_1048576_bytes_and_its_reports_never_pass_32768_or_50`
- `test_a_relay_that_lists_no_abilities_gets_a_request_of_32768_bytes_at_most_and_no_list`
- `test_bytes_that_are_not_utf8_travel_as_base64` (Review Focus 1)
- `test_the_connectors_table_is_the_fixture_files_table` (changed by the fixture)
- `delivery/tests/test_telemetry_together.py`: telemetry reports and printer messages
  made in one interleaved order both arrive whole, each in its own order; a `429` in the
  middle of a minute loses neither.

**Why this could not be the relay's:** the store is where the messages are while the server
cannot be reached, and the access code is known only here.

**Must not touch:** the 500-report memory of telemetry reports, their numbering and their
cleaning.

- [ ] Tests written and seen to fail
- [ ] Built; `make -C delivery test` and `make -C delivery test-together` pass; committed

---

### T3.8 The record command goes (after T3.7)

**Files**
- Modify: `delivery/connector/penguin_delivery_connector/__main__.py` (`cmd_record` at
  560-605, `RECORD_POLL_SECONDS` at 48, the parser at 660-664, `main`'s table, `recordings`
  at 57, the docstring), `paths.py:12-18, 58-60`, `delivery/conftest.py:132`,
  `delivery/tests/wall_clock.py:329`, `delivery/simulator/printer.py:43-60`
  (`load_scenario`'s `recording` key and `read_recording`),
  `delivery/simulator/scenarios/README.md:21-40`.
- Remove: `delivery/connector/tests/test_session_walk_commands.py`; `TestRecord` in
  `test_connector_portability.py:138-216`; `TestRecording` in
  `delivery/simulator/tests/test_simulated_printer.py:836-872`.
- Modify: `test_connector_cli.py:863-890` (three commands), `hardware_smoke.py`'s docstring
  (it no longer promises a recording).

**Tests first:** `test_the_three_commands_exist` asserts exactly `pair`, `run`, `status`;
`test_each_listed_stamp_for_people_still_exists` must pass with `cmd_record` gone.

**Why this could not be the relay's:** it is a removal from the connector.

- [ ] The changed tests seen to fail
- [ ] Built; `make -C delivery test` and `make -C delivery test-sim` pass; committed

---

### T3.9 The connector's log file (after T3.8)

**Files**
- Create: `delivery/connector/penguin_delivery_connector/log_file.py`
- Modify: `__main__.py` (`cmd_run` builds it in the connector's folder and gives `RunLoop`,
  `PrinterLink` and `PrinterWatch` a `log` that writes each line to the screen as now and to
  the file with its date and time), `paths.py` (`ConnectorHome.log_dir`).
- Test: `delivery/connector/tests/test_connector_log_file.py` (new).

**Interfaces (produces)**
- `LogFile(folder: Path, wall: Callable[[], float], max_bytes: int = 2_097_152, files: int = 5)`
  - `.write(line: str) -> None`: `YYYY-MM-DD HH:MM:SS <line>` in that computer's time, UTF-8;
    the files are `connector.log`, `connector.log.1` to `.4`; a failure to write or to
    rotate is swallowed and counted (`.failures`), never raised. The file is closed
    before each rotation (on Windows an open file cannot be renamed). After a rotation
    that failed, writing goes on until `connector.log` reaches twice `max_bytes`; past
    that, lines are dropped and counted (`.dropped`) until a rotation succeeds, so the
    files stay bounded whatever holds them.

**Tests first**
- `test_each_line_is_written_with_its_date_and_time_from_the_given_clock`
- `test_filled_past_its_size_the_oldest_file_is_gone_and_the_newest_line_is_kept` (with
  `max_bytes=200`)
- `test_a_folder_that_cannot_be_written_stops_nothing`
- `test_a_rename_that_fails_once_keeps_writing` (the Windows case of another process
  holding the file, with `os.replace` faked to raise `PermissionError`)
- `test_a_rename_that_fails_every_time_keeps_the_file_at_or_under_twice_its_size_and_counts_the_lines_dropped`
- `test_the_file_is_closed_when_it_is_renamed` (the fake `os.replace` asserts no open
  handle of the class)
- `test_pair_and_status_write_no_log_file`
- `test_no_printer_message_is_written_to_it`

**Why this could not be the relay's:** it is the record on that computer of what happened
while the server could not be reached.

**Must not touch:** which lines reach the screen (PR-6).

- [ ] Tests written and seen to fail
- [ ] Built; `make -C delivery test` passes; committed

---

### T3.10 The front server's log takes a printer message (after T3.5)

**Files**
- Modify: `front/src/penguin_front/log.py` (`MAX_PENDING_BYTES = 67_108_864` beside
  `MAX_PENDING_LINES`, `_trim` at 162-167; `write_as(..., printed: bool = True)`),
  `front/src/penguin_front/relaying.py` (`relay_log` writes `printer_message` lines with
  `printed=False`; `_withhold` at 143-175, given a `printer_message` line, withholds
  inside its `message` only a key named `access_code` and renames no key there: the
  plan's decision 16).
- Test: `front/tests/test_log.py` (70, 277-344), `front/tests/test_relay_log.py` (66-,
  430-).

**Tests first**
- `test_pending_lines_past_the_byte_bound_drop_the_oldest_and_are_counted`
- `test_a_printer_message_line_is_kept_in_the_minutes_file_and_not_printed`; every other
  line is still printed
- `test_a_printer_message_of_the_largest_size_passes_the_running_server_whole`: a telemetry
  request of 1,048,576 bytes through `server.serve`, the line in the file equal to the
  message, `connector_time` present, the line's own `time` the front server's
- `test_a_key_named_access_code_inside_a_printer_message_is_withheld` (the guard reaches
  inside because the message is an object)
- `test_a_key_named_download_inside_a_printer_message_is_kept_as_sent`: a message holding
  `download`, `token`, `password`, `cookie` and `authorization` keys, and two keys that
  differ only in case, is in the file as sent. (If the owner chooses the full list, this
  test is turned around and the pull request's description says so.)
- `test_the_same_names_are_still_withheld_in_every_other_line`
- `test_one_line_a_minute_counts_the_printer_messages_not_printed`: a line
  `printer_messages_kept` with `count` and `bytes`, printed, so that standard output shows
  they arrive

**Must not touch:** the rule that every other line goes to standard output.

- [ ] Tests written and seen to fail
- [ ] Built; `make -C front test` and `make -C front coverage` (100% branches) pass;
      committed

---

### T3.11 The log folder does not fill a disk (parallel; after T3.10 only for `README-details.md`)

**Files**
- Create: `front/src/penguin_front/log_retention.py`
- Modify: `front/src/penguin_front/sweep.py` (`Sweeper` calls it each sweep and at start,
  for a folder bucket only: a flag `keep_log_within`, off for R2).
- Test: `front/tests/test_log_retention.py` (new).

**Interfaces (produces)**
- `LOG_KEEP_DAYS = 90`; `LOG_KEEP_BYTES = 5_368_709_120`
- `trim(bucket, now: float, keep_days: int, keep_bytes: int, log) -> None`: removes files
  whose name's date is past `keep_days`, then the oldest by name while the rest exceed
  `keep_bytes`; only names of the form `YYYY/MM/DD/HHMMSS-<8 hex>.jsonl`; writes
  `log_files_removed` (`count`, `bytes`, `why` `age` or `size`, `oldest`, `newest`) when it
  removed any and `log_files_failed` when a listing or a removal failed.

**Tests first**
- `test_a_file_past_ninety_days_is_removed_and_one_a_minute_younger_is_kept`
- `test_past_the_size_the_oldest_go_first_until_under_and_the_newest_is_kept`
- `test_a_folder_under_both_is_left_alone`
- `test_a_file_whose_name_is_not_the_logs_form_is_never_removed` (Review Focus 5)
- `test_a_failed_listing_and_a_failed_removal_are_each_a_line_and_the_sweep_goes_on`
- `test_the_abandoned_writes_are_still_removed`
- `test_it_does_not_run_for_a_bucket_that_is_not_a_folder`

- [ ] Tests written and seen to fail
- [ ] Built; `make -C front test` and `make -C front coverage` pass; committed

---

### T3.12 The simulated printer sends whole messages (after T3.8)

**Files**
- Modify: `delivery/simulator/printer.py` (`publish_message`; `published` keeps whole
  messages), `delivery/simulator/__main__.py:77-78` (prints each message as the JSON sent,
  `message: {...}`).
- Test: `delivery/simulator/tests/test_simulated_printer.py` (619-694);
  `together/tests/test_printer.py:603, 610` (the two waits on the Python repr).

**Interfaces (produces)**
- `SimulatedPrinter.publish_message(message: dict | bytes) -> None`: sends the message as
  given (any top-level keys), merges its `print` part into the status the whole-report
  answer gives.

- Scenario key `reports`: `whole` (as today, every message is the whole status) or
  `changes` (the whole status only in answer to the request for it, which the printer
  library sends at each connection; after that only the keys that changed), so a test can
  show that the whole report heard at the connection is kept.

**Tests first:** `test_a_whole_message_with_other_top_level_keys_reaches_the_connectors_hook_as_sent`;
`test_the_simulator_prints_each_message_as_json`;
`test_with_reports_changes_the_whole_status_is_sent_only_when_asked_for`.

- [ ] Tests written and seen to fail
- [ ] Built; `make -C delivery test-sim` passes; committed

---

### T3.13 A tool that reads the printer messages in a log folder (parallel)

**Files**
- Create: `delivery/scripts/printer_messages.py` (standard library only)
- Modify: `delivery/Makefile` (targets `printer-messages` and its help line)
- Test: `delivery/tests/test_printer_messages_tool.py` (new), on a small log folder the
  test writes.

**Interfaces (produces)**
- `make -C delivery printer-messages LOG=<folder> [CONNECTOR=<id>] [FROM=<time>] [TO=<time>]`:
  prints, for each connector, the count, the first and last time, the bytes, every key path
  seen (`print.ams.ams[].tray[].tray_type`) with how many messages carried it and one
  example value cut to 60 characters, and every distinct value of `print.gcode_state`,
  `print.stg_cur`, `print.print_error`; then, for each hour, the messages and the bytes,
  with the hours in which `print.gcode_state` was only `IDLE` or `FINISH` marked idle; the
  most messages in any one second; the largest message; and any gap in `seq` within one
  `boot`.
- `make -C delivery printer-messages-secret LOG=<folder> [SETTINGS=<the connector's
  settings folder>]`: the access code is read from the environment variable
  `PENGUIN_PRINTER_ACCESS_CODE`, or else from the connector's own settings file in
  `SETTINGS`; with neither, it stops naming the variable. No file is made to hold the
  code, and it is never printed and never given on the command line. It exits 1 naming
  the file and line when the code occurs in any printer message: anywhere in the line's
  text (so in a key and as a number too), and in the bytes of every `raw_base64` decoded.
  It also prints how many printer messages carry `access_code_found` and, for each, the
  key paths whose value holds `[access code]`.

**Tests first:** `test_the_summary_lists_each_key_path_once_with_its_count`;
`test_the_summary_gives_each_hours_bytes_idle_and_printing_apart_and_the_peak_rate`;
`test_the_secret_search_fails_naming_the_file_and_line_and_never_prints_the_code`;
`test_the_secret_search_finds_the_code_inside_a_base64_payload_in_a_key_and_as_a_number`;
`test_it_lists_the_key_path_of_each_message_marked_access_code_found`;
`test_with_no_variable_and_no_settings_it_stops_naming_the_variable`;
`test_lines_that_are_not_printer_messages_are_passed_over`.

- [ ] Tests written and seen to fail
- [ ] Built; `make -C delivery test` passes; committed

---

### T3.14 Joined: the printer's messages reach the log folder (after everything above)

**Files:** `together/tests/test_printer.py` (the story tests' `ACROSS` list and
`NOT_ACROSS['reports_dropped']`), `together/joined/printer.py`.

**Tests first**
- `test_a_paired_connectors_printer_messages_are_in_the_log_folder_as_the_simulated_printer_sent_them`:
  every message the simulator printed after the pairing is a `printer_message` line with
  the connector's id, `boot`, `seq` and `connector_time`, in order, with no gap in `seq`.
- `test_the_first_printer_message_kept_holds_the_printers_whole_report`: its `message`
  holds `print.gcode_state` (the simulator's scenario for this test sends the whole
  report once, in answer to the request at the connection, and only changes after).
- `test_none_reaches_the_log_before_the_pairing`
- `test_across_a_restart_of_the_front_server_no_printer_message_is_lost_or_kept_twice`
- `test_with_printer_messages_off_none_arrives` (the front server started with the setting
  off)
- `no_secret_in` runs over these lines with an access code no message holds (`40917253`).

- [ ] Tests written and seen to fail
- [ ] `make -C together test` passes; committed

---

### T3.15 Documents (last)

- `delivery/README.md`: "Connector telemetry" (the limits, the memory, printer messages),
  "The log, and connector telemetry", "What the connector keeps on its computer" (the log
  files; no recordings), "Connector versions" (abilities), and `delivery/README-details.md`:
  "Connector telemetry", "Stopping" (versions), the settings table, "To be built".
- `front/README.md` and `front/README-details.md`: "The log" (printer messages are kept in
  the files and not printed; the byte bound; what the log withholds inside a printer
  message; one sentence on who can read the log folder on one machine, now that it holds
  printers' serial numbers and files' names, and that where the folder is put is the
  owner's choice; the measured bytes for an hour, idle and printing, beside the 5 GB,
  once the owner's first log gives them), "Limits" (ninety days, 5 GB; the day's ceiling
  counts printer messages only and starts again at a deploy), "Running the relay" (the
  setting and its two values), "By phase".
- `docs/guides/session-at-the-h2s.md`: a line at its top says the walk is superseded,
  that there is no record command, and points to this plan's list "After PR-3 is
  deployed"; PR-15 replaces the page. `CLAUDE.md`'s `delivery/` row no longer says "not
  built: the session at the H2S".
- `contracts/connector-relay.md` and `contracts/relay-caller.md`: the rows built here move
  out of "To be built"; their examples move out of `to-be-built/`.
- `CLAUDE.md`: the last gotcha (the record command) is replaced by "The simulated printer's
  sequences are invented; the H2S's real messages are in the front server's log folder,
  read with `make -C delivery printer-messages`"; the `delivery/` row's targets.
- `docs/plans/penguin-slicer-plan.md`: where printer delivery stands.
- The spec's "What this changes": rows "The record command", "Telemetry's limits", "The log
  on one machine", "What tells the relay what a connector can do" (begun).
- The pull request's description tells the owner what to do: start a connector of this
  pull request paired with the H2S, run `make -C delivery printer-messages-secret` on the
  log folder after the first print, read the summary's bytes for each hour before leaving
  the connector running overnight, and make the cases of the plan's list "After PR-3 is
  deployed". It also names the one choice that is the owner's here: what the log
  withholds inside a printer message.

- [ ] Every fast suite, `test-sim`, `test-upstream`, `test-together` and the joined suite
      pass; a reviewer who did not write it reruns them in random order
