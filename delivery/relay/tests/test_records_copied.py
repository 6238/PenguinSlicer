"""`records.copied`: a copy that shares nothing with what it copies, plain data or not."""

import copy

import pytest

from penguin_delivery_relay import printer_reading, records


@pytest.mark.parametrize('document', [
    None, {}, {'a': {'b': [1, 2.5, True, None, 'é \ud800']}, 'c': [{'d': []}], '1': 1 << 70},
    {'marks': printer_reading.Seen(), 'at': [1]}], ids=['none', 'empty', 'plain', 'not plain'])
def test_a_copy_is_equal_and_shares_nothing(document):
    made = records.copied(document)
    assert type(made) is type(document)
    if document and 'marks' in document:
        assert vars(made['marks']) == vars(copy.deepcopy(document['marks']))
        assert made['marks'] is not document['marks'] and made['at'] is not document['at']
        return
    assert made == document
    if document:
        made['a']['b'].append(3)
        made['c'][0]['d'].append(4)
        assert document['a']['b'][-1] == 'é \ud800' and document['c'] == [{'d': []}]
