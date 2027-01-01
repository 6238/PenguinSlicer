"""Abilities, the relay's side (contracts/connector-relay.md, "Abilities").

Each half of printer delivery says what it can do in one header, on every connector request and
every relay answer: its own abilities, names joined by commas in alphabetical order. No header
means none, and a name the reader does not know is ignored. Each side uses a new thing only when
the other has listed its name; the relay calls a connector out of date when it lists an ability
the connector did not.
"""

#: The header that carries a side's abilities, both ways.
HEADER = 'X-PenguinSlicer-Abilities'

#: The relay's own abilities, listed on every answer. Each pull request that builds one adds its
#: name here.
RELAYS: tuple[str, ...] = ('build_plate', 'camera_picture', 'connection_change',
                           'connection_value_access_code', 'connection_value_address',
                           'fault_codes', 'filament_sources', 'print_stop', 'printer_messages',
                           'printer_values', 'prusa_link', 'prusa_models', 'remove_files',
                           'several_printers', 'warning_answers')

#: The ability a connection change needs, and the ability of each connection value
#: (contracts/connector-relay.md, "A printer that cannot be connected to").
CONNECTION_CHANGE = 'connection_change'
PRUSA_LINK = 'prusa_link'
CONNECTION_VALUES = {'access_code': 'connection_value_access_code',
                     'address': 'connection_value_address',
                     'username': PRUSA_LINK, 'password': PRUSA_LINK}

#: The abilities the relay hears from a connector: its own (it reads `print_stop` to give a
#: print stop only to a connector that can act on it, `remove_files` to name the files to
#: remove only to a connector that removes them, `filament_sources` to let a send choose
#: a source other than the external spool only with a connector that can start from it,
#: `build_plate` to let a plate sliced for another build plate than Textured PEI go only to a
#: connector that names it in the start command, and
#: the three of a connection change to give one only to a connector that takes its values).
HEARD: frozenset[str] = frozenset(RELAYS)

#: The most characters of the header that are read: a connector's list of every name the
#: contract fixes is under a hundred, and a longer header is someone else's.
MAX_HEADER_CHARS = 512


def parse(header: str | None) -> frozenset[str]:
    """The abilities a header lists that the relay knows (HEARD); names it does not know are
    dropped, and only the first `MAX_HEADER_CHARS` characters are read."""
    if not isinstance(header, str):
        return frozenset()
    names = (name.strip() for name in header[:MAX_HEADER_CHARS].split(','))
    return frozenset(name for name in names if name in HEARD)


def write(names) -> str:
    """The header's value for these abilities: alphabetical, joined by commas."""
    return ','.join(sorted(names))
