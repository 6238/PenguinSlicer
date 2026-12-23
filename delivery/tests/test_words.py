"""The words (README-details.md, "The words"): no sentence of printer delivery that a user or
an administrator reads says "student", "mentor" or "team", in any case. The terms of the
plan name them the user and the administrator, and the users who share a printer a group.
Nor does one say the words of before the connector's rename (the contracts' list
NOT_THE_CONNECTORS_WORDS: "daemon", "the PenguinSlicer program", "PenguinSlicer's printer
program", or that the computer is beside, next to, near, close to, by or at the printer);
it says "the printer connector" and "the computer running the printer connector", which is
on the same network as the printer.

Held three ways: every error code's sentence and remedy and every stage's label; every
string written in printer delivery's code (each line the connector prints, its screen and its
`pair` text, every error report and every log line is built from them; a docstring is not
a sentence anyone is shown, and is left to review, but for a module's docstring that its
`--help` prints); and every line a connector's run loop
writes to its screen in any test of the suite (tests/secret_guard.py, at each test's end).
The sentences of the codes the page's example files carry are the example files'."""

import ast
import json
import os
import pathlib
import re
import shutil

import pytest

from penguin_delivery_relay import deliveries, errors, printer_reading
from secret_guard import NOT_THE_CONNECTORS_WORDS, _check_user_words

DELIVERY = os.path.normpath(os.path.join(os.path.dirname(__file__), '..'))
EXAMPLES = os.path.normpath(os.path.join(DELIVERY, '..', 'contracts', 'examples'))
#: "team" is refused everywhere: the service's words name PenguinSlicer developers
#: (contracts/error-report.md).
OLD_WORDS = re.compile(r'student|mentor|team|\b(?:'
                       + '|'.join(NOT_THE_CONNECTORS_WORDS) + r')\b', re.IGNORECASE)
#: The code a user or an administrator meets: the two halves, the together run and the
#: simulated printer, which print to a person's screen by hand.
CODE_FOLDERS = ('relay/penguin_delivery_relay', 'connector/penguin_delivery_connector',
                'together', 'simulator', 'scripts')


def strings_in(path):
    """Every string constant written in a Python file but its docstrings, with its line. A
    file that names `__doc__` (a command whose `--help` prints it, `description=__doc__`)
    shows its module's docstring to a person: that one is read too."""
    with open(path, encoding='utf-8') as handle:
        source = handle.read()
    tree = ast.parse(source, filename=path)
    shows_its_docstring = any(isinstance(node, ast.Name) and node.id == '__doc__'
                              for node in ast.walk(tree))
    docstrings = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Module) and shows_its_docstring:
            continue
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef,
                             ast.AsyncFunctionDef)):
            body = getattr(node, 'body', [])
            if body and isinstance(body[0], ast.Expr) and isinstance(
                    getattr(body[0], 'value', None), ast.Constant):
                docstrings.add(id(body[0].value))
    for node in ast.walk(tree):
        if (isinstance(node, ast.Constant) and isinstance(node.value, str)
                and id(node) not in docstrings):
            yield node.lineno, node.value


def code_files():
    for folder in CODE_FOLDERS:
        root = os.path.join(DELIVERY, folder)
        for current, folders, files in os.walk(root):
            folders[:] = [f for f in folders if f not in ('tests', '__pycache__')]
            for name in sorted(files):
                if name.endswith('.py'):
                    yield os.path.join(current, name)


def test_no_string_in_printer_deliverys_code_says_the_old_words():
    found = [f'{os.path.relpath(path, DELIVERY)}:{line}: {text!r:.80}'
             for path in code_files() for line, text in strings_in(path)
             if OLD_WORDS.search(text)]
    assert found == []


RUST_FOLDER = os.path.join(DELIVERY, 'connector-rust', 'src')
#: A comment, a character, or a string of Rust, in the order they are met.
RUST_PIECE = re.compile(r"""//[^\n]*|/\*.*?\*/|'(?:\\.[^']*|[^'\\])'"""
                        r'''|r(?P<hashes>#*)"(?P<raw>.*?)"(?P=hashes)|"(?P<text>(?:\\.|[^"\\])*)"''',
                        re.DOTALL)


