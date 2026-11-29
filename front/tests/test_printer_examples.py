"""Every answer the contract lists for a page's printer request has a complete example file
(contracts/wizard-front-server.md, "The printer, from phase 5"; contracts/relay-caller.md,
"The calls for a page's requests"), named in the examples' README beside the requests it
answers, so that the stand-in relay (tests/relay_fake.py) and the wizard's two fakes can each
be held to every one of them.

The answers are read from the contract's own text: each status with its code, in a request's
table or in its prose ("`429` `delivery.rate_limited`"), and each status of a success; and,
from the relay's contract, the `503` `front.state_bucket_unreachable` that every call's
`StoreUnavailable` becomes and the `404` `front.delivery_unknown` of `UnknownDelivery`."""

import json
import re
from pathlib import Path

import pytest

CONTRACTS = Path(__file__).resolve().parents[2] / "contracts"
PAGE = CONTRACTS / "wizard-front-server.md"
RELAY = CONTRACTS / "relay-caller.md"
EXAMPLES = CONTRACTS / "examples" / "wizard-front"
CODE = r"[a-z]+\.[a-z_]+"
#: The fields every error report carries (contracts/error-report.md).
REPORT_FIELDS = {"code": str, "message": str, "remedy": str, "retryable": bool, "detail": str}


def printer_sections():
    """{(method, path): its section's text}, for each request of "The printer, from phase 5"."""
    text = PAGE.read_text().split("## The printer, from phase 5", 1)[1].split("\n## ", 1)[0]
    sections = {}
    for match in re.finditer(r"^#{3,4} `([A-Z]+) (/api/[^`]+)`.*$", text, re.M):
        rest = text[match.end():]
        end = re.search(r"^#{3,4} ", rest, re.M)
        sections[(match.group(1), match.group(2))] = rest[:end.start() if end else None]
    return sections


def contract_answers():
    """{(method, path): {(status, code or None)}}: every answer the contract lists."""
    answers = {}
    for request, text in printer_sections().items():
        found = set()
        for row in re.finditer(r"^\| `(\d{3})` \| [^|]+ \| ([^|]+) \|", text, re.M):
            code = re.search(f"`({CODE})`", row.group(2))
            found.add((int(row.group(1)), code.group(1) if code else None))
        for status, code in re.findall(rf"`(\d{{3}})`\s+`({CODE})`", text):
            found.add((int(status), code))
        for status in re.findall(r"`(\d{3})`\s+`\{", text):
            found.add((int(status), None))
        answers[request] = found
    relay = RELAY.read_text()
    assert re.search(r"`StoreUnavailable`.*?answers `503`\s+`front\.state_bucket_unreachable`",
                     relay, re.S)
    assert re.search(r"`UnknownDelivery`.*?answers `404`\s+`front\.delivery_unknown`", relay, re.S)
    for request, found in answers.items():
        found.add((503, "front.state_bucket_unreachable"))
        if "<delivery>" in request[1]:
            found.add((404, "front.delivery_unknown"))
    return answers


def readme_rows():
    """[(file, status, {(method, path)}, retry_after or None)] of the README's phase 5 answers,
    a request written `POST …/cancel` read as the printer request whose path ends so."""
    known = set(printer_sections())
    rows = []
    for line in (EXAMPLES / "README.md").read_text().splitlines():
        row = re.match(r"^\| \[([\w.-]+)\]\([^)]+\) \| The `(\d{3})` answer to (.+) \| 5 \|$",
                       line)
        if not row:
            continue
        file, status, what = row.groups()
        requests = set()
        for method, path in re.findall(r"`([A-Z]+) ([^`]+)`", what):
            matches = {r for r in known if r[0] == method and
                       (r[1] == path or (path.startswith("…") and r[1].endswith(path[1:])))}
            assert len(matches) == 1, f"{file}: {method} {path} names no one printer request"
            requests |= matches
        retry = re.search(r"`Retry-After: (\d+)`", what)
        rows.append((file, int(status), requests, int(retry.group(1)) if retry else None))
    return rows


def body(file):
    return json.loads((EXAMPLES / file).read_text())


def test_the_contract_is_read():
    answers = contract_answers()
    assert len(answers) == 9
    assert (409, "delivery.printer_paused") in answers[("POST", "/api/printer/deliveries")]
    assert (429, "delivery.rate_limited") in answers[("DELETE", "/api/printer/pairing")]
    assert (429, "front.too_many_streams") in \
        answers[("GET", "/api/printer/deliveries/<delivery>/events")]
    assert (201, None) in answers[("POST", "/api/printer/pairing")]
    assert (400, "front.bad_request") in answers[("POST", "/api/printer/deliveries")]
    assert sum(len(found) for found in answers.values()) >= 50


ANSWERS = sorted((request, answer) for request, found in contract_answers().items()
                 for answer in found)


@pytest.mark.parametrize("request_, answer", ANSWERS,
                         ids=[f"{m} {p} {s} {c}" for (m, p), (s, c) in ANSWERS])
def test_every_answer_the_contract_lists_has_an_example_file(request_, answer):
    status, code = answer
    files = [file for file, s, requests, _retry in readme_rows()
             if s == status and request_ in requests and body(file).get("code") == code]
    assert files, f"no example of {status} {code} to {request_[0]} {request_[1]}"


ROWS = readme_rows()


@pytest.mark.parametrize("file, status, requests, retry", ROWS, ids=[r[0] for r in ROWS])
def test_each_example_answer_is_complete_and_one_the_contract_lists(file, status, requests,
                                                                    retry):
    answers = contract_answers()
    got = body(file)
    code = got.get("code")
    assert requests, f"{file} names no printer request"
    for request in requests:
        assert (status, code) in answers[request], f"{file}: {request} lists no {status} {code}"
    # The relay's limits send `Retry-After`; the front server's four streams do not.
    assert (retry is not None) == (code == "delivery.rate_limited"), file
    if code is not None:
        for field, kind in REPORT_FIELDS.items():
            assert isinstance(got.get(field), kind), f"{file}: {field}"
            assert got[field] != "", f"{file}: {field} is empty"
        assert set(got) <= set(REPORT_FIELDS) | {"where", "action"}, file


def test_every_printer_example_answer_is_named_in_the_readme():
    named = {file for file, *_rest in ROWS}
    answers = {p.name for p in EXAMPLES.glob("printer-*.json")} - {
        "printer-send-request.json", "printer-pairing-request.json"}
    assert answers == named
