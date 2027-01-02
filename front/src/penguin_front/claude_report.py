"""The log's report `claude`: for each Claude connection, its calls in order
(docs/specs/2027-01-01-claude-prints-design-details.md, "The log"). Printed by
`python -m penguin_front log --report claude` (log_reading.py)."""

from collections import defaultdict

#: What a line of a call names beside its tool and its outcome, in this order.
_NAMED = ("group", "plate", "slice", "delivery", "printer", "following")
#: The lines with no Claude connection that belong to its story, under a heading of their own.
_BEFORE = "No Claude connection"
_CLIENTS = {"claude": "Claude", "claude_code": "Claude Code"}


def report_claude(lines):
    """One block for each Claude connection heard, the one heard first first: a heading with its
    id, the program and the user, then its calls, renewals and end in the order they were
    written. Then the connection codes made, the wrong ones and the sign-ins refused, which
    belong to none."""
    from .log_reading import pacific

    held = defaultdict(list)
    for moment, line in lines:
        if line.get("component", "front") == "front" and line.get("event") in _SHOWN:
            held[line.get("connection") or _BEFORE].append((moment, line))
    if not held:
        return ["No Claude connection in this time."]
    out = []
    for connection in sorted(held, key=lambda one: one == _BEFORE):
        its = held[connection]
        out.append(connection if connection == _BEFORE else _heading(connection, its))
        out += [f"  {pacific(moment)}  {_SHOWN[line['event']](line)}" for moment, line in its]
    return out


def _heading(connection, its):
    def first(name):
        return next((line[name] for _moment, line in its if line.get(name)), None)

    client = first("client")
    user = " ".join(str(one) for one in (first("user_name"), first("user_key")) if one)
    calls = sum(line["event"] == "claude_tool_call" for _moment, line in its)
    return (f"{connection}: {_CLIENTS.get(client, client or 'program not known')}, "
            f"{user or 'user not known'}, {calls} {'call' if calls == 1 else 'calls'}")


def _call(line):
    outcome = " ".join(str(one) for one in (line.get("outcome"), line.get("code")) if one)
    named = ", ".join(f"{name} {line[name]}" for name in _NAMED if line.get(name))
    took = f", {line['ms']} ms" if line.get("ms") is not None else ""
    return f"{line.get('tool', 'tool not known')}: {outcome or 'outcome not known'}{took}" \
           + (f"; {named}" if named else "")


def _connection(line):
    return " ".join([str(line.get("what", "?")).replace("_", " ")]
                    + ([f"({line['why']})"] if line.get("why") else []))


def _refused(line):
    return f"sign-in refused ({line.get('why')}): client_id {line.get('client_id')!r}, " \
           f"answer to {line.get('redirect_host')!r}"


_SHOWN = {"claude_tool_call": _call, "claude_connection": _connection,
          "claude_signin_refused": _refused}