def rust_strings_in(path):
    """Every string written in a Rust file but its tests', which end the file, with its line."""
    with open(path, encoding='utf-8') as handle:
        source = re.split(r'^#\[cfg\(test\)\]\n(?:pub(?:\(crate\))? )?mod \w+ \{', handle.read(),
                          flags=re.MULTILINE)[0]
    for piece in RUST_PIECE.finditer(source):
        text = piece['text'] if piece['text'] is not None else piece['raw']
        if text is not None:
            yield source.count('\n', 0, piece.start()) + 1, re.sub(r'\\\n\s*', '', text)


def rust_files():
    """The Rust connector's, without its tests and the test build's own."""
    for path in sorted(pathlib.Path(RUST_FOLDER).rglob('*.rs')):
        parts = path.relative_to(RUST_FOLDER).with_suffix('').parts
        if not {'tests', 'fakes', 'wire', 'recorder', 'connector-test-build'} & set(parts):
            yield str(path)


def test_no_string_of_the_rust_connector_says_what_the_python_ones_may_not():
    refused = (OLD_WORDS, NOT_THE_CONNECTORS_SCREEN, RELAY_WORD)
    found = [f'{os.path.relpath(path, DELIVERY)}:{line}: {text!r:.90}'
             for path in rust_files() for line, text in rust_strings_in(path)
             if any(words.search(text) for words in refused)]
    assert found == []


def test_the_scan_of_rust_reads_strings_and_leaves_comments_and_tests(tmp_path):
    planted = tmp_path / 'planted.rs'
    planted.write_text('// "a mentor"\n'
                       "const A: char = '\"';  // the \"team\"\n"
                       'say("ask your \\\n        team \\"now\\"");\n'
                       'say(r#"the "relay" said"#);\n'
                       '#[cfg(test)]\nmod tests {\n    say("a mentor");\n}\n', encoding='utf-8')
    assert list(rust_strings_in(planted)) == [(3, 'ask your team \\"now\\"'),
                                              (5, 'the "relay" said')]


#: The connector's own screen and its help name it "the printer connector": never "this
#: program" or "the running program", and never a kind of network ("School networks").
NOT_THE_CONNECTORS_SCREEN = re.compile(r'\bprogram\b|\b(?:school|shop) networks?\b',
                                       re.IGNORECASE)


def test_no_string_of_the_connector_says_program_or_a_kind_of_network():
    found = [f'{os.path.relpath(path, DELIVERY)}:{line}: {text!r:.80}'
             for path in code_files() if path.startswith(CONNECTOR_FOLDER + os.sep)
             for line, text in strings_in(path) if NOT_THE_CONNECTORS_SCREEN.search(text)]
    assert found == []


def test_the_connectors_screen_check_refuses_program_and_a_kind_of_network():
    for text in ('This program is already paired', "this program's id: ",
                 ' minutes. The running program offers',
                 '(School networks usually block the broadcast', 'on the shop network'):
        assert NOT_THE_CONNECTORS_SCREEN.search(text), text
    for text in ('Many networks do not pass on the announcement a printer makes',
                 'The printer connector offers it to PenguinSlicer', 'programme'):
        assert not NOT_THE_CONNECTORS_SCREEN.search(text), text


