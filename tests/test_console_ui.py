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

    def test_qr_represents_only_fixed_public_url(self):
        self.assertEqual(ui.DEVICE_URL, "https://auth.openai.com/codex/device")
        pixels = []
        for line in ui.qr_lines():
            self.assertEqual(len(line), 37)
            cells = [" ▄▀█".index(c) for c in line]
            pixels.extend(["".join(str(c >> 1) for c in cells),
                           "".join(str(c & 1) for c in cells)])
        self.assertEqual(tuple(pixels[:-1]), ui._QR)
        self.assertTrue(all(row.startswith("0000") and row.endswith("0000") for row in pixels))

    def test_login_qr_no_tty(self):
        with patch('sys.stdout', new_callable=io.StringIO) as out:
            ui.login_qr()
            self.assertIn(ui.DEVICE_URL, out.getvalue())
            self.assertNotIn("\033", out.getvalue())

    def test_qr_terminal_and_compact_preview(self):
        from os import terminal_size
        for height, preview in [(50, True), (25, True)]:
            with (patch('sys.stdout', new_callable=io.StringIO) as out,
                  patch.object(out,'isatty',return_value=True),
                  patch.dict(ui.os.environ, {'TERM':'linux'}, clear=True),
                  patch.object(ui.shutil,'get_terminal_size',return_value=terminal_size((80,height)))):
                ui.login_qr(preview)
                self.assertEqual(out.getvalue().count("\033[30;47m"), 19 if height==25 else 0)
                self.assertIn(ui.DEVICE_URL, out.getvalue())

    def test_large_qr_without_font_symbols(self):
        import re
        rendered = []
        for line in ui.qr_background():
            pixels = []
            for color, spaces in re.findall(r'\x1b\[(40|47)m( +)', line):
                self.assertEqual(len(spaces) % 2, 0)
                pixels.extend(('1' if color == '40' else '0') * (len(spaces)//2))
            self.assertEqual(len(pixels), 37)
            rendered.append(''.join(pixels))
        self.assertEqual(tuple(rendered), ui._QR)

    def test_wait_before_device_code(self):
        from os import terminal_size
        with (patch('sys.stdout', new_callable=io.StringIO) as out,
              patch.object(out, 'isatty', return_value=True),
              patch.dict(ui.os.environ, {'TERM':'linux'}, clear=True),
              patch.object(ui.shutil,'get_terminal_size',return_value=terminal_size((80,50))),
              patch('builtins.input', return_value='') as key):
            ui.login_qr(preview=True)
            key.assert_not_called()
            ui.login_qr()
            key.assert_called_once()
            self.assertTrue(out.getvalue().endswith('\033[2J\033[H'))
