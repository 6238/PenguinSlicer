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

import relay_fake
from printer_helpers import app, bucket, client, log, open_  # noqa: F401
from test_rules import contract_requests

CONTRACTS = Path(__file__).resolve().parents[2] / "contracts"
PAGE = CONTRACTS / "wizard-front-server.md"
RELAY = CONTRACTS / "relay-caller.md"
EXAMPLES = CONTRACTS / "examples" / "wizard-front"
CODE = r"[a-z]+\.[a-z_]+"
#: The fields every error report carries (contracts/error-report.md).
REPORT_FIELDS = {"code": str, "message": str, "remedy": str, "retryable": bool, "detail": str}


def as_built(text):
    """The contract's text without its sections headed "To be built", each running to the next
    heading of its level or above: what they describe is not yet the code's
    (contracts/README.md, "Shapes not yet built"). A `#` inside a fenced block is no heading."""
    kept, skipping, fenced = [], None, False
    for line in text.splitlines(keepends=True):
        if line.startswith("```"):
            fenced = not fenced
        heading = None if fenced else re.match(r"^(#+) ", line)
        if heading and skipping is not None and len(heading.group(1)) <= skipping:
            skipping = None
        if heading and skipping is None and line[heading.end():].startswith("To be built"):
            skipping = len(heading.group(1))
        if skipping is None:
            kept.append(line)
    return "".join(kept)


def printer_sections():
    """{(method, path): its section's text}, for each request of "The printer, from phase 5"
    as built."""
    text = as_built(PAGE.read_text()).split("## The printer, from phase 5", 1)[1].split("\n## ", 1)[0]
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


def contract_codes():
    """{code: (retryable, action or None)}, as the contract's rows give them: a request's row
    ("`delivery.not_started`, `retryable` false, `action` `cancel`"), the table of the codes
    of the printer requests and the table of the front server's error reports. Two rows that
    give one code a different `retryable` or `action` fail the reading. Rows under "To be
    built" are not read."""
    text = as_built(PAGE.read_text())
    found = {}

    def give(code, retryable, action):
        if code in found:
            assert found[code] == (retryable, action), f"the contract gives {code} two ways"
        found[code] = (retryable, action)

    printer = text.split("## The printer, from phase 5", 1)[1].split("\n## ", 1)[0]
    for row in re.finditer(r"^\| `\d{3}` \| [^|]+ \| ([^|]+) \|", printer, re.M):
        code = re.search(f"`({CODE})`", row.group(1))
        retryable = re.search(r"`retryable` (true|false)", row.group(1))
        if code and retryable:
            action = re.search(r"`action` `([a-z_]+)`", row.group(1))
            give(code.group(1), retryable.group(1) == "true", action.group(1) if action else None)
    tables = printer.split("### The codes of the printer requests", 1)[1]
    tables += text.split("## The front server's error reports", 1)[1].split("\n## ", 1)[0]
    for line in tables.splitlines():
        cells = [cell.strip() for cell in line.split("|")[1:-1]]
        if len(cells) != 5 or cells[3] not in ("true", "false"):
            continue
        action = re.search(r"`action` `([a-z_]+)`", cells[4])
        for code in re.findall(f"`({CODE})`", cells[0]):
            give(code, cells[3] == "true", action.group(1) if action else None)
    return found


CODES = contract_codes()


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


def rate_limited_remedy(retry):
    """The sentence the contract's "Limits" give a `delivery.rate_limited` sent with
    `Retry-After: retry`, read from the contract's own two quoted sentences."""
    text = PAGE.read_text()
    seconds = re.search(r'in seconds when `Retry-After` is 30 or less \("Wait (\d+) seconds,\s+'
                        r'then try again\."\)', text)
    minute = re.search(r'31 to 60 \("(Wait a minute, then try again\.)"', text)
    assert seconds and minute, "the contract's sentences for the wait are not read"
    if retry <= 30:
        # the relay writes the one second in the singular (delivery's `wait_sentence`)
        return f"Wait {retry} {'second' if retry == 1 else 'seconds'}, then try again."
    return minute.group(1)


def test_the_rate_limited_sentences_are_read():
    # One second is "1 second", as the relay's own sentence writes it.
    assert rate_limited_remedy(1) == "Wait 1 second, then try again."
    assert rate_limited_remedy(2) == "Wait 2 seconds, then try again."
    assert rate_limited_remedy(12) == "Wait 12 seconds, then try again."
    assert rate_limited_remedy(30) == "Wait 30 seconds, then try again."
    assert rate_limited_remedy(31) == "Wait a minute, then try again."
    assert rate_limited_remedy(60) == "Wait a minute, then try again."