def test_the_old_words_of_the_connector_are_refused_and_its_new_words_are_not(tmp_path):
    for text in ('Start the daemon.', 'the computer beside the printer',
                 'No computer beside a printer is showing that code right now.',
                 'The PenguinSlicer program has not finished pairing.',
                 "PenguinSlicer's printer program 1.0", 'Keep the router beside it.',
                 'Two daemons', 'Run the printer connector on a computer next to the printers.',
                 'Keep the laptop near a printer.', 'Restart the computer by the printer.',
                 'Restart the computer that sits close to your 3D printer.',
                 'The printer connector at the printer stopped.'):
        assert OLD_WORDS.search(text), text
    for text in ('Cannot reach Shop H2S. The printer connector is running, but the printer is '
                 'not responding to it.',
                 'Check that the computer running the printer connector is on and online.',
                 'Pairing is not finished. The printer connector has not connected yet.',
                 'Put the part beside its twin.', 'beside the plate',
                 'Ask someone at the printer to resume or cancel the paused print.',
                 "Look at the printer's screen, as reported by the printer."):
        assert not OLD_WORDS.search(text), text
    # Python's thread flag is code, not a string: the scan never reads it.
    planted = tmp_path / 'planted.py'
    planted.write_text('import threading\n'
                       'threading.Thread(target=print, daemon=True)\n'
                       'say("Start the daemon.")\n', encoding='utf-8')
    assert [text for _line, text in strings_in(str(planted))
            if OLD_WORDS.search(text)] == ['Start the daemon.']


#: The relay, in a sentence an administrator reads: the connector's screen, its `--help` and its
#: failure reasons name it as printer delivery's guide names it for a person, PenguinSlicer.
RELAY_WORD = re.compile(r'\brelay\b', re.IGNORECASE)
CONNECTOR_FOLDER = os.path.join(DELIVERY, 'connector', 'penguin_delivery_connector')


def test_no_sentence_of_the_connector_names_the_relay():
    """Every string of the connector's code but its docstrings: each line it prints and each
    failure reason it sends is built from them (batch printer-closing-leftovers)."""
    found = [f'{os.path.relpath(path, DELIVERY)}:{line}: {text!r:.80}'
             for path in code_files() if path.startswith(CONNECTOR_FOLDER + os.sep)
             for line, text in strings_in(path) if RELAY_WORD.search(text)]
    assert found == []


def test_the_scan_finds_a_planted_relay_but_not_a_field_name(tmp_path):
    planted = tmp_path / 'planted.py'
    planted.write_text('def f(e):\n'
                       '    note(relay_host="x")\n'
                       '    return f"the Relay refused: {e}"\n', encoding='utf-8')
    assert [text for _line, text in strings_in(str(planted))
            if RELAY_WORD.search(text)] == ['the Relay refused: ']


def test_the_scan_finds_a_planted_word(tmp_path):
    """The scan above reads f-strings, plain strings and strings inside calls, and leaves
    docstrings alone."""
    planted = tmp_path / 'planted.py'
    planted.write_text('"""A docstring may name the FRC team."""\n'
                       'def f(name):\n'
                       '    """Nor this, the team\'s."""\n'
                       '    print(f"ask your Team: {name}")\n'
                       '    return say("a mentor", "x")\n', encoding='utf-8')
    found = sorted(text for _line, text in strings_in(str(planted)) if OLD_WORDS.search(text))
    assert found == ['a mentor', 'ask your Team: ']


def test_team_is_refused_everywhere():
    assert OLD_WORDS.search('Tell the PenguinSlicer team what you were doing when it happened.')
    assert OLD_WORDS.search('Tell your team.')
    assert not OLD_WORDS.search('Tell PenguinSlicer developers what you were doing when it '
                                'happened.')


def test_the_scan_reads_a_module_docstring_that_help_shows(tmp_path):
    """A command whose `--help` prints its module's docstring (`description=__doc__`) shows
    that docstring to a person: the scan reads it."""
    planted = tmp_path / 'command.py'
    planted.write_text('"""Run the printer for your team."""\n'
                       'import argparse\n'
                       'def main():\n'
                       '    """Not shown."""\n'
                       '    argparse.ArgumentParser(description=__doc__)\n', encoding='utf-8')
    found = [text for _line, text in strings_in(str(planted)) if OLD_WORDS.search(text)]
    assert found == ['Run the printer for your team.']


def test_no_code_sentence_remedy_or_stage_label_says_the_old_words():
    texts = [code.message for code in errors.CODES.values()]
    texts += [code.remedy for code in errors.CODES.values()]
    texts += list(deliveries.STAGE_LABELS.values())
    texts += [row.words for row in printer_reading.STAGES.values()]
    texts.append(errors.AT_THE_PRINTER)
    assert texts and [t for t in texts if OLD_WORDS.search(t)] == []


