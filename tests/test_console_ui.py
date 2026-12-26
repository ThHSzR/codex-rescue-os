import io
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from rescue_os import console_ui as ui, menu


class Console(unittest.TestCase):
    def test_default_and_invalid_preference(self):
        with tempfile.TemporaryDirectory() as d, patch.object(ui, 'PREF', Path(d)/'layout'):
            self.assertEqual(ui.preferred(), 'br')
            ui.PREF.write_text('us; id')
            self.assertEqual(ui.preferred(), 'br')
            ui.PREF.write_text('intl\n')
            self.assertEqual(ui.preferred(), 'intl')

    def test_never_load_on_host(self):
        with patch.object(ui.sys.stdin, 'isatty', return_value=False), patch.object(ui, 'keymap') as compile_map:
            self.assertFalse(ui.apply('br'))
            compile_map.assert_not_called()

    def test_switch_and_save(self):
        with (tempfile.TemporaryDirectory() as d, patch.object(ui, 'PREF', Path(d)/'layout'),
              patch.object(ui, 'active', None), patch.object(ui.sys.stdin, 'isatty', return_value=True),
              patch.object(ui.os, 'ttyname', return_value='/dev/tty1'),
              patch.object(Path, 'is_mount', return_value=True),
              patch.object(Path, 'read_text', return_value='boot=live'),
              patch.object(ui, 'keymap', return_value=b'map'),
              patch.object(subprocess, 'run') as run):
            self.assertTrue(ui.apply('us', save=True))
            self.assertEqual(ui.PREF.read_bytes(), b'us\n')
            self.assertEqual(ui.active, 'us')
            self.assertEqual(run.call_args.kwargs['input'], b'map')
            run.side_effect = subprocess.CalledProcessError(1, 'loadkeys')
            self.assertFalse(ui.apply('br', save=True))
            self.assertEqual(ui.active, 'us')
            self.assertEqual(ui.PREF.read_bytes(), b'us\n')

    def test_menu_keyboard(self):
        with (patch('builtins.input', side_effect=['6','1','','0']),
              patch.object(ui, 'apply', return_value=True) as apply,
              patch('sys.stdout', new_callable=io.StringIO) as out):
            menu.menu()
            apply.assert_called_once_with('br', save=True)
            self.assertIn('ABNT2', out.getvalue())
            self.assertNotIn('\033', out.getvalue())

    @unittest.skipUnless(Path('/usr/bin/ckbcomp').is_file() and Path('/usr/bin/loadkeys').is_file(), 'kbd e ckbcomp')
    def test_real_maps_without_loading(self):
        for key in ui.LAYOUTS:
            data = ui.keymap(key)
            result = subprocess.run(['/usr/bin/loadkeys', '-b', '-u', '-'], input=data,
                                    check=True, capture_output=True, timeout=15)
            self.assertTrue(result.stdout.startswith(b'bkeymap'))
            if key == 'br':
                for pair in (b'39 = +U+00e7 +U+00c7', b'89 = U+002f U+003f',
                             b'86 = U+005c U+007c', b'53 = U+003b U+003a'):
                    self.assertIn(pair, data)
