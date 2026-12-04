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
RELAYS: tuple[str, ...] = ('printer_messages',)

#: The abilities the relay hears from a connector: its own, and `print_stop`, which it reads
#: to give a print stop only to a connector that can act on it. `print_stop` joins RELAYS in
#: the same change as the connector's list (tests/test_abilities_together.py holds the two
#: lists equal), which is the connector's half of PR-11.
HEARD: frozenset[str] = frozenset(RELAYS) | {'print_stop'}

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