#: "shop network" and any other kind of network go: a sentence says "its network" (or "the
#: network of ...").
KIND_OF_NETWORK = re.compile(r'\b(?!(?:its|the|a|same)\b)\w+ network\b', re.IGNORECASE)


def test_no_code_sentence_or_remedy_names_a_kind_of_network():
    texts = [code.message for code in errors.CODES.values()]
    texts += [code.remedy for code in errors.CODES.values()]
    assert [t for t in texts if KIND_OF_NETWORK.search(t)] == []
    assert KIND_OF_NETWORK.search('on the shop network')
    assert KIND_OF_NETWORK.search('the school network')
    assert not KIND_OF_NETWORK.search('switched on and on its network')
    assert not KIND_OF_NETWORK.search('connected to the same network as the computer')


CONTRACTS = os.path.normpath(os.path.join(DELIVERY, '..', 'contracts'))


def services_words():
    """The two sentences of contracts/error-report.md's table "The service's words"."""
    with open(os.path.join(CONTRACTS, 'error-report.md'), encoding='utf-8') as handle:
        text = handle.read()
    section = text.split("## The service's words", 1)[1].split('\n## ', 1)[0]
    return dict(re.findall(r'^\| `(message|remedy)` \| (.+?) \|$', section, re.MULTILINE))


def test_a_request_too_large_is_a_failure_of_the_service_in_the_services_words():
    """contracts/error-report.md, "Printer delivery's": `delivery.request_too_large` is the one
    code of printer delivery that is a failure of the service, so it carries exactly the
    service's words."""
    words = services_words()
    assert set(words) == {'message', 'remedy'}
    report = errors.report_for_code('delivery.request_too_large')
    assert (report['message'], report['remedy']) == (words['message'], words['remedy'])


#: contracts/error-report.md, "What a user never reads": the word "request" in any sense.
REQUEST_WORD = re.compile(r'\brequests?\b', re.IGNORECASE)


def test_no_code_sentence_or_remedy_says_request():
    texts = [(code_name, code.message) for code_name, code in errors.CODES.items()]
    texts += [(code_name, code.remedy) for code_name, code in errors.CODES.items()]
    assert [t for t in texts if REQUEST_WORD.search(t[1])] == []


def template(message):
    """A code's sentence as a pattern: each figure any text, each optional part either way."""
    def literal(text):
        parts = re.split(r'\{\w+\}', text)
        return '.+?'.join(re.escape(part) for part in parts)

    pattern, at = '', 0
    for match in errors._OPTIONAL_RE.finditer(message):
        pattern += literal(message[at:match.start()])
        pattern += f'(?:{literal(match.group(1))}|{literal(match.group(2) or "")})'
        at = match.end()
    return re.compile(literal(message[at:]).join([pattern, '']) + r'\Z')


def reports_in(value):
    if isinstance(value, dict):
        if isinstance(value.get('code'), str) and value['code'].startswith('delivery.') \
                and 'remedy' in value:
            yield value
        for inner in value.values():
            yield from reports_in(inner)
    elif isinstance(value, list):
        for inner in value:
            yield from reports_in(inner)


#: A refusal past a rate limit: its sentence names the request and its remedy the wait, both
#: built for each request by the contract's Relay (service.py, `_limited`), and each is
#: compared whole with its example file in relay/tests/test_relay_service.py.
PER_REQUEST = {'delivery.rate_limited'}


def example_reports():
    folder = os.path.join(EXAMPLES, 'wizard-front')
    for name in sorted(os.listdir(folder)):
        if not name.endswith('.json'):
            continue
        with open(os.path.join(folder, name), encoding='utf-8') as handle:
            for report in reports_in(json.load(handle)):
                if report['code'] not in PER_REQUEST:
                    yield name, report


def test_the_example_files_carry_reports_of_printer_delivery():
    assert len({report['code'] for _name, report in example_reports()}) >= 15


@pytest.mark.parametrize('name, report', list(example_reports()),
                         ids=lambda value: value if isinstance(value, str) else '')
