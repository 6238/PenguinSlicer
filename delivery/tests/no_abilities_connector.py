"""A connector that lists no abilities: it stands for a connector started before a deploy of the
relay that added the abilities it lacks (the design of Thu 2026-12-03, "Old and new together";
the plan's decision 44).

It is a connector as built whose requests go through `NoAbilitiesSession`: that takes the
header `X-PenguinSlicer-Abilities` off each of them, and off each answer, so the connector uses
nothing the relay lists, as an older connector, which has no code for the relay's newer
abilities, does not. Its version is this one's, since a version decides nothing.

Only the abilities are the older connector's: the main loop is this one's, as is every field of
every request and answer. What the standing requirement "Deploys" asks of the relay is that a
connector left running across a deploy keeps working with the abilities it has, and that is what
a connector listing none tests."""

from penguin_delivery_connector import abilities


class NoAbilitiesSession:
    def __init__(self, session):
        self.session = session

    def _send(self, method, url, headers=None, **kwargs):
        left = {name: value for name, value in (headers or {}).items()
                if name != abilities.HEADER}
        assert len(left) < len(headers or {}), 'the connector listed no abilities by itself'
        answer = self.session._send(method, url, headers=left, **kwargs)
        answer.headers = {name: value for name, value in answer.headers.items()
                          if name != abilities.HEADER}
        return answer
