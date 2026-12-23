"""Answering a printer's warning from the page (docs/specs/2026-12-22-printer-warnings-design.md;
README-details.md, "The warning answer").

A print paused on a warning of the two lists of pause_warnings.py, a **pause warning**, can be
answered by any user of the group: `try_again` (the printer's command `resume`) or `ignore`. The
**warning answer** is kept in the printer record as `warning_answer`, given to the connector at
each sync until its outcome is known, and judged by what the printer shows next.

One answer is for one pause. A pause is known by the connector's watch of the print, the code and
the mark the printer gives each pause (the report's `err`), and the connector looks for all three
again before it sends. Once sent, or once it may have been, that pause takes no other answer: also
under another watch, which a restarted connector gives the same pause.

The relay holds one `WarningAnswers`; service.py calls it and holds none of its rules.
"""

import copy
import re
import secrets

from . import errors
from . import faults
from . import records as rec
from .contract import Answer
from .model_families import record_model
from .pause_warnings import (BED, CAMERA, RISKS, TODO, TODO_LIGHT_UNKNOWN, TODO_NO_PICTURE, pause_of, shown_by,
                             warning_set)

#: The ability a connector lists to be given a warning answer.
ABILITY = 'warning_answers'
TRY_AGAIN, IGNORE = 'try_again', 'ignore'
KINDS = (TRY_AGAIN, IGNORE)
#: The states of a warning answer on its way.
LIVE = ('asked', 'given', 'sent')
#: Those in which it did not reach the printer.
UNSENT = ('asked', 'given', 'lapsed')

#: Why a connector held an answer back that leaves the pause open to another: it sent nothing,
#: and what it saw may be over by the next press. Every other word closes the pause.
OPEN_AGAIN = frozenset({'not_known', 'another_watch', 'not_paused', 'another_pause',
                        'not_handed_over', 'withdrawn'})

_ANSWER_ID = re.compile(r'a[0-9a-f]{16}')
_PRINT_ID = re.compile(r'(w[0-9a-f]{16}|j[0-9a-f]{7,8})')
#: The most ids of a sync's `warning_answers_sent`, and replies, read.
MAX_READ = 5
MAX_TEXT = 80


def read_replies(value):
    """A sync's `warning_answer_replies` as `(answer id, sequence_id sent, [reply, ...])`, or
    None when it is not of the contract's form."""
    if not isinstance(value, dict) or not isinstance(value.get('answers'), list):
        return None
    answer_id, sequence = value.get('id'), value.get('sequence_id')
    if not (isinstance(answer_id, str) and _ANSWER_ID.fullmatch(answer_id)) \
            or not isinstance(sequence, str):
        return None
    replies = []
    for reply in value['answers'][:MAX_READ]:
        if not isinstance(reply, dict) or not isinstance(reply.get('result'), str):
            continue
        kept = {'result': reply['result'][:MAX_TEXT].upper()}
        for key in ('reason', 'err_code', 'sequence_id'):
            if reply.get(key) is not None:
                kept[key] = str(reply[key])[:MAX_TEXT]
        replies.append(kept)
    return answer_id, sequence[:MAX_TEXT], replies


def read_held(value):
    """A sync's `warning_answers_held` as `{answer id: why}`, without what is of another form."""
    return {item['id']: item['why'][:MAX_TEXT]
            for item in (value[:MAX_READ] if isinstance(value, list) else [])
            if isinstance(item, dict) and isinstance(item.get('id'), str)
            and isinstance(item.get('why'), str)}


def never_sent(answer):
    """Is it certain that no message went to the printer for this answer's pause? Not once the
    answer was handed to the connector, unless the connector said that it held it, and not
    when an answer before it to the same pause may have gone."""
    return answer['state'] != 'closed' and not answer.get('earlier') \
        and (answer['given_at'] is None or answer.get('held') is not None)