def test_each_codes_sentences_that_an_example_file_carries_equal_the_files(name, report):
    # The code's own pair of sentences, or one of its variants (errors.VARIANTS), as
    # report_for_code gives them: an example may show any variant the code is raised with.
    code = errors.CODES[report['code']]
    pairs = [(code.message, code.remedy), *errors.VARIANTS.get(report['code'], {}).values()]
    assert any(template(message).match(report['message']) and template(remedy).match(report['remedy'])
               for message, remedy in pairs), (name, report['message'], report['remedy'])
    assert not OLD_WORDS.search(report['message'] + report['remedy'])


#: contracts/scripts/check_user_words.py, which holds every example's message and remedy, of
#: any component's code, to the contract's words and refuses the words of before the
#: connector's rename in each of them.
CHECK_USER_WORDS = _check_user_words()
REPOSITORY = os.path.normpath(os.path.join(DELIVERY, '..'))


def test_the_contracts_examples_hold_none_of_the_old_words():
    assert CHECK_USER_WORDS.check(pathlib.Path(REPOSITORY)) == []


def _check_no_old_name():
    """contracts/scripts/check_no_old_name.py, the standing check that the printer
    connector's name of before its rename is in no tracked file, run wherever
    check_user_words.py is."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        'check_no_old_name',
        os.path.join(REPOSITORY, 'contracts', 'scripts', 'check_no_old_name.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


NO_OLD_NAME = _check_no_old_name()


def test_no_tracked_file_holds_the_connectors_name_of_before_the_rename():
    assert NO_OLD_NAME.check(pathlib.Path(REPOSITORY)) == []


def test_the_check_of_the_old_name_fails_on_each_name_it_plants():
    assert NO_OLD_NAME.self_test() == []


def test_the_contracts_check_refuses_a_planted_old_word_in_a_front_example(tmp_path):
    """A front server's example, which no test of printer delivery's codes reads, saying the
    computer is beside the printer is refused by the contracts' own check."""
    shutil.copytree(os.path.join(REPOSITORY, 'contracts'), tmp_path / 'contracts')
    shutil.copytree(os.path.join(REPOSITORY, 'wizard', 'src'), tmp_path / 'wizard' / 'src')
    planted = tmp_path / 'contracts' / 'examples' / 'wizard-front' / 'printer-delivery-unknown.json'
    report = json.loads(planted.read_text(encoding='utf-8'))
    assert report['code'] == 'front.delivery_unknown'
    report['remedy'] = 'Ask the computer beside the printer.'
    planted.write_text(json.dumps(report), encoding='utf-8')
    faults = CHECK_USER_WORDS.check(tmp_path)
    assert len(faults) == 1, faults
    assert "the old words 'computer beside'" in faults[0]


def test_the_contracts_check_refuses_a_planted_word_in_a_hint_and_the_relays_hint_is_the_examples(
        tmp_path):
    """PenguinSlicer's own hint beside a printer's fault is a sentence a user reads: held to
    the same words as an error report's, and the relay's table gives the example's words."""
    from penguin_delivery_relay import faults
    name = 'printer-waiting-with-hint.json'
    example = json.loads((pathlib.Path(REPOSITORY) / 'contracts' / 'examples' / 'wizard-front'
                          / name).read_text(encoding='utf-8'))
    fault = example['printer']['current']['printer_fault']
    assert fault['hint'] == faults.hint('05008086')
    shutil.copytree(os.path.join(REPOSITORY, 'contracts'), tmp_path / 'contracts')
    shutil.copytree(os.path.join(REPOSITORY, 'wizard', 'src'), tmp_path / 'wizard' / 'src')
    fault['hint'] = 'Look in the scratch folder on the computer beside the printer.'
    (tmp_path / 'contracts' / 'examples' / 'wizard-front' / name).write_text(
        json.dumps(example), encoding='utf-8')
    found = CHECK_USER_WORDS.check(tmp_path)
    assert len(found) == 2 and all('the hint of 0500-8086' in f for f in found), found
