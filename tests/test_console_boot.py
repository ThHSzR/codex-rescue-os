import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from scripts.console import install as console


class BootConsole(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_install_and_remove(self):
        console.deploy(self.root)
        console.deploy(self.root)
        self.assertEqual((self.root / console.LINK).resolve(),
                         self.root / console.SYSTEM / console.UNIT)
        for name, content in console.FILES.items():
            self.assertEqual(name.parts[0], 'etc')
            self.assertEqual((self.root / name).read_text(), content)
        self.assertIn('login -f user', console.GETTY)
        console.deploy(self.root, remove=True)
        self.assertFalse(any(p.is_file() or p.is_symlink() for p in self.root.rglob('*')))

    def test_conflict(self):
        console.deploy(self.root)
        path = self.root / console.SYSTEM / console.UNIT
        path.write_text('custom')
        for remove in (True, False):
            with self.assertRaises(SystemExit):
                console.deploy(self.root, remove)
        self.assertEqual(path.read_text(), 'custom')

    def test_symlink(self):
        (self.root / 'etc').symlink_to(self.root)
        with self.assertRaises(SystemExit):
            console.deploy(self.root)
        self.assertFalse((self.root / 'systemd').exists())

    def test_live_generator_priority_and_opt_in(self):
        override = next(p for p in console.FILES if p.suffix == '.conf')
        self.assertGreater(override.name, 'live-config_autologin.conf')
        self.assertIn('/run/systemd/generator/getty@tty1.service.d/live-config_autologin.conf', console.GETTY)
        self.assertIn('else exec /sbin/agetty', console.GETTY)
