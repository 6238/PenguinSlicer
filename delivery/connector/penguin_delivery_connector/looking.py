"""The looking thread: the probe, the search, following, the announcement, the file of the
last connection and a connection change, each on a thread of its own so that the run loop
goes on syncing while the connector looks at the network (README-details.md, "A printer
that cannot be connected to").

The run loop calls `tick()` at each of its own ticks; `tick` decides what is due and hands
at most one piece of work to the looking thread (`executor.submit`), never two at a time:
a connection change first, then the file of the last connection, an announcement, the probe
and, after it when due, the search. The printer library's thread calls `on_connection` and
`heard`, which only record (outage.py). What travels in the sync is `snapshot_keys()`.

**Following.** A device at another address that passes the serial check is the paired
printer: the connector writes the address to its settings, moves its standing connection
there (logging in with the access code it has), notes `printer_followed` and says so on its
screen. An address that fails the check is noted (`printer_follow_refused`) and shown to
nobody, since nobody can act on it. An announcement alone moves nothing: it is not signed,
so its address is put through the serial check first.
"""

import socket
import threading

from penguin_delivery_connector import certificate as certificate_module
from penguin_delivery_connector import connection_change as change_module
from penguin_delivery_connector import connection_check
from penguin_delivery_connector import last_connection
from penguin_delivery_connector import observe
from penguin_delivery_connector import outage as outage_module
from penguin_delivery_connector import printer as printer_module
from penguin_delivery_connector import telling as telling_module

#: How a printer came to the address the connector uses.
TYPED, DISCOVERED, ENTERED, SEARCHED = 'typed', 'discovered', 'entered', 'searched'

#: The connector's screen when it followed the printer: the design's sentence for the
#: printer details, word for word, with the time of day.
FOLLOWED_LINE = ("The printer's IP address changed from {before} to {after} at {at}. "
                 "PenguinSlicer found the printer by its serial number and reconnected.")


class Inline:
    """Runs the work at once on the caller's thread (the tests')."""

    def submit(self, fn):
        fn()


class LookingThread:
    """One worker thread for the looking, made when first needed (`run`)."""

    def __init__(self):
        self._thread = None

    def submit(self, fn):
        thread = threading.Thread(target=fn, name='looking', daemon=True)
        self._thread = thread
        thread.start()


class Searcher:
    """One search of the computer's network for every printer whose outage asks for one (the
    several printers design: the search looks for each printer's serial in turn on one pass
    of the network). Each printer's Looking registers here; the Looking whose search falls due
    runs the pass, for itself and every other printer out of reach whose search is due, and
    hands each its share of the result."""

    def __init__(self):
        self._lock = threading.Lock()
        self.lookings = []

    def register(self, looking):
        with self._lock:
            if looking not in self.lookings:
                self.lookings.append(looking)

    def unregister(self, looking):
        with self._lock:
            if looking in self.lookings:
                self.lookings.remove(looking)

    def search(self, asking, addresses):
        """The pass for `asking` and every other printer out of reach in a case that calls
        for a search, whether or not its own search has fallen due yet: (asking's result,
        [(looking, its result)] for the others)."""
        with self._lock:
            others = [lk for lk in self.lookings
                      if lk is not asking and lk.outage.active
                      and lk.outage.case in outage_module.SEARCHED_IN]
        serials = [asking.config.printer_serial] + [lk.config.printer_serial for lk in others]
        found = observe.search_many(asking.tools, addresses, serials,
                                    port=asking.ports.get('mqtt') or observe.STATUS_PORT,
                                    limit_s=asking.settings.search_limit_s)
        return found[0], list(zip(others, found[1:]))


