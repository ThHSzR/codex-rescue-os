import tempfile
import unittest
from unittest.mock import patch
from scripts.console import kingston_loading as usb


class KingstonLoading(unittest.TestCase):
    def test_extents(self):
        last = 4384*512 + 3407872
        for pos,size,*_ in usb.REGIONS:
            self.assertGreaterEqual(pos,last)
            last = pos + size
        self.assertLessEqual(last,usb.END)
        self.assertLess(usb.END,3983360*512)

    def test_rollback_on_readback_error(self):
        with tempfile.TemporaryFile() as f, patch.object(usb.fcntl,'ioctl'):
            f.write(b'0AB00CD0')
            f.flush()
            blocks = [(1,b'AB',b'ab'),(5,b'CD',b'cd')]
            with patch.object(usb,'read',side_effect=[b'??',b'AB',b'CD']):
                with self.assertRaisesRegex(RuntimeError,'readback'):
                    usb.replace(f.fileno(),blocks)
            f.seek(0)
            self.assertEqual(f.read(),b'0AB00CD0')
            usb.replace(f.fileno(),blocks)
            f.seek(0)
            self.assertEqual(f.read(),b'0ab00cd0')

    def test_refuse_changed_region(self):
        with patch.object(usb,'read',return_value=b'changed'):
            with self.assertRaisesRegex(RuntimeError,'unexpected current'):
                usb.plan(-1,1)
