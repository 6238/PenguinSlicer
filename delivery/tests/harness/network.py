"""`Network`: the network a connector's computer is on, as the connector asks about it over the
wire. It answers as `FakeNetwork` of connector/tests/outage_fakes.py does, which the Python
connector's own tests use in its place."""

import base64


class Network:
    """`devices` maps an address to what is there: None (nothing), `refused` or `no_route`
    (every port answers so), or the bytes of a certificate: a device whose ports open and which
    shows it. `tools` maps a tool's first word to what it prints. `door` is how the printer
    meets a login: `accepted`, `refused` or `silent`. Each look moves the clock (`advance`) by
    what it would take: a silent port its whole limit."""

    def __init__(self, advance, devices, *, own=None, tools=None, door='accepted'):
        self._advance = advance
        self.devices = dict(devices)
        self.own = own
        self.tools = dict(tools or {})
        self.door = door
        #: The address of every login tried, and the serial number it was to name first.
        self.logins = []

    def answers(self):
        """The answers to the wire's questions about the network, for `Connector`."""
        return {'open_port': self._open_port, 'read_certificate': self._read_certificate,
                'run_tool': self._run_tool, 'login': self._login,
                'own_address': lambda host: {'address': self.own},
                'system_opens': lambda host, port: {'opens': None}}

    def _open_port(self, host, port, timeout):
        there = self.devices.get(host)
        self._advance(timeout if there is None else 0.002)
        if there is None:
            return {'outcome': 'silent'}
        return {'outcome': there if isinstance(there, str) else 'open'}

    def _read_certificate(self, host, port, timeout):
        there = self.devices.get(host)
        self._advance(timeout if there is None else 0.01)
        if isinstance(there, bytes):
            return {'certificate': base64.b64encode(there).decode()}
        return {'outcome': there or 'silent'}

    def _run_tool(self, argv, timeout):
        output = self.tools.get(argv[0])
        if argv[0] == 'ping':
            self._advance(0.003 if output else 2.0)
        return {'output': output}

    def _login(self, host, port, serial, timeout):
        self.logins.append((host, serial))
        return {'login': self.door}