def of_pause(answer, pause):
    """Is the answer to this pause, whichever watch either names? One that `worked` is not: the
    printer was seen to leave its pause."""
    return answer is not None and answer['state'] != 'worked' \
        and (answer['print_error'], answer['mark']) == (pause['print_error'], pause['mark'])


class WarningAnswers:
    """The warning answers of one relay, over its printer records and what it heard."""

    def __init__(self, relay):
        self._relay = relay

    # -- what a sync says --------------------------------------------------------------------

    def heard(self, printer, body, reading):
        """A sync's word, in this order: the answers it sent, the printer's replies, then the
        pause its report shows now, so that an answer sent is known sent before the pause it
        was for is seen gone."""
        relay = self._relay
        now = relay.clock.now()
        self._sent(printer, body.get('warning_answers_sent'), now)
        self._held_back(printer, body.get('warning_answers_held'))
        self._replied(printer, body.get('warning_answer_replies'), now)
        model = record_model(relay._printer_record(*printer) or {})
        with relay._lock:
            seen = relay._seen.get(printer)
            if seen is None:
                return
            pause = pause_of(reading, seen.watching, model)
            before = seen.pause
            if pause is None and before is not None and reading is not None \
                    and reading.main == 'PAUSE' and reading.print_error == before['print_error'] \
                    and reading.pause_mark is None and reading.plain_print \
                    and (seen.watching or {}).get('id') == before['watch']:
                # The same warning with no mark in this one report is no other pause. An answer
                # to it still goes only on a report with the mark (the connector's own rule).
                pause = dict(before)
            if pause is not None:
                same = before is not None and before['id'] == pause['id']
                pause['since'] = before['since'] if same else now
            seen.pause = pause
            seen.pause_shown = shown_by(reading)
            seen.pause_known = True
        self.step(*printer)

    def _change(self, printer, answer, what, change):
        """Change the record's warning answer while it is still `answer`, or None (it is another by
        now, or the store refused: a line, and the next sync or request applies it again)."""
        relay = self._relay
        made = []

        def apply(record):
            made.clear()
            current = record.get('warning_answer')
            if not isinstance(current, dict) or (current.get('id'), current.get('state')) != (
                    answer['id'], answer['state']):
                return None
            changed = change(dict(current))
            record['warning_answer'] = changed
            made.append(changed)
            return record

        written = relay.change_printer(printer, apply, f'warning answer {what}')
        return made[0] if written and made else None

    def _held(self, printer):
        record = self._relay._printer_record(*printer) or {}
        answer = record.get('warning_answer')
        return copy.deepcopy(answer) if record.get('state') == 'added' \
            and isinstance(answer, dict) else None

    def _sent(self, printer, ids, now):
        ids = [i for i in ids[:MAX_READ] if isinstance(i, str)] if isinstance(ids, list) else []
        answer = self._held(printer)
        if answer is None or answer['id'] not in ids or answer['state'] not in UNSENT:
            return
        changed = self._change(printer, answer, 'sent', lambda current: dict(
            current, state='sent', sent_at=rec.stamp(now)))
        if changed:
            self._line('warning_answer_sent', printer, changed)

    def _held_back(self, printer, value):
        """The connector's word that it will not send an answer: it ends here, and the page says so
        at once."""
        answer = self._held(printer)
        why = read_held(value).get(answer['id']) if answer is not None else None
        if why is None or answer['state'] not in ('asked', 'given', 'lapsed') \
                or answer.get('held') is not None:
            return
        state = 'lapsed' if why in OPEN_AGAIN else 'closed'
        changed = self._change(printer, answer, 'held', lambda current: dict(
            current, state=state, held=why))
        if changed:
            self._line(f'warning_answer_{state}', printer, changed, why=why)

    def _replied(self, printer, value, now):
        """The printer's reply to the message the connector sent (it carries that message's
        `sequence_id`; an answer given at the screen carries another): a `result` other than
        `SUCCESS` is a refusal. Its line is the evidence of what the H2S takes."""
        read = read_replies(value)
        answer = self._held(printer)
        if read is None or answer is None or read[0] != answer['id'] \
                or answer.get('reply') is not None or answer['state'] not in LIVE:
            return
        _id, sequence, replies = read
        reply = next((r for r in replies if r.get('sequence_id') == sequence), None)
        if reply is None:
            return
        refused = reply['result'] != 'SUCCESS'
        changed = self._change(printer, answer, 'replied', lambda current: dict(
            current, reply=reply, state='refused' if refused else 'sent',
            sent_at=current.get('sent_at') or rec.stamp(now)))
        if changed:
            self._line('warning_answer_refused' if refused else 'warning_answer_accepted',
                       printer, changed, result=reply['result'], reason=reply.get('reason'),
                       err_code=reply.get('err_code'))

    # -- time, and what the printer shows ----------------------------------------------------

    def step(self, group_id, printer_id):
        """Apply what is due to the printer's warning answer and return it as it stands after,
        or None. `worked`: the printer left that pause after the answer was sent. It is
        kept while the same watch goes on, so that the same warning again can be said."""
        printer = (group_id, printer_id)
        answer = self._held(printer)
        if answer is None:
            return None
        verdict, why = self._verdict(printer, answer)
        if verdict is None:
            return answer
        if verdict == 'drop':
            if self._change(printer, answer, 'dropped', lambda current: None) is None \
                    and self._held(printer) is not None:
                return answer
            if answer['state'] != 'worked':
                self._line('warning_answer_dropped', printer, answer, why=why,
                           state=answer['state'])
            return None
        changed = self._change(printer, answer, verdict, lambda current: dict(
            current, state=verdict))
        if changed:
            self._line(f'warning_answer_{verdict}', printer, changed)
        return changed or answer

    def _verdict(self, printer, answer):
        relay = self._relay
        now, settings = relay.clock.now(), relay.settings
        state = answer['state']
        with relay._lock:
            seen = relay._seen.get(printer)
            known = seen is not None and seen.pause_known
            watching = seen.watching if seen is not None else None
            shown = seen.pause_shown if seen is not None else None
        if known:
            here = shown == (answer['print_error'], answer['mark'])
            left = shown is not None and not here
            if watching is None or watching['id'] != answer['watch']:
                # Another watch, or none for a moment: the pause itself may be the same one.
                if left or never_sent(answer) or state == 'worked':
                    return 'drop', 'its print is no longer watched'
                if here and state in ('given', 'lapsed'):
                    return 'closed', None
            elif left:
                if state == 'sent':
                    return 'worked', None
                return (None, None) if state == 'worked' else (
                    'drop', 'the printer left that warning')
        if state in ('asked', 'given'):
            if relay.stopping_print(printer):
                return ('drop', 'a print stop came first') if never_sent(answer) \
                    else ('closed', None)
            if now - rec.seconds_of(answer['asked_at']) >= settings.warning_answer_lapse_s:
                return 'lapsed', None
        if state == 'sent' and known \
                and now - rec.seconds_of(answer['sent_at']) >= settings.warning_not_answered_s:
            return 'no_effect', None
        return None, None

    # -- what a sync is given ------------------------------------------------------------------

    def for_sync(self, printer, listed):
        """The warning answer to give this printer in the sync answer's `warning_answers`, or
        None. Given at each sync until its outcome is known, so that a word of the connector's
        lost on the way is said again, and never while a print stop is on its way."""
        answer = self.step(*printer)
        if answer is None or answer['state'] not in LIVE or ABILITY not in listed \
                or self._relay.stopping_print(printer):
            return None
        if answer['state'] == 'asked':
            now = self._relay.clock.now()
            changed = self._change(printer, answer, 'given', lambda current: dict(
                current, state='given', given_at=rec.stamp(now)))
            if changed is None:
                return None                 # another by now, or not written: the next sync
            self._line('warning_answer_given', printer, changed)
        return {'id': answer['id'], 'printer': printer[1], 'watch': answer['watch'],
                'answer': answer['answer'], 'print_error': answer['print_error'],
                'mark': answer['mark']}

    # -- the page --------------------------------------------------------------------------------

    def _pause_now(self, printer, connector):
        """The pause the page is shown: the last heard, from a connector heard lately that can
        answer it; else None."""
        relay = self._relay
        with relay._lock:
            seen = relay._seen.get(printer)
            heard = relay._heard.get((printer[0], connector))
            pause = copy.copy(seen.pause) if seen is not None else None
            last_sync = heard.last_sync if heard is not None else None
            can = heard is not None and ABILITY in heard.abilities
        if pause is None or not can or last_sync is None \
                or relay.clock.now() - last_sync > relay.settings.online_s:
            return None
        return pause

    @staticmethod
    def _of_print(pause, print_id):
        return print_id is not None and print_id in (pause['watch'], pause.get('job'))

    def for_page(self, asker, printer_id, connector, print_id):
        """`current.pause_warning` of the print `print_id` names, or None."""
        printer = (asker.group, printer_id)
        pause = self._pause_now(printer, connector)
        if pause is None or not self._of_print(pause, print_id):
            return None
        answer = self._held(printer)
        which = warning_set(pause['code'])
        pictures, todo = self._relay.pictures, TODO[which]
        camera = pictures.can_take(asker.group, printer_id)
        if which == BED and not camera:
            todo = TODO_NO_PICTURE
        elif which == BED and pictures.light(asker.group, printer_id) is None:
            camera, todo = False, TODO_LIGHT_UNKNOWN      # no picture of it would count
        mine = answer if of_pause(answer, pause) else None
        open_ = (which == CAMERA or camera) and (mine is None or mine['state'] == 'lapsed') \
            and not self._relay.stopping_print(printer)
        again = answer is not None and mine is None and answer['state'] == 'worked' \
            and answer['code'] == pause['code']
        return {
            'id': pause['id'], 'set': which,
            'answers': list(KINDS) if open_ else [],
            'picture': None if not camera else 'needed' if which == BED else 'offered',
            'todo': todo,
            'risk': RISKS[which], 'again': again,
            'answer': self._shown(mine, asker) if mine is not None else None}

    def _shown(self, answer, asker):
        by = answer['asked_by']
        return {'state': answer['state'], 'answer': answer['answer'],
                'by': {'name': by.get('name'), 'you': by.get('user_key') == asker.user_key},
                'asked_at': answer['asked_at'], 'error': self._error(answer)}

    def _error(self, answer):
        code = {'lapsed': 'delivery.warning_answer_lapsed',
                'closed': 'delivery.warning_closed',
                'refused': 'delivery.printer_refused_answer',
                'no_effect': 'delivery.printer_ignored_answer'}.get(answer['state'])
        if code is None:
            return None
        reply = answer.get('reply') or {}
        return errors.report_for_code(code, detail=(
            f'warning answer {answer["id"]} ({answer["answer"]}) to {faults.shown(answer["code"])} '
            f'asked at {answer["asked_at"]}, given {answer.get("given_at")}, sent '
            f'{answer.get("sent_at")}, held back {answer.get("held")!r}; the printer answered '
            f'{reply.get("result")!r} with the reason {reply.get("reason")!r}'))

    def answer(self, asker, print_id, warning, kind, picture=None, bed_checked=False):
        """`POST /api/printer/warning-answer`. In order: the limit of changes; a print not
        known; the warning gone; an answer already kept for it, answered with it; a Bed
        warning without its picture and the user's word; then written, before the call
        answers. The last three are one decision on one reading of the record, the one the
        write is made from."""
        relay = self._relay
        call = 'answer_warning'
        limited = relay._changes_limited(call, asker)
        if limited is not None:
            return limited
        group = relay._group(asker.group)
        if not (isinstance(print_id, str) and _PRINT_ID.fullmatch(print_id)):
            return self._gone(asker, 'the print it names is of no known form')
        with relay._lock:
            found = next(((key, seen.watching) for key, seen in relay._seen.items()
                          if key[0] == asker.group and seen.watching is not None
                          and print_id in (seen.watching['id'], seen.watching['job'])), None)
        if found is None:
            return self._gone(asker, 'the relay holds no watch of that print')
        printer, _watching = found
        self.step(*printer)
        paired = relay._paired_view(*printer)
        connector = paired['connector'] if paired is not None else None
        pause = self._pause_now(printer, connector) if paired is not None else None
        if pause is None or pause['id'] != warning or relay.stopping_print(printer):
            return self._gone(asker, f'the printer now shows {pause["id"] if pause else None}, '
                                     f'the page answered {str(warning)[:32]}', printer=printer[1])
        now = relay.clock.now()
        why = self._picture_missing(asker, printer, pause, picture, bed_checked, now) \
            if warning_set(pause['code']) == BED else None
        made, refused = [], []
        answer = {
            'id': 'a' + secrets.token_hex(8), 'warning': pause['id'], 'watch': pause['watch'],
            'job': pause.get('job'), 'code': pause['code'], 'print_error': pause['print_error'],
            'mark': pause['mark'], 'answer': kind,
            'asked_by': {'user_key': asker.user_key, 'name': asker.user_name},
            'asked_at': rec.stamp(now), 'given_at': None, 'sent_at': None, 'reply': None,
            'picture': picture if warning_set(pause['code']) == BED else None, 'state': 'asked',
            'held': None, 'earlier': False}

        def write(record):
            made.clear()
            refused.clear()
            current = record.get('warning_answer')
            if record.get('state') != 'added':
                return None
            before = current if isinstance(current, dict) and of_pause(current, pause) else None
            if before is not None and before['state'] != 'lapsed':
                return None                 # the first answer to a pause is the one kept
            if why is not None:
                refused.append(why)
                return None
            answer['earlier'] = before is not None and not never_sent(before)
            record['warning_answer'] = answer
            made.append(answer)
            return record

        relay.change_printer(printer, write, None)
        if refused:
            return relay._refused(call, asker, 409, errors.report_for_code(
                'delivery.warning_needs_picture',
                detail=f'{faults.shown(pause["code"])}: {why}'), printer=printer[1])
        if made:
            self._line('warning_answer_asked', printer, answer, picture=answer['picture'])
            relay._wake_holds((asker.group, connector))
        relay.log(call, status=202, group=asker.group, user_key=asker.user_key,
                  user_name=asker.user_name, connector=connector, printer=printer[1],
                  answer=kind, warning_answer=answer['id'] if made else None,
                  repeat=not made or None)
        return Answer(202, {'printer': relay._printer_object(asker, group, printer[1])})

    def _picture_missing(self, asker, printer, pause, picture, bed_checked, now):
        """Why this Bed warning may not be answered yet, or None."""
        if bed_checked is not True:
            return 'the user did not confirm the build plate'
        if not isinstance(picture, str):
            return 'no picture was named'
        given = self._relay.pictures.given(*printer, asker.user_key, picture)
        if given is None:
            return 'the picture is not one of this printer this user was given'
        if given.dark:
            return 'the picture may be dark: its light was off, or not known'
        if given.asked_at < pause['since']:
            return 'the picture was asked for before this pause'
        if now - given.asked_at > self._relay.settings.warning_picture_fresh_s:
            return 'the picture is too old'
        return None

    def _gone(self, asker, detail, **fields):
        return self._relay._refused('answer_warning', asker, 409, errors.report_for_code(
            'delivery.warning_gone', detail=detail), **fields)

    def _line(self, event, printer, answer, **fields):
        by = answer['asked_by']
        self._relay.log(event, group=printer[0], printer=printer[1],
                        connector=self._relay._connector_of(printer),
                        warning_answer=answer['id'], answer=answer['answer'],
                        fault=faults.shown(answer['code']), mark=answer['mark'],
                        watch=answer['watch'], delivery=answer.get('job'),
                        user_key=by.get('user_key'), user_name=by.get('name'), **fields)
