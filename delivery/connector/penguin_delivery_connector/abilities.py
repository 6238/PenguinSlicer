"""Abilities, the connector's side (contracts/connector-relay.md, "Every request").

Each half of printer delivery says what it can do in one header: the connector on every
request, the relay on every answer, its own abilities as names joined by commas in alphabetical
order. No header means none, and a name the reader does not know is ignored. The connector uses
a new thing only when the relay has listed its name (`RelayClient.relay_can`).

The connector's own list is its own to say: the relay cannot know what code a connector started
before a deploy is running.
"""

#: The header that carries a side's abilities, both ways.
HEADER = 'X-PenguinSlicer-Abilities'

#: The connector's own abilities, listed on every request. Each pull request that builds one
#: adds its name here.
OURS: tuple[str, ...] = ('build_plate', 'camera_picture', 'connection_change',
                         'connection_value_access_code', 'connection_value_address',
                         'fault_codes', 'filament_sources', 'print_stop', 'printer_messages',
                         'printer_values', 'remove_files', 'several_printers',
                         'warning_answers')

#: The most characters of the header that are read: the relay's list of every name the
#: contract fixes is under a hundred, and a longer header is someone else's.
MAX_HEADER_CHARS = 512


def parse(header: str | None) -> frozenset[str]:
    """The abilities a header lists that the connector knows; names it does not know are
    dropped, and only the first `MAX_HEADER_CHARS` characters are read."""
    if not isinstance(header, str):
        return frozenset()
    names = (name.strip() for name in header[:MAX_HEADER_CHARS].split(','))
    return frozenset(name for name in names if name in OURS)


def write(names) -> str:
    """The header's value for these abilities: alphabetical, joined by commas."""
    return ','.join(sorted(names))
