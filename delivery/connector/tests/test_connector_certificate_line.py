"""The line `printer_certificate` never carries a printer's whole serial number (README-details.md,
"The serial check"): a printer's whole serial never reaches the server, only its last four
characters. The connector reduces, before the line leaves it, any part of the issuer's name that
is the printer's serial number to `<serial ending XXXX>`, and says in the line's text that it
did; an issuer that names no serial number is kept as it is."""

import ssl

from outage_fakes import SERIAL, make_looking
from penguin_delivery_connector import certificate
from penguin_delivery_connector import config as config_module
from simulator.printer import _make_certificate

SIM_SERIAL = '0930SIM00000002'


def looking_for(serial):
    config = config_module.ConnectorConfig(printer_ip='192.168.1.40', printer_serial=serial,
                                           access_code='OLDCODE1', connector_id='d3f8a61c09b27e450')
    return make_looking(lambda: 0.0, config=config)


def told(serial, found):
    looker, notes = looking_for(serial)
    looker.certificate(8883, found)
    [(kind, text, fields)] = [note for note in notes.notes if note[0] == 'printer_certificate']
    return kind, text, fields


def test_the_simulated_printers_self_signed_certificate_is_told_with_its_serials_last_four_only(tmp_path):
    cert, _key = _make_certificate(str(tmp_path), SIM_SERIAL)
    with open(cert, encoding='ascii') as handle:
        found = certificate.read(ssl.PEM_cert_to_DER_cert(handle.read()))
    assert found.issuer == SIM_SERIAL          # self-signed: its issuer is its subject
    _kind, text, fields = told(SIM_SERIAL, found)
    assert SIM_SERIAL not in text and SIM_SERIAL not in repr(fields)
    assert fields['issuer'] == '<serial ending 0002>' and fields['serial_end'] == '0002'
    assert 'issuer <serial ending 0002> (reduced: it held the serial number)' in text


def test_an_issuer_holding_the_serial_among_other_words_keeps_the_other_words():
    found = certificate.Certificate(common_name=SERIAL, issuer=f'Device {SERIAL.lower()} CA',
                                    key_digest='f318048e4c98f94b')
    _kind, text, fields = told(SERIAL, found)
    assert fields['issuer'] == f'Device <serial ending {SERIAL[-4:]}> CA'
    assert SERIAL.lower() not in text.lower().replace(f'<serial ending {SERIAL[-4:].lower()}>', '')
    assert '(reduced: it held the serial number)' in text


def test_an_issuer_naming_no_serial_is_kept_as_it_is():
    found = certificate.Certificate(common_name=SERIAL, issuer='BBL CA', key_digest='f318048e4c98f94b')
    _kind, text, fields = told(SERIAL, found)
    assert fields['issuer'] == 'BBL CA'
    assert 'issuer BBL CA, key f318048e4c98f94b' in text and 'reduced' not in text


def test_the_reduction_looks_for_the_configured_serial_and_the_certificates_own():
    assert certificate.reduced_issuer('X 0930SIM00000002', ['0930sim00000002']) == (
        'X <serial ending 0002>', True)
    assert certificate.reduced_issuer('', [SERIAL]) == ('', False)
    # a value too short to be a serial number is never looked for
    assert certificate.reduced_issuer('BBL CA', ['CA', None, '']) == ('BBL CA', False)


def test_how_each_port_is_secured_is_told_once_per_change_and_names_nothing(tmp_path):
    """`printer_tls`: the TLS version, the cipher and the certificate's form, for the port."""
    cert, _key = _make_certificate(str(tmp_path), SIM_SERIAL)
    with open(cert, encoding='ascii') as handle:
        found = certificate.read(ssl.PEM_cert_to_DER_cert(handle.read()))

    class Secure:
        def version(self):
            return 'TLSv1.3'

        def cipher(self):
            return ('TLS_AES_256_GCM_SHA384', 'TLSv1.3', 256)

    form = certificate.secure_form(Secure(), found)
    assert form == {'tls_version': 'TLSv1.3', 'cipher': 'TLS_AES_256_GCM_SHA384',
                    'certificate_version': 3, 'key_type': 'RSA 2048'}
    looker, notes = looking_for(SIM_SERIAL)
    for port, said in (('status', form), ('status', form), ('file', form), ('status', {**form, 'cipher': 'X'}),
                       ('file', form)):
        looker.secured(port, said)
    told_of = [note for note in notes.notes if note[0] == 'printer_tls']
    assert [(fields['port'], fields['cipher']) for _kind, _text, fields in told_of] == [
        ('status', form['cipher']), ('file', form['cipher']), ('status', 'X')]
    assert SIM_SERIAL not in repr(told_of) and '192.168.1.40' not in repr(told_of)