def body(file):
    return json.loads((EXAMPLES / file).read_text())


def test_the_contract_is_read():
    answers = CONTRACT_ANSWERS
    # The requests of the as-built headings are the phase 5 rows of the contract's table of
    # requests as built: no count is written here, so a request moved out of "To be built" is
    # read, and a row still under "To be built" is not.
    glance = {request for request, phase in contract_requests(as_built(PAGE.read_text())).items()
              if phase == "5"}
    assert glance and set(answers) == glance
    assert (409, "delivery.printer_paused") in answers[("POST", "/api/printer/deliveries")]
    assert (429, "delivery.rate_limited") in answers[("DELETE", "/api/printer/pairing")]
    assert (429, "front.too_many_streams") in \
        answers[("GET", "/api/printer/deliveries/<delivery>/events")]
    assert (201, None) in answers[("POST", "/api/printer/pairing")]
    assert (400, "front.bad_request") in answers[("POST", "/api/printer/deliveries")]
    assert sum(len(found) for found in answers.values()) >= 50


CONTRACT_ANSWERS = contract_answers()
ANSWERS = sorted((request, answer) for request, found in CONTRACT_ANSWERS.items()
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
    got = body(file)
    code = got.get("code")
    assert requests, f"{file} names no printer request"
    for request in requests:
        assert (status, code) in CONTRACT_ANSWERS[request], \
            f"{file}: {request} lists no {status} {code}"
    # The relay's limits send `Retry-After`; the front server's four streams do not.
    assert (retry is not None) == (code == "delivery.rate_limited"), file
    if code == "delivery.rate_limited":
        # "whose sentence names the wait": seconds to 30, a minute from 31 to 60
        assert 1 <= retry <= 60, f"{file}: Retry-After {retry}"
        assert got["remedy"] == rate_limited_remedy(retry), f"{file}: remedy for {retry}"
    if code is not None:
        for field, kind in REPORT_FIELDS.items():
            assert isinstance(got.get(field), kind), f"{file}: {field}"
            assert got[field] != "", f"{file}: {field} is empty"
        assert set(got) <= set(REPORT_FIELDS) | {"where", "action"}, file
        # `retryable` and `action` as the contract's row for the code gives them
        assert code in CODES, f"{file}: the contract gives no retryable for {code}"
        retryable, action = CODES[code]
        assert got["retryable"] is retryable, f"{file}: retryable"
        assert got.get("action") == action, f"{file}: action"


#: The `where` of each refusal an example file gives. The contract's rows fix no `where`; these
#: are the stages the relay's table of codes gives (delivery/relay/.../errors.py), a send's
#: refusals carrying none since a send is no stage (contract-gaps entry 9) and the front
#: server's own refusals none. A code missing here carries no `where`.
WHERE = {
    "delivery.cancel_too_late": {"stage": "starting"},
    "delivery.start_being_sent": {"stage": "starting"},
    "delivery.start_not_shown_yet": {"stage": "starting"},
    "delivery.still_reporting": {"stage": "printing"},
}


@pytest.mark.parametrize("file, status, requests, retry", ROWS, ids=[r[0] for r in ROWS])
def test_each_example_refusal_has_the_where_of_its_code(file, status, requests, retry):
    got = body(file)
    if got.get("code") is None:
        return
    assert got.get("where") == WHERE.get(got["code"]), f"{file}: where"
    if ("POST", "/api/printer/deliveries") in requests:
        assert "where" not in got, f"{file}: a refusal of a send carries no where"


def test_the_contract_codes_are_read():
    assert CODES["delivery.not_started"] == (False, "cancel")
    assert CODES["delivery.start_being_sent"] == (False, None)
    assert CODES["delivery.rate_limited"] == (True, None)
    assert CODES["front.bad_request"] == (False, None)
    assert CODES["front.state_bucket_unreachable"] == (True, None)
    assert len(CODES) >= 30


def _connector_ids(value):
    """Every connector id an example holds: a field `connector` that is text, and the word after
    "connector " in any text (an error report's `detail`)."""
    if isinstance(value, dict):
        for key, item in value.items():
            if key == "connector" and isinstance(item, str):
                yield item
            else:
                yield from _connector_ids(item)
    elif isinstance(value, list):
        for item in value:
            yield from _connector_ids(item)
    elif isinstance(value, str):
        yield from re.findall(r"\bconnector (d[0-9a-z]+)\b", value)


def test_every_connector_id_in_the_examples_has_the_contracts_form():
    # contracts/relay-caller.md, the paired-printer record: `d` and sixteen lowercase
    # hexadecimal digits, the only form the real relay accepts.
    form = re.search(r"`connector` \| string \| The connector id[^|]*: `d` and (\w+) lowercase "
                     r"hexadecimal digits", RELAY.read_text())
    assert form and form.group(1) == "sixteen", "the contract's form of a connector id is read"
    found = []
    for path in sorted((CONTRACTS / "examples").rglob("*.json")):
        found += [(path.name, connector) for connector in _connector_ids(json.loads(path.read_text()))]
    assert len({name for name, _ in found}) >= 9, found
    wrong = [(name, connector) for name, connector in found
             if not re.fullmatch(r"d[0-9a-f]{16}", connector)]
    assert not wrong, wrong


#: A contract with a "To be built" section inside the printer's, as PR-2 writes them: its
#: request headings, its rows and its codes are not yet the code's.
PLANTED = """\
## The printer, from phase 5

### `GET /api/printer` — the printer's status

| `200` | free | the printer object |

### To be built: printer delivery after the first prints

#### `POST /api/printer/print-stop` — stop a print

| `202` | accepted | the printer object |
| `409` | nothing | `delivery.nothing_printing`, `retryable` false |

##### `GET /api/printer/deeper` — a heading below it

### The codes of the printer requests

| `delivery.rate_limited` | a | b | true | |

## The front server's error reports
"""


def test_the_headings_under_to_be_built_are_not_read():
    text = as_built(PLANTED)
    assert "print-stop" not in text and "deeper" not in text
    assert "nothing_printing" not in text
    assert "### `GET /api/printer`" in text
    assert "### The codes of the printer requests" in text
    assert "## The front server's error reports" in text
    assert re.findall(r"^#{3,4} `([A-Z]+) (/api/[^`]+)`", text, re.M) == [("GET", "/api/printer")]


def test_a_to_be_built_table_among_the_requests_at_a_glance_is_not_read():
    planted = ("## The requests at a glance\n\n"
               "| Method | Path | What | Phase |\n|---|---|---|---|\n"
               "| `GET` | `/api/printer` | the printer's status | 5 |\n\n"
               "### To be built: printer delivery after the first prints\n\n"
               "| Method | Path | What | Phase |\n|---|---|---|---|\n"
               "| `POST` | `/api/printer/print-stop` | stop a print | 5 |\n"
               "| `GET` | `/connector.py` | the connector | 5 |\n\n"
               "## Rules for every request\n")
    assert len(contract_requests(planted)) == 3
    assert contract_requests(as_built(planted)) == {("GET", "/api/printer"): "5"}


def test_a_to_be_built_section_at_the_end_is_not_read():
    fenced = "```\n# To be built in a shell comment, no heading\n```\n"
    text = as_built(f"## A\n\n{fenced}one\n\n## To be built: later\n\n### `POST /api/x`\n\ntwo\n")
    assert text == f"## A\n\n{fenced}one\n\n"


def test_the_stand_in_reads_only_the_rows_of_as_built_examples(tmp_path):
    (tmp_path / "printer-free.json").write_text("{}")
    (tmp_path / "README.md").write_text(
        "| [printer-free.json](printer-free.json) | The `200` answer to `GET /api/printer`: "
        "free | 5 |\n"
        "| [printer-free-for-plate.json](../to-be-built/wizard-front/printer-free-for-plate.json)"
        " | The `200` answer to `GET /api/printer`: for a plate | 5 |\n"
        "| [printer-print-stop-accepted.json](printer-print-stop-accepted.json) | The `202` "
        "answer to `POST /api/printer/print-stop` | 5 |\n")
    assert relay_fake.example_answers(tmp_path) == {("printer", "printer-free.json"): (200, {})}


def test_requests_to_be_built_are_not_offered(client):
    answer = open_(client, "POST", "/api/printer/print-stop", data=json.dumps({"print": "j1"}))
    assert (answer.status_code, answer.get_json()["code"]) == (404, "front.no_such_request")


def test_every_printer_example_answer_is_named_in_the_readme():
    named = {file for file, *_rest in ROWS}
    answers = {p.name for p in EXAMPLES.glob("printer-*.json")} - {
        "printer-send-request.json", "printer-pairing-request.json"}
    assert answers == named
