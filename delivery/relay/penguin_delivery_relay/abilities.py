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
RELAYS: tuple[str, ...] = ('fault_codes', 'print_stop', 'printer_messages')

#: Abilities the relay has built and hears, but does not list yet: each joins RELAYS in the
#: step that joins it with the connector's half, since a relay that lists it calls every
#: connector out of date that does not (`remove_files`, PR-12: T12.1 built the relay's half,
#: T12.3 joins the halves and moves it into RELAYS; `filament_sources`, PR-14: T14.1 built the
#: relay's half, T14.6 joins the halves).
BUILT_NOT_LISTED: tuple[str, ...] = ('filament_sources', 'remove_files')

#: The abilities the relay hears from a connector: its own (it reads `print_stop` to give a
#: print stop only to a connector that can act on it, `remove_files` to name the files to
#: remove only to a connector that removes them, and `filament_sources` to let a send choose
#: a source other than the external spool only with a connector that can start from it).
HEARD: frozenset[str] = frozenset(RELAYS) | frozenset(BUILT_NOT_LISTED)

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
