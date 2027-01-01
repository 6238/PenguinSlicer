"""Moving a printer connector with its printers to another configuration while it runs
(contracts/relay-caller.md, "Moving a printer connector"; contracts/connector-relay.md, "A token
of a printer connector that was moved").

One conditional write makes the printer connector record `moved`, and that write is the move.
`finish` makes what it leaves due, in the contract's six steps, each safe to repeat: by the
call itself, by a repeat, by every tick, and its first three by a request of the printer
connector that gets there first. A step writes over another record only when that one's count,
`moves`, is lower than the move's, so that a move finished late undoes nothing done since.

`follow` and `place` read a token: from the record it names through each `moved` one to the
first that is not."""

from . import errors
from . import printer_records as prc
from . import records as rec
from .contract import Answer, StoreUnavailable


class Moving:
    """The moves of one relay's printer connectors, on its records."""

    def __init__(self, relay):
        self.relay = relay

    # -- the call -----------------------------------------------------------------------------

    def move(self, asker, connector, to, name, from_name, to_name):
        relay, call = self.relay, 'move_connector'
        limited = relay._changes_limited(call, asker)
        if limited is not None:
            return limited
        current = relay._fresh_connector(asker.group, connector) if connector else None
        answer = self._repeat(asker, current, to, name)
        if answer is not None:
            return answer
        if current is None or current.get('state') != 'paired':
            return self._unknown(asker)
        self.finish_before(asker.group, connector)
        self.finish_before(to, connector)
        refused = None if name is None else relay._name_refused(call, asker, name,
                                                                connector=connector)
        if refused is not None:
            return refused
        there = relay._fresh_connector(to, connector)
        refused = self._refusal(asker, current, there, to,
                                current['name'] if name is None else name.strip())
        if refused is not None:
            return refused
        if there is not None and there.get('state') == 'removed':
            relay._complete_connector(to, connector)
        count = 1 + max(prc.moves(current), prc.moves(there))
        entry_out, entry_in = prc.new_entry_id(), prc.new_entry_id()
        at = rec.stamp(relay.clock.now())

        def change(record):
            if record.get('state') != 'paired' or record.get('paired_at') != current['paired_at']:
                return None
            record.update(state='moved', moves=count, moved={
                'to': to, 'name': record['name'] if name is None else name.strip(),
                'from_name': from_name, 'to_name': to_name, 'by': prc.user(asker), 'at': at,
                'entry_out': entry_out, 'entry_in': entry_in, 'finished': False})
            return record

        written = relay._change_connector(asker.group, connector, change)
        if written is None or (written.get('moved') or {}).get('entry_out') != entry_out:
            # Moved, removed or paired again meanwhile, by another request.
            return self._repeat(asker, written, to, name) or self._unknown(asker)
        relay.log(call, status=200, group=asker.group, to=to, user_key=asker.user_key,
                  user_name=asker.user_name, connector=connector)
        return self._answer(written)

    def _repeat(self, asker, record, to, name):
        """The answer to a move that was made already, from its `moved` record, or None."""
        if record is None or record.get('state') != 'moved' or record['moved']['to'] != to \
                or name is not None and str(name).strip() != record['moved']['name']:
            return None
        self.relay.log('move_connector', status=200, group=asker.group, to=to,
                       user_key=asker.user_key, connector=record['connector'], repeat=True)
        return self._answer(record)

    def _answer(self, record):
        """`200` for a move that is made; what the store does not take now is made later."""
        connector, moved = record['connector'], record['moved']
        self.try_to_finish(record['group'], connector)
        there = self.relay._connector_record(moved['to'], connector) or {}
        revision = (there if there.get('state') == 'paired' else record).get('revision')
        return Answer(200, {'connector': connector, 'name': moved['name'], 'revision': revision,
                            'configuration': moved['to']})

    def _unknown(self, asker):
        return self.relay._refused('move_connector', asker, 404, errors.report_for_code(
            'delivery.connector_unknown',
            detail=f'no printer connector of configuration {asker.group} is paired under that id'))

    def _refusal(self, asker, current, there, to, name):
        """Why the configuration it would go to does not take it, or None."""
        relay, connector = self.relay, current['connector']

        def refused(code, detail, taken=None):
            return relay._refused('move_connector', asker, 409, errors.report_for_code(
                code, name=taken, detail=detail), connector=connector, to=to)

        if there is not None and there.get('state') == 'paired':
            return refused('delivery.connector_name_taken',
                           f'configuration {to} has this same printer connector, paired there '
                           'by itself', there.get('name'))
        group = relay._group(to)
        with relay._lock:
            others = [record for record in group.connectors.values()
                      if record.get('state') == 'paired']
            printers = {prc.name_key(record.get('name') or '')
                        for record in group.printers.values()
                        if record.get('state') in ('adding', 'added')}
        if any(prc.name_key(record.get('name') or '') == prc.name_key(name) for record in others):
            return refused('delivery.connector_name_taken',
                           f'another printer connector of configuration {to} has that name', name)
        for printer_id in relay._printers_of(asker.group, connector):
            own = (relay._printer_record(asker.group, printer_id) or {}).get('name') or ''
            if prc.name_key(own) in printers:
                return refused('delivery.printer_name_taken',
                               f'another printer of configuration {to} has the name of printer '
                               f'{printer_id}', own)
        if len(others) >= prc.MAX_CONNECTORS:
            return refused('delivery.too_many_connectors',
                           f'configuration {to} has {len(others)} printer connectors paired')
        return None

    # -- what a move leaves due ---------------------------------------------------------------

    def due(self, record):
        """Does a printer connector record leave something of its move to make? A printer
        record written here as the move was made (an addition) is taken along too."""
        return record.get('state') == 'moved' and (
            not record['moved'].get('finished')
            or bool(self._left(record['group'], record['connector'])))

    def _left(self, group_id, connector):
        return self.relay._printers_of(group_id, connector, ('adding', 'added', 'removing'))

    def try_to_finish(self, group_id, connector):
        """`finish`, a store that fails written in the log: the next tick goes on."""
        try:
            self.finish(group_id, connector)
        except StoreUnavailable as error:
            self.relay.log('record_write_failed', group=group_id, connector=connector,
                           what='move', error=str(error))

    def finish_before(self, group_id, connector):
        """Before another move or a pairing: the unfinished move of the record it would
        replace, and that of the configuration last in its `moved_from`. Raises
        StoreUnavailable, and nothing is changed, while one cannot be finished."""
        record = self.relay._fresh_connector(group_id, connector)
        if record is None:
            return
        places = [group_id] + list(record.get('moved_from') or [])[-1:]
        for place in places:
            self.finish(place, connector)
            left = self.relay._connector_record(place, connector)
            if left is not None and self.due(left):
                raise StoreUnavailable(f'the move of {connector} out of {place} is not finished')

    def finish(self, group_id, connector, *, first_steps=False):
        """Make what the move of a `moved` record leaves due, or only its first three steps."""
        relay = self.relay
        relay._group(group_id)
        record = relay._connector_record(group_id, connector)
        if record is None or not self.due(record):
            return
        moved = record['moved']
        if not moved.get('finished'):
            self._connector_goes(record)
        for printer_id in self._left(group_id, connector):
            self._printer_goes(record, printer_id)
        relay._wake_connector(group_id, connector)
        if first_steps or moved.get('finished'):
            return
        whole = self._end_jobs(record) and not self._left(group_id, connector)
        # Its earlier entries first, so that the History has them in order.
        relay._write_history_due(group_id, 'connector', connector)
        by, line = moved['by'], {'what': 'printer_connector'}
        out = dict(line, how='moved_out', name=record['name'], configuration=moved['to_name'])
        into = dict(line, how='moved_in', name=moved['name'], configuration=moved['from_name'])
        whole = relay._hand_history(group_id, by, moved['entry_out'], [out]) and whole
        whole = relay._hand_history(moved['to'], by, moved['entry_in'], [into]) and whole
        if not whole:
            return

        def finished(current):
            if (current.get('moved') or {}).get('entry_out') != moved['entry_out'] \
                    or current.get('state') != 'moved' or current['moved'].get('finished'):
                return None
            current['moved']['finished'] = True
            current.update(code_hash=None, before_pairing=None)
            return current

        relay._change_connector(group_id, connector, finished)
        relay.log('connector_moved', group=group_id, to=moved['to'], connector=connector)

    def _connector_goes(self, record):
        """Step 1: the record in the configuration it goes to."""
        relay, to, connector = self.relay, record['moved']['to'], record['connector']
        if relay._fresh_connector(to, connector) is None and relay._write_new(
                to, 'connector', connector, prc.connector_arriving(record)):
            return

        def change(there):
            if there.get('state') not in ('moved', 'removed') \
                    or prc.moves(there) >= record['moves']:
                return None
            new = prc.connector_arriving(record)
            # Entries of the History there that are still to be written are not lost.
            new['history_due'] = there.get('history_due')
            if there.get('history_waiting'):
                new['history_waiting'] = there['history_waiting']
            return new

        relay._change_connector(to, connector, change)

    def _printer_goes(self, record, printer_id):
        """Steps 2 and 3 for one printer: its record there, then the one left ended."""
        relay, group_id, to = self.relay, record['group'], record['moved']['to']
        printer = relay._fresh_printer(group_id, printer_id)
        if printer is None or printer.get('state') == 'ended':
            return
        there = relay._fresh_connector(to, record['connector'])
        if there is not None and there.get('state') == 'paired' \
                and prc.moves(there) == record['moves']:
            new = prc.printer_arriving(printer, record)

            def change(current):
                if current.get('state') != 'ended' or current.get('why') != 'moved' \
                        or prc.moves(current) >= record['moves']:
                    return None
                return new

            if relay._fresh_printer(to, printer_id) is not None \
                    or not relay._write_new(to, 'printer', printer_id, new):
                relay.change_printer((to, printer_id), change, None)
        relay._write_history_due(group_id, 'printer', printer_id)
        left = relay._printer_record(group_id, printer_id) or {}
        if relay.history is not None and left.get('history_due') is not None:
            return                      # ended once its own entries are written
        relay.change_printer((group_id, printer_id), lambda current: None
                             if current.get('state') == 'ended'
                             else prc.printer_left(current, record), None)
        with relay._lock:       # an addition's values and a connection change, never collected
            relay._additions.pop((group_id, printer_id), None)
            relay._changes.pop((group_id, printer_id), None)

    def _end_jobs(self, record):
        """Step 4: whether every delivery job of its printers left behind has ended."""
        relay, moved = self.relay, record['moved']
        group_id, connector = record['group'], record['connector']

        def live():
            with relay._lock:
                return [d for d in relay._deliveries.values() if d.group == group_id
                        and d.connector == connector and d.ended is None]

        for printer_id in sorted({d.printer_id for d in live()}):
            name = (relay._printer_record(group_id, printer_id) or {}).get('name')
            relay._end_removed_jobs(
                group_id, printer_id, moved['by'], name, code='delivery.printer_moved',
                why=f'the printer connector {connector} of printer {printer_id} was moved by a '
                    f'user at {moved["at"]}')
        return not live()

    # -- the configuration a token leads to ---------------------------------------------------

    @staticmethod
    def follow(group_id, read, on_the_way=lambda group_id, record: None):
        """`(group, record)` of the first record that is not `moved`, from the one `read(group)`
        gives for `group_id`. A record that leads back to one already read is a move back whose
        first write alone may have been made: that one is read again, once, after `on_the_way`,
        and is the answer whatever it says."""
        seen = set()
        while True:
            back = group_id in seen
            seen.add(group_id)
            record = read(group_id)
            if back or record is None or record.get('state') != 'moved':
                return group_id, record
            on_the_way(group_id, record)
            group_id = record['moved']['to']

    def place(self, connector, group_id, paired_at=None):
        """What a token of `connector` naming `group_id` and a pairing is good for:
        `(group, paired, removed)`. `group`: the configuration to act in. `paired`: its printer
        connector record is `paired` with that pairing, its token collected; a token that names
        no pairing (issued before tokens did) is taken for the one the record holds. `removed`:
        the pairing, when it was removed there. Before a no, each record is read again from the
        store: a pairing or a move may have been made through another front server alive at the
        same time (a deploy). Raises StoreUnavailable."""
        relay = self.relay

        def first_steps(group, record):
            if not record['moved'].get('finished'):
                self.finish(group, connector, first_steps=True)

        def held(group):
            relay._group(group)
            return relay._connector_record(group, connector)

        for read in (held, lambda group: relay._fresh_connector(group, connector)):
            group, record = self.follow(group_id, read, first_steps)
            if (record is not None and record.get('state') == 'paired'
                    and record.get('token_collected_at') is not None
                    and paired_at in (None, record.get('paired_at'))):
                return group, True, None
        removed = (record is not None and record.get('state') == 'removed'
                   and paired_at is not None and record.get('removed_pairing') == paired_at)
        return group, False, paired_at if removed else None
