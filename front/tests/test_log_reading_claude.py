"""The log's report `claude`: each Claude connection's calls in order."""

from datetime import datetime, timedelta, timezone

from penguin_front.claude_report import report_claude

START = datetime(2027, 1, 2, 17, 0, 0, tzinfo=timezone.utc)


def told(*lines):
    return report_claude([(START + timedelta(seconds=n), {"component": "front", **line})
                          for n, line in enumerate(lines)])


def test_each_connection_has_its_calls_in_order():
    who = {"connection": "cc_a", "client": "claude", "user_key": "u1"}
    assert told(
        {"event": "claude_connection", "what": "code_made", "user_key": "u1"},
        {"event": "claude_connection", "what": "made", **who},
        {"event": "claude_tool_call", **who, "user_name": "Kim Lee", "tool": "add_parts",
         "outcome": "ok", "ms": 412, "group": "g1", "plate": "p1"},
        {"event": "claude_tool_call", "connection": "cc_b", "client": "claude_code",
         "tool": "see_printers", "outcome": "refused", "code": "claude.not_let_in"},
        {"event": "claude_tool_call", **who, "tool": "start_print", "outcome": "failed",
         "code": "claude.unexpected", "ms": 0},
        {"event": "claude_connection", "what": "ended_reused", **who},
        {"event": "claude_connection", "what": "code_wrong", "why": "wrong"},
        {"event": "claude_signin_refused", "why": "client", "client_id": "https://x.example/y",
         "redirect_host": "x.example"},
        {"event": "start"}, {"event": "claude_connection", "component": "wizard", "what": "x"},
        {"event": "claude_connection", "connection": "cc_c"}, {"event": "claude_tool_call"},
    ) == [
        "cc_a: Claude, Kim Lee u1, 2 calls",
        "  Sat 01-02 09:00:01.000 PT  made",
        "  Sat 01-02 09:00:02.000 PT  add_parts: ok, 412 ms; group g1, plate p1",
        "  Sat 01-02 09:00:04.000 PT  start_print: failed claude.unexpected, 0 ms",
        "  Sat 01-02 09:00:05.000 PT  ended reused",
        "cc_b: Claude Code, user not known, 1 call",
        "  Sat 01-02 09:00:03.000 PT  see_printers: refused claude.not_let_in",
        "cc_c: program not known, user not known, 0 calls",
        "  Sat 01-02 09:00:10.000 PT  ?",
        "No Claude connection",
        "  Sat 01-02 09:00:00.000 PT  code made",
        "  Sat 01-02 09:00:06.000 PT  code wrong (wrong)",
        "  Sat 01-02 09:00:07.000 PT  sign-in refused (client): client_id 'https://x.example/y', "
        "answer to 'x.example'",
        "  Sat 01-02 09:00:11.000 PT  tool not known: outcome not known"]


def test_none_is_said():
    assert told({"event": "start"}) == ["No Claude connection in this time."]


def test_the_command_prints_it(tmp_path):
    from test_log_reading import line, run, write
    write(tmp_path, "2026-12-06T00:51:00Z", line(
        "2026-12-06T00:50:00Z", "front", "claude_connection", what="made", connection="cc_a",
        client="claude", user_key="u1"))
    assert "cc_a: Claude, u1, 0 calls" in run(
        tmp_path, "--report", "claude", "--since", "2h")[1]
