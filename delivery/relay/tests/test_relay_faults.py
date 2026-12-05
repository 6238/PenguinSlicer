"""The lookup of a printer's codes in its model's fault table (`faults.py`)."""
import pytest

from penguin_delivery_relay import faults

H2S = '0930000A0000001'  # the first three characters name the model's table; the rest invented


@pytest.fixture(autouse=True)
def fresh_tables():
    faults.forget_tables()
    yield
    faults.forget_tables()


# --- print_error_key ---

def test_a_print_error_is_eight_capital_hexadecimal_digits():
    assert faults.print_error_key(0x05008061) == '05008061'
    assert faults.print_error_key(0x0300400C) == '0300400C'


def test_a_print_error_with_the_top_bit_set_is_read_unsigned():
    unsigned = 0x85008061
    assert faults.print_error_key(unsigned) == '85008061'
    assert faults.print_error_key(unsigned - 2 ** 32) == '85008061'


@pytest.mark.parametrize('value', [0, None, '05008061', 5.0, True, [], 2 ** 32, -(2 ** 31) - 1])
def test_no_key_for_0_or_a_value_that_is_not_a_32_bit_integer(value):
    assert faults.print_error_key(value) is None


# --- health_key, level ---

def test_a_health_key_is_orcas_key_not_the_64_bits_printed():
    # module 0x05, module number 0x00, part 0x01; level 1; message code 0x0001.
    assert faults.health_key(0x05000100, 0x00010001) == '0500010000010001'


def test_a_health_key_whose_attr_has_its_reserved_byte_set_and_whose_level_is_above_4():
    assert faults.health_key(0x0500017F, 0x0007000A) == '050001000000000A'


@pytest.mark.parametrize('attr, code', [(None, 1), (1, '2'), (True, 1), (1.5, 1), (-1, 1),
                                        (2 ** 32, 1), (1, -1), (1, 2 ** 32)])
def test_no_health_key_for_values_that_are_not_32_bit_unsigned_integers(attr, code):
    assert faults.health_key(attr, code) is None


@pytest.mark.parametrize('code, expected', [(0x00010001, 1), (0x00040000, 4), (0x0000FFFF, 0),
                                            (0x00050001, 0), (0x00FF0001, 0)])
def test_the_level_is_the_high_half_kept_only_below_5(code, expected):
    assert faults.level(code) == expected


# --- most_serious ---

def entry(attr, code):
    return {'attr': attr, 'code': code}


def test_the_most_serious_is_the_lowest_level_from_1_to_4_and_the_first_of_equals():
    entries = [entry(1, 0x00030001), entry(2, 0x00020001), entry(3, 0x00020002),
               entry(4, 0x00000001)]
    assert faults.most_serious(entries) == (2, 0x00020001)


def test_level_0_comes_last_including_a_level_above_4():
    assert faults.most_serious([entry(1, 0x00000001), entry(2, 0x00070001),
                                entry(3, 0x00040001)]) == (3, 0x00040001)
    assert faults.most_serious([entry(1, 0x00070001), entry(2, 0x00000001)]) == (1, 0x00070001)


def test_an_entry_that_is_not_two_integers_is_passed_over():
    entries = ['0500', None, {'attr': 1}, {'attr': '1', 'code': 0x00010001},
               {'attr': 1, 'code': True}, entry(9, 0x00040001)]
    assert faults.most_serious(entries) == (9, 0x00040001)


@pytest.mark.parametrize('entries', [[], [None, 'x'], None, 'hms', {'attr': 1, 'code': 1}])
def test_nothing_to_choose_gives_none(entries):
    assert faults.most_serious(entries) is None


# --- shown ---

def test_a_key_is_shown_in_groups_of_four():
    assert faults.shown('05008061') == '0500-8061'
    assert faults.shown('0500010000010001') == '0500-0100-0001-0001'


# --- message ---

def test_the_h2s_table_gives_the_printers_words():
    assert faults.message(H2S, '05008061') == (
        'No print plate detected. Please make sure it is placed correctly.')


def test_a_health_key_is_looked_up_in_the_health_table():
    assert faults.message(H2S, '0C00020000010001').startswith('The height measuring laser')


@pytest.mark.parametrize('serial', ['ZZZ0000000', '09', '', None, 93, '../093', '0.3'])
def test_a_serial_that_names_no_table_gives_none(serial):
    assert faults.message(serial, '05008061') is None


def test_a_code_the_table_lacks_gives_none():
    assert faults.message(H2S, '0500FFFF') is None
    assert faults.message(H2S, '0300400000020002') is None
    assert faults.message(H2S, '0500-8061') is None
    assert faults.message(H2S, None) is None


def test_a_code_the_table_holds_with_no_message_gives_none():
    assert faults.message(H2S, '05008030') is None
    assert faults.message(H2S, '0300180000000000') is None


def test_a_line_break_becomes_a_space_and_the_text_is_cut_to_400(monkeypatch):
    monkeypatch.setattr(faults, '_read', lambda prefix: {
        'print_error': {'00000001': 'First line.\nSecond line.\r\nThird.',
                        '00000002': 'x' * 500},
        'health': {}})
    assert faults.message(H2S, '00000001') == 'First line. Second line. Third.'
    assert faults.message(H2S, '00000002') == 'x' * 400


def test_the_table_is_read_once(monkeypatch):
    reads = []
    real = faults._read

    def counting(prefix):
        reads.append(prefix)
        return real(prefix)

    monkeypatch.setattr(faults, '_read', counting)
    assert faults.message(H2S, '05008061')
    assert faults.message(H2S, '0500400E')
    assert faults.message('093OTHER', '0300400C')
    assert faults.message('ZZZ0000', '05008061') is None
    assert faults.message('ZZZ0000', '05008061') is None
    assert reads == ['093', 'ZZZ']


def test_the_stop_keys_are_the_codes_the_h2s_table_words_as_a_cancelling():
    assert faults.STOP_KEYS == frozenset({'0300400C', '0500400E'})
    for key in faults.STOP_KEYS:
        assert 'cancel' in faults.message(H2S, key).lower()


# --- PenguinSlicer's own hints ---

def test_each_hint_is_ours_dated_and_for_a_key_the_tables_hold():
    from penguin_delivery_relay import printer_reading as pr
    assert set(faults.HINTS) == {'05008086'}
    for key, (words, seen) in faults.HINTS.items():
        assert faults.hint(key) == words and words.endswith('.')
        assert seen.startswith(('Mon ', 'Tue ', 'Wed ', 'Thu ', 'Fri ', 'Sat ', 'Sun '))
        assert faults.message(H2S, key) and words not in faults.message(H2S, key)
    fault = pr.Fault(key='05008086', kind='print_error', code_shown='0500-8086',
                     message=faults.message(H2S, '05008086'))
    assert fault.as_object()['hint'] == 'This can also mean that something is still on the plate.'
    plain = pr.Fault(key='05008061', kind='print_error', code_shown='0500-8061', message=None)
    assert 'hint' not in plain.as_object()
    assert faults.hint(None) is None and faults.hint('05008061') is None
