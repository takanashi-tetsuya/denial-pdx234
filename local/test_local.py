"""Host checks. No physical USB device or remote repository required."""
import io
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run
import stock


class Local(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.device = SimpleNamespace(adb='adb', serial='TEST')
        self.paths = {'/vendor/firmware/test': stock.sha(b'bin\x00\xff\r\n')}
        self.files = self.root / 'files'

    def test_source_set(self):
        files = stock.inputs()
        self.assertEqual(len(files), 45)
        for name, digest in files.items():
            self.assertTrue(name.startswith(('/vendor/', '/system/', '/apex/')))
            self.assertNotIn('..', name)
            self.assertEqual(len(bytes.fromhex(digest)), 32)

    def collect(self, value):
        with patch.object(stock, 'inputs', return_value=self.paths), patch('sys.stdin', io.StringIO()), \
             patch.object(subprocess, 'run', return_value=subprocess.CompletedProcess([],0,value)) as adb:
            stock.collect(self.files, self.root, self.root, self.device)
            self.assertEqual(adb.call_args.args[0], ['adb','-s','TEST','exec-out','cat',next(iter(self.paths))])

    def test_adb_binary(self):
        self.collect(b'bin\x00\xff\r\n')
        self.assertEqual((self.files/'vendor/firmware/test').read_bytes(), b'bin\x00\xff\r\n')

    def test_damaged_adb_fallback(self):
        (self.root/'super_X-FLASH-ALL-25B1.sin').touch()
        with patch.object(stock,'from_sin',return_value=b'bin\x00\xff\r\n') as sin:
            self.collect(b'Permission denied')
            sin.assert_called_once()

    def test_wrong_sin(self):
        (self.root/'super_X-FLASH-ALL-25B1.sin').write_bytes(b'wrong')
        with self.assertRaisesRegex(SystemExit, 'Wrong or damaged'):
            self.collect(b'')

    def test_no_sin(self):
        with self.assertRaisesRegex(SystemExit, 'No flash'):
            self.collect(b'unauthorized')

    def test_cache(self):
        with self.assertRaisesRegex(SystemExit, 'Missing cached'):
            run.fetch(run.BASE, self.root, True)
        (self.root/run.BUNDLE).write_bytes(b'bad')
        with self.assertRaisesRegex(SystemExit, 'Bad cached'):
            run.fetch(run.BUNDLE, self.root, True)

    def test_verify_only_no_usb(self):
        with patch.object(sys,'argv',['run.py','--verify-only','--cache',str(self.root)]), \
             patch.object(run, 'prepare') as prepare, patch.object(run.install, 'Installer') as device, \
             patch.object(run.shutil, 'which', return_value='tool'), \
             patch.object(run.shutil, 'disk_usage', return_value=SimpleNamespace(free=20<<30)):
            run.main()
            device.assert_not_called()
            self.assertIsNone(prepare.call_args.args[-1])

    def test_replaced_device(self):
        device = run.install.Installer('adb','fastboot')
        device.serial, device.port = 'TEST', 'usb:1-2'
        def swap():
            device.serial = 'NEW'
        with patch.object(device,'android',side_effect=swap), self.assertRaisesRegex(SystemExit,'Phone changed'):
            device.install()


if __name__ == '__main__':
    unittest.main()
