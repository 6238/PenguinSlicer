"""A relay client that lists no abilities: it stands for a connector started before a deploy
of the relay that added the abilities it lacks (the design of Thu 2026-12-03, "Old and new
together"; the plan's decision 44).

It is the client as built, its requests sent without the header `X-PenguinSlicer-Abilities`,
and it uses nothing the relay lists: an older connector has no code for the relay's newer
abilities, whatever the relay's answers say. Its version is this one's, since a version decides
nothing.

Only the abilities are the older connector's: the run loop driving it is this one's, as is every
field of every request and answer. What the standing requirement "Deploys" asks of the relay is
that a connector left running across a deploy keeps working with the abilities it has, and that
is what a client listing none tests."""

from penguin_delivery_connector import abilities
from penguin_delivery_connector.relay_client import RelayClient


class NoAbilitiesClient(RelayClient):
    def _headers(self, *, authorized=True):
        headers = super()._headers(authorized=authorized)
        del headers[abilities.HEADER]
        return headers

    def relay_can(self, ability):
        """An older connector knows none of the relay's abilities."""
        return False
