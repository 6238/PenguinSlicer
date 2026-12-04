"""The connector's config file, `config.toml` in its home.

`pair` writes the whole file; `run` rewrites the whole file to change only the token. The file carries no comments, so a full rewrite loses nothing.

Ported from the original connector's test_config.py. Changed: each test's temporary directory
is now removed after it (the original left one behind per test)."""
import os
import shutil
import tempfile
import unittest
from unittest import mock

from penguin_delivery_connector import config as cfg


class ConfigTempFile(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.path = os.path.join(self.dir, 'config.toml')

    def write(self, **overrides):
        values = dict(backend_url='https://penguinslicer.popcornpenguins.com',
                      printer_ip='10.0.0.42', printer_serial='01P00A',
                      access_code='12345678', connector_id='d3f8a61c09b27e450', token='')
        values.update(overrides)
        config = cfg.ConnectorConfig(**values)
        cfg.save_config(config, path=self.path)
        return config


class TestRoundTrip(ConfigTempFile):
    def test_every_field_survives_a_round_trip(self):
        written = self.write()
        read = cfg.load_config(self.path)
        self.assertEqual(read.backend_url, written.backend_url)
        self.assertEqual(read.printer_ip, '10.0.0.42')
        self.assertEqual(read.printer_serial, '01P00A')
        self.assertEqual(read.access_code, '12345678')
        self.assertEqual(read.connector_id, 'd3f8a61c09b27e450')
        self.assertEqual(read.token, '')

    def test_the_file_is_mode_600(self):
        """It holds the printer's LAN access code."""
        self.write()
        self.assertEqual(os.stat(self.path).st_mode & 0o777, 0o600)

    def test_a_missing_file_raises(self):
        with self.assertRaises(FileNotFoundError):
            cfg.load_config(os.path.join(self.dir, 'absent.toml'))

    def test_unknown_keys_in_the_file_are_ignored(self):
        """A newer connector's config on an older connector must not crash the service."""
        with open(self.path, 'w') as fh:
            fh.write('backend_url = "https://example.test"\nfuture_option = 3\n')
        self.assertEqual(cfg.load_config(self.path).backend_url, 'https://example.test')


class TestAtomicSave(ConfigTempFile):
    """A crash mid-write must not cost the printer credentials only `pair` can restore."""

    def test_a_successful_save_leaves_no_temporary_file(self):
        self.write()
        self.assertEqual(sorted(os.listdir(self.dir)), ['config.toml'])

    def test_a_failed_rename_leaves_the_original_file_intact(self):
        self.write()
        replacement = cfg.load_config(self.path)
        replacement.token = 'half-written'
        replacement.access_code = 'clobbered'
        with mock.patch.object(cfg.os, 'replace', side_effect=OSError('disk full')):
            with self.assertRaises(OSError):
                cfg.save_config(replacement, path=self.path)
        read = cfg.load_config(self.path)
        self.assertEqual(read.token, '')
        self.assertEqual(read.access_code, '12345678')
        self.assertEqual(sorted(os.listdir(self.dir)), ['config.toml'])

    def test_a_failed_write_leaves_the_original_file_intact(self):
        self.write()
        replacement = cfg.load_config(self.path)
        replacement.token = 'half-written'
        with mock.patch.object(cfg.tomli_w, 'dump', side_effect=OSError('no space left')):
            with self.assertRaises(OSError):
                cfg.save_config(replacement, path=self.path)
        read = cfg.load_config(self.path)
        self.assertEqual(read.token, '')
        self.assertEqual(read.printer_ip, '10.0.0.42')
        self.assertEqual(read.access_code, '12345678')
        self.assertEqual(sorted(os.listdir(self.dir)), ['config.toml'])


class TestAFormerSettingsFile(ConfigTempFile):
    def test_a_settings_file_that_still_holds_dev_is_read_without_error(self):
        """A connector paired before any address was accepted wrote `dev`; the key is now
        no setting at all, and the next write drops it."""
        for literal in ('true', 'false', '"yes"'):
            with self.subTest(literal=literal):
                with open(self.path, 'w') as fh:
                    fh.write(f'backend_url = "http://192.168.1.5:6238"\ndev = {literal}\n'
                             'printer_ip = "10.0.0.42"\n')
                read = cfg.load_config(self.path)
                self.assertEqual(read.backend_url, 'http://192.168.1.5:6238')
                self.assertFalse(hasattr(read, 'dev'))
                cfg.save_token('t', path=self.path)
                with open(self.path, encoding='utf-8') as fh:
                    self.assertNotIn('dev', fh.read())


class TestSaveToken(ConfigTempFile):
    def test_only_the_token_changes(self):
        self.write()
        cfg.save_token('a-signed-token', path=self.path)
        read = cfg.load_config(self.path)
        self.assertEqual(read.token, 'a-signed-token')
        self.assertEqual(read.printer_ip, '10.0.0.42')
        self.assertEqual(read.access_code, '12345678')
        self.assertEqual(read.connector_id, 'd3f8a61c09b27e450')

    def test_the_mode_stays_600_after_a_rewrite(self):
        self.write()
        cfg.save_token('t', path=self.path)
        self.assertEqual(os.stat(self.path).st_mode & 0o777, 0o600)


class TestBackendUrlPolicy(ConfigTempFile):
    def test_https_is_always_accepted(self):
        cfg.check_backend_url('https://penguinslicer.popcornpenguins.com')

    def test_an_http_address_is_taken_as_an_https_one_with_no_option_and_no_warning(self):
        """The design of Thu 2026-12-03, "One file, short commands": an address that begins
        `http://` is taken as readily as one that begins `https://`. The check takes no
        option, and answers the same nothing for both."""
        import inspect
        self.assertEqual(list(inspect.signature(cfg.check_backend_url).parameters), ['url'])
        for address in ('http://192.168.1.5:6238', 'http://shop-mac.tailnet.ts.net',
                        'http://[fd7a:115c::5]:6238', 'https://print.example:8443',
                        'http://localhost:8600/'):
            with self.subTest(address=address):
                self.assertIsNone(cfg.check_backend_url(address))

    def test_an_address_that_is_not_http_or_https_with_a_host_is_refused(self):
        """An address has no path: PenguinSlicer is served at the root of its address (the
        plan's decision 88)."""
        for address in ('ftp://x', 'http://', 'localhost:8600', 'https://x.test/slicer',
                        'https://x.test/a/', 'https://x.test?q=1', 'https://x.test#f',
                        'https://x"y.test', "https://x'y.test", 'https://x.test\n/evil',
                        'https://x\r.test', 'https://user@x.test', 'https://x.test:',
                        'https://x.test:99999', 'https://x test', 'https://[nothex]',
                        'penguinslicer.popcornpenguins.com', 'javascript:alert(1)'):
            with self.subTest(address=address):
                with self.assertRaises(ValueError) as caught:
                    cfg.check_backend_url(address)
                text = str(caught.exception)
                self.assertIn('http:// or https://', text)
                self.assertNotIn('\n', text)
                self.assertNotIn('--dev', text)

    def test_no_address_names_what_is_needed(self):
        with self.assertRaises(ValueError) as caught:
            cfg.check_backend_url('')
        self.assertIn("PenguinSlicer's address", str(caught.exception))

    def test_a_trailing_slash_is_stripped_on_save(self):
        self.write(backend_url='https://example.test/')
        self.assertEqual(cfg.load_config(self.path).backend_url, 'https://example.test')

    def test_a_file_without_a_backend_url_has_none(self):
        with open(self.path, 'w') as fh:
            fh.write('printer_ip = "10.0.0.42"\n')
        self.assertEqual(cfg.load_config(self.path).backend_url, '')

    def test_save_creates_the_directory(self):
        path = os.path.join(self.dir, 'nested', 'config.toml')
        cfg.save_config(cfg.ConnectorConfig(printer_ip='10.0.0.42'), path=path)
        self.assertEqual(cfg.load_config(path).printer_ip, '10.0.0.42')

    def test_save_without_a_path_uses_the_configs_own(self):
        config = cfg.ConnectorConfig(printer_ip='10.0.0.42', path=self.path)
        cfg.save_config(config)
        self.assertEqual(cfg.load_config(self.path).printer_ip, '10.0.0.42')

    def test_the_file_holds_exactly_the_documented_keys(self):
        """`path` is where the file lives, not part of it, and a pairing code is never in
        it (its own file holds it until the token is collected)."""
        import tomllib
        self.write(pairing_code='7K3MQ9XW')
        with open(self.path, 'rb') as fh:
            self.assertEqual(set(tomllib.load(fh)),
                             {'backend_url', 'connector_id', 'printer_ip', 'printer_serial',
                              'access_code', 'printer_name', 'printer_model', 'token'})


class TestWaitForConfig(ConfigTempFile):
    def test_returns_at_once_when_the_file_exists(self):
        self.write()
        slept = []
        got = cfg.wait_for_config(self.path, sleep=slept.append, clock=lambda: 0.0,
                                  log=lambda *a: None)
        self.assertEqual(slept, [])
        self.assertEqual(got.connector_id, 'd3f8a61c09b27e450')

    def test_waits_and_logs_once_a_minute_instead_of_exiting(self):
        """`run` started before `pair` waits rather than dying."""
        ticks = {'n': 0}
        logged = []

        def sleep(_seconds):
            ticks['n'] += 1
            if ticks['n'] == 20:          # 20 * 5 s = 100 s of waiting
                self.write()

        def clock():
            return ticks['n'] * 5.0

        got = cfg.wait_for_config(self.path, sleep=sleep, clock=clock,
                                  log=lambda *a: logged.append(' '.join(str(x) for x in a)))
        self.assertEqual(got.connector_id, 'd3f8a61c09b27e450')
        self.assertEqual(ticks['n'], 20)
        self.assertEqual(len(logged), 2)   # once at the start, once a minute later
        self.assertIn('config.toml', logged[0])


    def test_an_unreadable_file_is_waited_out_and_explained(self):
        """A wrong owner after a botched install must not become a restart loop either."""
        self.write()
        logged = []
        calls = {'n': 0}
        real_load = cfg.load_config

        def flaky(path):
            calls['n'] += 1
            if calls['n'] <= 3:
                raise PermissionError(13, 'Permission denied', path)
            return real_load(path)

        with mock.patch.object(cfg, 'load_config', flaky):
            got = cfg.wait_for_config(self.path, sleep=lambda _s: None, clock=lambda: 0.0,
                                      log=lambda *a: logged.append(' '.join(str(x) for x in a)))
        self.assertEqual(got.connector_id, 'd3f8a61c09b27e450')
        self.assertEqual(calls['n'], 4)
        self.assertEqual(len(logged), 1)    # the same once-a-minute cadence
        self.assertIn('Permission denied', logged[0])

    def test_an_unparseable_file_is_waited_out_and_explained(self):
        """`pair` killed mid-write, or a half-finished hand edit."""
        with open(self.path, 'w') as fh:
            fh.write('backend_url = "https://exa')
        logged = []
        ticks = {'n': 0}

        def sleep(_seconds):
            ticks['n'] += 1
            if ticks['n'] == 2:
                self.write()

        got = cfg.wait_for_config(self.path, sleep=sleep, clock=lambda: ticks['n'] * 5.0,
                                  log=lambda *a: logged.append(' '.join(str(x) for x in a)))
        self.assertEqual(got.connector_id, 'd3f8a61c09b27e450')
        self.assertEqual(len(logged), 1)
        self.assertIn('config.toml', logged[0])
        self.assertIn('cannot read it', logged[0])

    def test_a_file_saved_as_utf_16_is_waited_out_with_a_plain_message(self):
        """Notepad's "Unicode" encoding: `run` must wait and say what to do, not escape
        with a UnicodeDecodeError traceback."""
        with open(self.path, 'w', encoding='utf-16') as fh:
            fh.write('pairing_code = "7K3MQ9XW"\n')
        logged = []
        ticks = {'n': 0}

        def sleep(_seconds):
            ticks['n'] += 1
            if ticks['n'] == 2:
                self.write()

        got = cfg.wait_for_config(self.path, sleep=sleep, clock=lambda: ticks['n'] * 5.0,
                                  log=lambda *a: logged.append(' '.join(str(x) for x in a)))
        self.assertEqual(got.connector_id, 'd3f8a61c09b27e450')
        self.assertEqual(len(logged), 1)
        self.assertIn('it is not saved as UTF-8 text; save it as UTF-8, or run '
                      '`python -m penguin_delivery_connector pair` again', logged[0])
        self.assertNotIn('sudo', logged[0])

    def test_a_missing_file_names_the_command_that_works_on_every_system(self):
        logged = []
        ticks = {'n': 0}

        def sleep(_seconds):
            ticks['n'] += 1
            self.write()

        cfg.wait_for_config(self.path, sleep=sleep, clock=lambda: 0.0,
                            log=lambda *a: logged.append(' '.join(str(x) for x in a)))
        self.assertIn("run `python -m penguin_delivery_connector pair --backend <PenguinSlicer's "
                      "address>` first", logged[0])
        self.assertNotIn('sudo', logged[0])


class TestValuesOfTheWrongKind(ConfigTempFile):
    def test_a_hand_edit_that_wrote_a_number_where_text_belongs_is_no_value(self):
        with open(self.path, 'w') as fh:
            fh.write('connector_id = 7\nprinter_name = ["a"]\ntoken = 12\n')
        read = cfg.load_config(self.path)
        self.assertEqual((read.connector_id, read.printer_name, read.token), ('', '', ''))


if __name__ == '__main__':
    unittest.main()
