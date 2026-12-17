"""The steps every joined test of printer delivery takes to have a printer to send to, as the
several printers design has them: the printer connector paired through the page's call
(`pair_connector`, a code it offers), then its printer added (`add_printer`, the three values
typed on the page), handed to the connector in a sync answer, checked by the connector and
listed by it at its next sync.

The stand-in printer sits at the PrinterLink seam, so there is no certificate to read and no
login: the connector's check of an addition is given as `APPLIED_CHECK`, which answers as the
real check does for a printer that is there (additions.check_printer's `applied`). Its own
results are tested in the connector's suite (test_connector_additions.py).
"""

from penguin_delivery_connector import additions

from together.stand_in import IDENTITY

#: The three values typed for the stand-in printer: its serial, an address of the loopback,
#: and an access code of the printer's form. Made up; nothing real.
STAND_IN_VALUES = {'serial': IDENTITY['serial'], 'address': '127.0.0.1',
                   'access_code': 'not-a-code'}
#: The stand-in printer as a connector's settings file holds it once added (the fields of
#: config.PrinterSettings but its id and pairing).
STAND_IN_SETTINGS = {'printer_serial': STAND_IN_VALUES['serial'],
                     'printer_ip': STAND_IN_VALUES['address'],
                     'access_code': STAND_IN_VALUES['access_code'], 'printer_model': 'H2S',
                     'name': 'Shop H2S'}
#: The page's addition id of the stand-in printer (`c` and sixteen hexadecimal digits).
ADDITION = 'c00000000000000a1'
#: What the page names the printer connector and the printer.
CONNECTOR_NAME = 'Shop'
PRINTER_NAME = 'Shop H2S'


def APPLIED_CHECK(_host, _ports, _serial, _access_code):  # noqa: N802  (a constant callable)
    """The check of an addition at a printer that is there: `applied`."""
    return additions.APPLIED


def addition_id(number):
    """The `number`th addition id of a test."""
    return f'c{number:016x}'
