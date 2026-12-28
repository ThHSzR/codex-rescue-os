"""Offline checks. The pinned ISO comparison runs only in the build workspace."""
import hashlib
from pathlib import Path
import unittest
from unittest.mock import patch

from scripts.console import direct, kingston_loading as usb


class DirectBoot(unittest.TestCase):
    def test_changes_limited_to_known_extents(self):
        expected = {(sector*2048,size) for sector,size,_ in direct.CONFIGS+direct.MANIFESTS}
        expected.add((1419730944,114076087))
        self.assertEqual(expected,{row[:2] for row in usb.REGIONS})
        self.assertEqual(len(usb.REGIONS),6)
        with patch.object(usb,'SAVE'), patch.object(usb,'REGIONS',usb.REGIONS.copy()), \
             patch.object(usb,'IMAGES',usb.IMAGES.copy()):
            usb.from_stage21()
            self.assertEqual(usb.SAVE.name,'phoenix-backup')
            self.assertTrue(all(a != b for _,_,a,b in usb.REGIONS))

    @unittest.skipUnless(Path('outputs/lazarus-direct.iso').exists(), 'pinned build artifact unavailable')
    def test_release_image(self):
        usb_images = usb.IMAGES.copy()
        with patch.object(usb,'SAVE'), patch.object(usb,'REGIONS',usb.REGIONS.copy()), \
             patch.object(usb,'IMAGES',usb_images):
            usb.from_stage21()
            with open(usb.IMAGES[1][0],'rb') as out:
                self.assertEqual(hashlib.file_digest(out,'sha256').hexdigest(),usb.IMAGES[1][1])
                for pos,n,_,new in usb.REGIONS:
                    out.seek(pos)
                    self.assertEqual(hashlib.sha256(out.read(n)).hexdigest(),new)
                for sector,n,name in direct.CONFIGS:
                    out.seek(sector*2048)
                    data=out.read(n)
                    if name.startswith('boot/'):
                        self.assertIn(b'set timeout=0\n',data)
                        self.assertIn(b'set default=0\n',data)
                        self.assertIn(b'set timeout_style=hidden\n',data)
                    elif name.endswith('/isolinux.cfg'):
                        self.assertEqual(data.strip().splitlines(),[b'default live-amd64',b'prompt 0',b'include live.cfg'])
                    else:
                        self.assertTrue(data.startswith(b'label live-amd64\n'))
                    if not name.endswith('/isolinux.cfg'):
                        self.assertIn(b'Lazarus OS',data)
                        self.assertIn(b'persistence-label=RESCUE-PERSIST',data)
                    for sector,length,algo in direct.MANIFESTS:
                        out.seek(sector*2048)
                        line=(hashlib.new(algo,data).hexdigest()+'  ./'+name).encode()
                        self.assertIn(line,out.read(length).splitlines())
