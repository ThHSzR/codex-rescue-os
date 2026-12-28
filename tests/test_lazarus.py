import io
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from rescue_os import console_ui as ui
from scripts.console import install, loading, migrate, kingston_loading as usb


class Lazarus(unittest.TestCase):
    def test_brand_on_boot(self):
        for text in (install.ART, loading.ART):
            self.assertIn('L A Z A R U S   O S', text)
        self.assertIn('Lazarus OS', install.SPLASH)

    def test_terminal_width(self):
        for width in (60, 66, 73, 74, 80):
            with patch.object(ui.shutil, 'get_terminal_size', return_value=os.terminal_size((width, 24))), \
                 patch('sys.stdout', new_callable=io.StringIO) as out:
                ui.header('Diagnóstico assistido')
            self.assertIn('LAZARUS OS', out.getvalue())
            self.assertLessEqual(max(map(len, out.getvalue().splitlines())), width)

    def test_refuse_wrong_source(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            bad = root/next(iter(migrate.PREVIOUS))
            bad.parent.mkdir(parents=True)
            bad.write_text('local changes')
            with self.assertRaises(ValueError):
                migrate.plan(root, install.FILES)
            self.assertEqual(bad.read_text(), 'local changes')

    def test_upgrade_keeps_output_and_offsets(self):
        before = usb.REGIONS.copy()
        with patch.object(usb, 'SAVE'), patch.object(usb,'REGIONS',before.copy()), \
             patch.object(usb,'IMAGES',usb.IMAGES.copy()):
            usb.from_stage20()
            self.assertEqual(usb.SAVE.name,'lazarus-backup')
            for a,b in zip(before,usb.REGIONS,strict=True):
                self.assertEqual(a[:2],b[:2])
                self.assertEqual(a[3],b[3])
                self.assertNotEqual(a[2],b[2])
