"""Two parts of pairing again (rules 8 to 10 of the several printers design): the lock that
keeps `pair` from writing the settings file while `run` runs, and the pairing a token names,
which the connector compares with a `403 removed` and offers as its earlier pairing.

The token is the relay's (itsdangerous' URL-safe form: a payload of JSON, compressed when
that is shorter, then a signature). The connector reads its own token's payload and never
checks its signature, which only the relay can."""
import base64
import json
import zlib

from penguin_delivery_connector import pairing


def token_of(payload, *, compress):
    data = json.dumps(payload, separators=(',', ':')).encode()
    if compress:
        data = zlib.compress(data)
    text = base64.urlsafe_b64encode(data).rstrip(b'=').decode()
    return ('.' if compress else '') + text + '.made-up-signature'


CLAIMS = {'connector': 'd3f8a61c09b27e450', 'group': '61a9c0d2e4b7f80012345678',
          'paired': '2026-12-18T09:12:04Z'}


def test_the_pairing_is_read_from_a_compressed_token_and_a_plain_one():
    for compress in (True, False):
        assert pairing.token_pairing(token_of(CLAIMS, compress=compress)) == {
            'group': '61a9c0d2e4b7f80012345678', 'paired_at': '2026-12-18T09:12:04Z'}


def test_a_real_token_of_the_relays_form_is_read():
    """Made by itsdangerous with a made-up key, as the relay makes its tokens."""
    token = ('.eJwNyjsOgCAMANC7dJakLcjvHE5uUNC4iCE6Ge8u83svSDvPKnfrEKHozSdLgiGzq2ZGmGDv7bmGWUp'
             'BsHA12W0ekVib2To_ypWOXss4jGwVsSK_YIjEEc0K3w-qZhrW.gIEiHkObRuicbT_JGICI4MXq4RQ')
    assert pairing.token_pairing(token) == {'group': '61a9c0d2e4b7f80012345678',
                                            'paired_at': '2026-12-18T09:12:04Z'}


def test_a_token_that_names_no_pairing_reads_as_none():
    for token in ('', None, 'nodots', '..', '.!!!.sig', token_of(['a'], compress=False),
                  token_of({'connector': 'd3f8a61c09b27e450', 'group': 'g'}, compress=True),
                  token_of({'group': 7, 'paired': 'x'}, compress=False),
                  '.' + base64.urlsafe_b64encode(b'not zlib').decode() + '.sig'):
        assert pairing.token_pairing(token) is None, token


def test_the_lock_is_held_by_one_process_at_a_time(tmp_path):
    path = str(tmp_path / 'run.lock')
    first = pairing.RunLock(path)
    assert first.take() is True
    second = pairing.RunLock(path)
    assert second.take() is False
    assert pairing.RunLock.held_elsewhere(path) is True
    first.release()
    assert second.take() is True
    second.release()
    assert pairing.RunLock.held_elsewhere(path) is False


def test_a_lock_in_a_folder_that_cannot_be_written_is_not_taken(tmp_path):
    blocked = tmp_path / 'file'
    blocked.write_text('')
    lock = pairing.RunLock(str(blocked / 'run.lock'))
    assert lock.take() is False
    lock.release()                          # nothing held: nothing to do
