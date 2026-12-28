from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from rescue_os import nextboot as n, planner


class NextBoot(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root=Path(tmp.name)
        for key,value in [('EFI',root),('LOG',root/'session.jsonl')]:
            effect=patch.object(n,key,value)
            effect.start()
            self.addCleanup(effect.stop)
        self.write('BootOrder',b'\1\0\2\0')
        for key in ['Boot0001','Boot0002']:
            self.write(key,b'\1'+bytes(9))
        self.before=n.snapshot()

    def write(self,name,data):
        (n.EFI/(name+n.GUID)).write_bytes(bytes(4)+data)

    def fake(self,value):
        if value is None:
            (n.EFI/('BootNext'+n.GUID)).unlink()
        else:
            self.write('BootNext',int(value,16).to_bytes(2,'little'))

    def test_never_outside_live(self):
        with patch.object(n,'live',return_value=False),patch.object(n,'change') as write:
            with self.assertRaises(ValueError):
                n.select(self.before,'0002')
            write.assert_not_called()

    def test_operator_only(self):
        with patch.object(n,'live',return_value=True),patch.object(n,'change',side_effect=self.fake):
            n.select(self.before,'0002',lambda _:'')
            self.assertEqual(n.snapshot(),self.before)
            with self.assertRaises(ValueError):
                n.select(self.before,'FFFF')
            n.select(self.before,'0002',lambda prompt:prompt.split()[1])
            self.assertEqual(n.snapshot(),dict(self.before,next='0002'))
            with self.assertRaises(ValueError):
                n.select(self.before,'0001')

    def test_restore_on_partial_failure(self):
        def fault(value):
            self.fake(value)
            if value:
                raise OSError
        with patch.object(n,'live',return_value=True),patch.object(n,'change',side_effect=fault):
            with self.assertRaises(OSError):
                n.select(self.before,'0002',lambda prompt:prompt.split()[1])
        self.assertEqual(n.snapshot(),self.before)

    def test_requires_local_capability(self):
        self.assertNotIn("uefi_proximo",planner.candidates({"uefi":{"selecao_local":False}}))
        self.assertEqual(planner.candidates({"uefi":{"selecao_local":True}})["uefi_proximo"],"uefi")