class Looking:
    """`config` the printer's settings (config.PrinterSettings: its address, serial and access
    code are read afresh each time); `link` the PrinterLink (`ip`, `move_to`,
    `use_access_code`); `telling` says everything (telling.py; for one printer of several,
    telemetry.PrinterTelling, so each note names the printer); `tools` observe.Tools;
    `outage` outage.Outage; `save_settings(config)` writes the settings file (the one
    writer's `save_entry`); `last_path` the file of the last connection; `connector_id` for
    the digests; `os_name` telemetry's `os`; `listener` the announcement's listener (None:
    none); `printer_id()` the printer's id, which a connection change names (None: the serial,
    as before ids); `searcher` the one search of every printer (None: this printer's own)."""

    def __init__(self, config, link, telling, *, tools, outage, clock, wall,
                 executor=None, save_settings=None, last_path=None, connector_id='',
                 os_name='', ports=None, listener=None, login=None, found_by=None,
                 found_at=None, add_secret=None, printer_id=None, searcher=None):
        self.config = config
        self.printer_id = printer_id or (lambda: None)
        self.searcher = searcher
        if searcher is not None:
            searcher.register(self)
        self.link = link
        self.telling = telling
        self.tools = tools
        self.outage = outage
        self.settings = outage.settings
        self.clock = clock
        self.wall = wall
        self.executor = executor or Inline()
        self.save_settings = save_settings
        self.last_path = last_path
        self.connector_id = connector_id
        self.os_name = os_name
        self.ports = ports or {}
        self.listener = listener
        #: The login of an access code's try, `connection_check.mqtt_login`'s form.
        self.login = login or connection_check.mqtt_login
        self.found_by = found_by or TYPED
        #: When the connector took its address (`clock`), for `entered` and `searched`.
        self.found_at = found_at
        more = add_secret or (lambda code: None)

        def secret(code):
            # The screen and the log file (telling.py), and whatever `run` adds: telemetry
            # and the printer's messages.
            told = getattr(telling, 'add_secret', None)
            if told is not None:
                told(code)
            more(code)

        # A change names the printer by its id (the several printers design); one of a
        # printer that has none yet names it by its serial, as before ids.
        self.changes = change_module.Changes(
            serial=lambda: self.printer_id() or self.config.printer_serial, add_secret=secret,
            note=self._tell, clock=clock, kept_s=self.settings.change_kept_s)
        self._lock = threading.Lock()
        self._busy = False
        self._heard = False
        self._written_at = None
        self._file = last_connection.load(last_path) if last_path else None
        self._facts_this_connection = False
        self._announced = []
        #: Each port's connection form as last told (`secured`).
        self._secure_said = {}
        self._watch = None
        self._printer_answered = False
        #: Another printer's pass searched for this one before its own search fell due.
        self._shared_search = False
        #: Bumped at each following and each change's result, beside the outage's.
        self.version = 0

    def _tell(self, kind, text, /, **fields):
        self.telling.note(kind, text, **fields)

    # -- from the printer library's thread ---------------------------------------------------

    def on_connection(self, kind, **facts):
        """The printer library's facts about its connection (PrinterLink.on_connection)."""
        if kind == 'attempting':
            self.outage.attempting()
        elif kind == 'failed':
            took_ms = facts.get('took_ms')
            self.outage.failed(facts.get('reason') or 'other',
                               None if took_ms is None else took_ms / 1000)
        elif kind == 'connected':
            self.outage.connected()
            with self._lock:
                self._facts_this_connection = False
        elif kind == 'lost':
            self.outage.lost()

    def heard(self):
        """A message from the printer arrived (PrinterLink.on_document)."""
        self.outage.heard()
        with self._lock:
            self._heard = True

    def other_serial(self, _port, error):
        """The standing connection's serial check failed (certificate.CheckedContext)."""
        self.outage.other_serial(getattr(error, 'serial_end', None))

    def certificate(self, port, found):
        """A working connection's certificate (certificate.CheckedContext). The issuer's name
        is told with any whole serial number in it reduced to its last four characters
        (`certificate.reduced_issuer`), before the line reaches the log file or telemetry."""
        issuer, reduced = certificate_module.reduced_issuer(
            found.issuer, [self.config.printer_serial, found.common_name])
        said = f'{issuer} (reduced: it held the serial number)' if reduced else (issuer or 'none')
        self._tell('printer_certificate',
                   f'printer_certificate: port {port}, serial ending {found.serial_end}, '
                   f'issuer {said}, key {found.key_digest}',
                   port=port, serial_end=found.serial_end, issuer=issuer or None,
                   key_digest=found.key_digest)

    def secured(self, port, form):
        """The form of a working connection (certificate.secure_form): the note `printer_tls`,
        once for each port and again only when it changed. It names no serial number and no
        address."""
        if self._secure_said.get(port) == form:
            return
        self._secure_said[port] = dict(form)
        self._tell('printer_tls', 'printer_tls: ' + ', '.join(
            f'{name} {value}' for name, value in {'port': port, **form}.items()),
            port=port, **form)

    def announced(self, seen):
        """An announcement heard on the network (the listener's thread): `{serial, model,
        name, ip}`."""
        with self._lock:
            self._announced.append(seen)
            del self._announced[:-8]

    # -- the run loop's tick -----------------------------------------------------------------

    def tick(self):
        """Decide what is due, and hand at most one piece of work to the looking thread."""
        self.outage.tick()
        self._listen_while_out()
        with self._lock:
            if self._busy:
                return
            work = self._next_work()
            if work is None:
                return
            self._busy = True

        def run():
            try:
                work()
            except Exception as error:      # noqa: BLE001  (the looking never stops the loop)
                self.telling.note_error('other', error)
            finally:
                with self._lock:
                    self._busy = False

        self.executor.submit(run)

    def _next_work(self):
        if self.outage.take_answered():
            self._printer_answered = True
        step = self.changes.work(printer_answered=self._printer_answered)
        if step is not None:
            self._printer_answered = False
            return lambda: self._try(*step)
        if self._heard and self._file_due():
            self._heard = False
            return self._write_file
        if self._announced:
            seen = self._announced.pop(0)
            return lambda: self._announcement(seen)
        if self.outage.probe_due():
            return self._probe
        if self.outage.search_due():
            if self._shared_search:
                self._shared_search = False
                self.outage.take_search(None)       # done already, by another printer's pass
                return None
            return self._search
        return None

    def _listen_while_out(self):
        if self.listener is None:
            return
        if self.outage.active:
            self.listener.start(self.announced)
        else:
            self.listener.stop()

    # -- the file of the last connection -------------------------------------------------------

    def _file_due(self):
        if not self.last_path:
            return False
        if not self._facts_this_connection:
            return True
        return (self._written_at is None
                or self.clock() - self._written_at >= self.settings.last_connection_every_s)

    def _write_file(self):
        now_wall = self.wall()
        if not self._facts_this_connection:
            facts = observe.network_facts(self.tools, self.link.ip, with_ping=False,
                                          printer_answered=True)
            if facts.printer_mac is None and self._file is not None \
                    and self._file.get('printer_address') == self.link.ip:
                facts.printer_mac = self._file.get('printer_mac')
            last_connection.save(self.last_path, at=now_wall, by=last_connection.RUN,
                                 facts=facts, printer_address=self.link.ip)
            self._file = last_connection.load(self.last_path)
            with self._lock:
                self._facts_this_connection = True
        else:
            data = last_connection.refreshed(self._file, at=now_wall)
            last_connection.save_dict(self.last_path, data)
            self._file = data
        self._written_at = self.clock()

    # -- the probe and the search --------------------------------------------------------------

    def _probe(self):
        outage = self.outage
        seen = observe.probe(self.tools, self.link.ip, self._file, ports=self.ports,
                             last_reason=outage.last_reason,
                             last_try_took_s=outage.last_try_took_s,
                             port_limit_s=self.settings.port_limit_s,
                             serial=self.config.printer_serial)
        outage.take_probe(seen)
        search = None
        if outage.search_due():
            search = self._search(seen)
        self._note_probe(seen, search)

    def _search(self, seen=None):
        seen = seen or self.outage.probe
        own = seen.address_now if seen is not None else None
        prefix = seen.prefix_now if seen is not None else None
        addresses = observe.addresses_to_search(own, prefix, ranges=self.tools.searched)
        if not addresses:
            # Nowhere to look: the search that fell due is passed by, and nothing reported.
            self.outage.take_search(None)
            return None
        if self.searcher is None:
            result = observe.search(self.tools, addresses, self.config.printer_serial,
                                    port=self.ports.get('mqtt') or observe.STATUS_PORT,
                                    limit_s=self.settings.search_limit_s)
        else:
            result, others = self.searcher.search(self, addresses)
            for looking, found in others:
                looking.take_shared_search(found)
        return self.take_search_result(result)

    def take_shared_search(self, result):
        """Another printer's pass looked for this one too: its result is this printer's
        search, and the search of this printer's own schedule that falls due next, if it had
        not yet, is passed by (`_next_work`)."""
        with self._lock:
            self._shared_search = not self.outage.search_due()
        self.take_search_result(result)

    def take_search_result(self, result):
        """A search's result for this printer (its own pass, or another printer's that looked
        for this one's serial too)."""
        self.outage.take_search(result)
        for address, serial_end in result.others:
            self._tell('printer_follow_refused',
                       f'printer_follow_refused: {address}, found by the search, has a serial '
                       f'number ending {serial_end}', address=observe.travelling(address),
                       found_by=SEARCHED, other_serial_end=serial_end)
        if result.found is not None and result.found != self.link.ip:
            self._follow(result.found, SEARCHED)
        return result

    def _note_probe(self, seen, search):
        outage = self.outage
        fields = dict(
            case=outage.case, tries=outage.tries, last_reason=outage.last_reason,
            status_port=seen.status_port, status_port_ms=seen.status_port_ms,
            file_port=seen.file_port, file_port_ms=seen.file_port_ms,
            ping=seen.ping, ping_ms=seen.ping_ms, device=seen.device,
            device_digest_now=observe.digest(self.connector_id, seen.device_mac_now),
            device_digest_then=observe.digest(self.connector_id, seen.device_mac_then),
            address_now=observe.travelling(seen.address_now),
            address_then=observe.travelling(seen.address_then),
            same_network=seen.same_network, same_router=seen.same_router,
            router_digest_now=observe.digest(self.connector_id, seen.router_mac_now),
            router_digest_then=observe.digest(self.connector_id, seen.router_mac_then),
            other_serial_end=outage.other_serial_end)
        if search is not None:
            fields.update(search_addresses=search.addresses,
                          search_found=search.found is not None, search_ms=search.took_ms)
        said = ', '.join(f'{k} {v}' for k, v in fields.items() if v is not None)
        self._tell('printer_probe', f'printer_probe: {said}', **fields)

    # -- following ------------------------------------------------------------------------------

    def _announcement(self, seen):
        serial = self.config.printer_serial
        if str(seen.get('serial') or '').strip().upper() != str(serial or '').strip().upper():
            return
        address = seen.get('ip')
        names = ((seen.get('name') and seen['name'] != self.link.name)
                 or (seen.get('model') and not self.link.model))
        follow = bool(address) and address != self.link.ip and self.outage.active
        if not address or not (names or follow):
            return
        # The announcement is unsigned: its name and model are taken, and its address
        # followed, only where the certificate names the paired printer's serial number.
        found = self._certificate_at(address, self.settings.port_limit_s)
        if certificate_module.same_serial(found, serial):
            if seen.get('name'):
                self.link.name = seen['name']
            if seen.get('model') and not self.link.model:
                self.link.model = seen['model']
            if follow:
                self._follow(address, DISCOVERED)
            return
        if not follow:
            return
        end = found.serial_end if found is not None and found.common_name else None
        self._tell('printer_follow_refused',
                   f'printer_follow_refused: the printer announced itself at {address}, '
                   'where the serial check failed', address=observe.travelling(address),
                   found_by=DISCOVERED, other_serial_end=end)

    def _certificate_at(self, address, limit_s):
        try:
            return self.tools.read_certificate(
                address, self.ports.get('mqtt') or observe.STATUS_PORT, limit_s)
        except (OSError, ValueError):
            return None

    def _take_address(self, address, found_by):
        """Write the address to the settings and move the standing connection there."""
        self.config.printer_ip = address
        self.config.printer_found_by = found_by
        self.config.printer_found_at = self.wall()
        self._save()
        self.found_by = found_by
        self.found_at = self.clock()
        self.link.move_to(address, found_by=found_by)

    def _follow(self, address, found_by):
        before = self.link.ip
        self._take_address(address, found_by)
        self.outage.followed_to(before, address)
        self.version += 1
        self._tell('printer_followed', f'printer_followed: from {before} to {address}, '
                   f'found by {found_by}', **{'from': observe.travelling(before),
                                              'to': observe.travelling(address),
                                              'found_by': found_by})
        self.telling.say(FOLLOWED_LINE.format(before=before, after=address,
                                              at=telling_module.time_of_day(self.wall())))

    def _save(self):
        if self.save_settings is None:
            return
        try:
            self.save_settings(self.config)
        except (OSError, ValueError) as error:
            self.telling.note_error('saving_settings', error)

    # -- a connection change ------------------------------------------------------------------

    def _try(self, change, name):
        result = self.changes.try_value(change, name, try_address=self._try_address,
                                        try_access_code=self._try_access_code)
        if result == change_module.PENDING:
            # Kept: tried again only once the printer answers after this.
            self._printer_answered = False
            self.outage.take_answered()
        self.version += 1

    def _try_address(self, address):
        found = self._certificate_at(address, self.settings.address_try_s)
        serial = self.config.printer_serial
        if certificate_module.same_serial(found, serial):
            if address != self.link.ip:
                self._take_address(address, ENTERED)
            return change_module.APPLIED, None
        if found is not None and found.common_name:
            return change_module.ADDRESS_OTHER_SERIAL, found.serial_end
        return change_module.ADDRESS_SILENT, None

    def _try_access_code(self, code):
        context = certificate_module.CheckedContext(
            certificate_module.unverified_context(), self.config.printer_serial, 'status')
        try:
            session = self.login(self.link.ip, self.ports.get('mqtt') or observe.STATUS_PORT,
                                 code, connection_check.LOGIN_LIMIT_S, context=context)
        except connection_check.LoginRefused:
            return change_module.REJECTED
        except (OSError, ValueError):
            # The port did not open, the login got no answer, or another device is there.
            return change_module.PENDING
        try:
            session.close()
        except Exception:                   # noqa: BLE001
            pass
        self.config.access_code = code
        self._save()
        self.link.use_access_code(code)
        return change_module.APPLIED

    # -- what travels ----------------------------------------------------------------------

    def news(self):
        """A number that changes at each case, following and result: a sync is due when it
        moved since the last sync."""
        return (self.outage.version, self.changes.version, self.version)

    def snapshot_keys(self, snapshot):
        """The keys of this printer's entry in the sync body beside the snapshot `snapshot`
        (contracts/connector-relay.md, To be built): how its address was found and how long
        ago (`found_by`, `found_age_s`); `outage` while it is unreachable; `followed`; and its
        `connection_change`, which the run loop lists in the body's `connection_changes`. No
        key holds its IP address or any character of its serial number: the outage's
        addresses and another serial's end, and the following's addresses, stay on this
        computer (they are in the log file and telemetry)."""
        unreachable = snapshot.get('state') == printer_module.UNREACHABLE
        outage = self.outage.report() if unreachable else None
        if outage is not None:
            outage = {key: value for key, value in outage.items() if key != 'other_serial_end'}
            computer = outage.get('computer')
            if isinstance(computer, dict):
                outage['computer'] = {key: value for key, value in computer.items()
                                      if key not in ('address_now', 'address_then')}
        followed = self.outage.followed()
        return {'found_by': self.found_by,
                'found_age_s': (max(0, int(self.clock() - self.found_at))
                                if self.found_by in (ENTERED, SEARCHED)
                                and self.found_at is not None else None),
                'outage': outage,
                'followed': {'age_s': followed['age_s']} if followed else None,
                'connection_change': self.changes.report()}

    def stop(self):
        """The printer is no longer held (forgotten, or held as unknown): no more searching
        for it, and its listener stops."""
        if self.searcher is not None:
            self.searcher.unregister(self)
        if self.listener is not None:
            self.listener.stop()


class Listener:
    """The printer's announcement on UDP 2021, heard while an outage lasts. `sock_factory`
    makes the bound socket (printer.announcement_socket); a port that cannot be bound (a
    slicer on the same computer, a firewall) is no listener, without a word."""

    def __init__(self, sock_factory=None):
        self.sock_factory = sock_factory or printer_module.announcement_socket
        self._sock = None
        self._thread = None
        self._lock = threading.Lock()

    def start(self, heard):
        with self._lock:
            if self._thread is not None:
                return
            try:
                sock = self.sock_factory()
            except OSError:
                self._thread = False             # tried once this outage
                return
            self._sock = sock
            self._thread = threading.Thread(target=self._listen, args=(sock, heard),
                                            daemon=True, name='announcements')
            self._thread.start()

    def stop(self):
        with self._lock:
            sock, self._sock, self._thread = self._sock, None, None
        if sock is not None:
            try:
                sock.close()
            except OSError:
                pass

    @staticmethod
    def _listen(sock, heard):
        while True:
            try:
                data, addr = sock.recvfrom(4096)
            except socket.timeout:
                continue
            except OSError:
                return
            seen = printer_module.read_announcement(data, addr[0])
            if seen is not None:
                heard(seen)
