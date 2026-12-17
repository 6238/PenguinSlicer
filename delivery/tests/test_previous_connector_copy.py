"""The printer connector as released (`make previous-connector`, tests/previous_connector/): the
copy imports beside the current package under its own name, and is the code of the commit its
COMMIT file names, with nothing changed but its imports. Unit 2J1 runs it against the new
relay (delivery/tests/test_previous_connector.py)."""

import os

HERE = os.path.dirname(os.path.abspath(__file__))
COPY = os.path.join(HERE, 'previous_connector')


def test_the_copy_imports_under_its_own_name_beside_the_current_package():
    import penguin_delivery_connector.run_loop as current
    import previous_connector.run_loop as previous
    from previous_connector import abilities, relay_client

    assert previous is not current
    assert previous.RunLoop is not current.RunLoop
    assert previous.__name__ == 'previous_connector.run_loop'
    # the connector as released lists neither ability of several printers
    assert 'several_printers' not in abilities.OURS
    assert relay_client.RelayClient.__module__ == 'previous_connector.relay_client'


def test_the_copy_names_its_commit_and_no_import_of_the_current_package():
    with open(os.path.join(COPY, 'COMMIT'), encoding='utf-8') as handle:
        commit = handle.read().strip()
    assert len(commit) == 40 and all(c in '0123456789abcdef' for c in commit)
    for name in os.listdir(COPY):
        if name.endswith('.py'):
            with open(os.path.join(COPY, name), encoding='utf-8') as handle:
                assert 'penguin_delivery_connector' not in handle.read(), name
