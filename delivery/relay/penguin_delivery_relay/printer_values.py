"""A printer's serial number, IP address and access code, fetched for its screen
(docs/specs/2026-12-15-several-printers-design-details.md, "The three values fetched for a
printer's screen").

Landed by unit 2A of the build before other Onshape groups as a seam: the relay's sync answer
asks `asks_for`, the connector's route `POST /printer/connector/printer-values` hands its body
to `answer`, and the relay's `values_in_hand()` joins `values_in_hand()` here. Each answers as
the code did before the module existed: no ask is held, so a connector's answer is for an ask
this relay does not hold, and no value passes. Unit 2V fills it.
"""


def asks_for(group, connector) -> list:
    """The asks for the three values to put in this connector's next sync answer
    (`values_asked`, a list of `{"ask", "printer"}`). None held: an empty list."""
    return []


def answer(group, connector, body, write_line) -> bool:
    """A connector's answer to an ask (`{"ask", "printer", "values"}` or `{"ask", "printer",
    "missing": true}`): True when this relay held the ask and handed the values to its waiting
    request, False when it holds no such ask (the route answers `404`). No ask is held yet."""
    return False


def values_in_hand() -> frozenset:
    """The three values passing through this module's memory at this moment. None yet."""
    return frozenset()
