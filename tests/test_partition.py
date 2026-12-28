from pathlib import Path
import os
import shutil
import tempfile
from unittest import TestCase, skipUnless
from unittest.mock import patch
from rescue_os import workshop as w, partition as part


def approve(message):
    return message.split()[1]


@skipUnless(shutil.which("sfdisk") and shutil.which("sgdisk"),"fdisk and gdisk")
class Partition(TestCase):
    def setUp(self):
        self.addCleanup(os.umask,os.umask(0o077))
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root=Path(folder.name)
        self.path=self.root/"disk.img"
        with self.path.open("wb") as stream:
            stream.truncate(8*1024*1024)
        for key,val in (("ROOT",self.root),("LOG",self.root/"audit.jsonl")):
            mock=patch.object(w,key,val)
            mock.start()
            self.addCleanup(mock.stop)

    def apply(self,action):
        return w.commit(action,w.inspect(action),approve)

    def setup_table(self,label):
        w.cmd("sfdisk",str(self.path),stdin=f"label: {label}\nstart=2048,size=2048\n".encode())
        with self.path.open("r+b") as f:
            f.seek(2048*512)
            f.write(b"payload")

    def test_create_and_return(self):
        for action in ("novagpt","novambr"):
            token=self.apply(action)
            self.assertEqual(part.layout(self.path,w.cmd)[1]["start"],2048)
            with self.assertRaises(ValueError):
                w.inspect(action)
            w.commit(action,{"alvo":w.sha(self.path.read_bytes())},approve,token)
            self.assertFalse(any(self.path.read_bytes()))

    def test_gpt_primary_and_reject_both_corrupt(self):
        self.setup_table("gpt")
        original=self.path.read_bytes()
        with self.path.open("r+b") as f:
            f.seek(512)
            f.write(b"BROKEN!!")
        self.apply("recuperargpt")
        self.assertEqual(original,self.path.read_bytes())
        with self.assertRaises(ValueError):
            w.inspect("recuperargpt")
        with self.path.open("r+b") as f:
            for offset in (512,len(original)-512):
                f.seek(offset)
                f.write(b"BROKEN!!")
        with self.assertRaises(ValueError):
            w.inspect("recuperargpt")

    def test_mbr_move_and_grow(self):
        self.setup_table("dos")
        (self.root/"setor.txt").write_text("8192")
        self.apply("mbr")
        (self.root/"tamanho.txt").write_text("4096")
        self.apply("ampliar")
        _,p=part.layout(self.path,w.cmd)
        self.assertEqual((p["start"],p["size"]),(8192,4096))
        self.assertEqual(self.path.read_bytes()[8192*512:8192*512+7],b"payload")

    def test_block_occupied_and_changed_plan(self):
        self.setup_table("gpt")
        (self.root/"tamanho.txt").write_text("4096")
        plan=w.inspect("ampliar")
        (self.root/"tamanho.txt").write_text("6144")
        with self.assertRaises(ValueError):
            w.commit("ampliar",plan,approve)
        with self.path.open("r+b") as f:
            f.seek(4096*512)
            f.write(b"occupied")
        with self.assertRaises(ValueError):
            w.inspect("ampliar")

    def test_automatic_return_and_concurrent_change(self):
        before=self.path.read_bytes()
        with patch.object(w,"validate_installed",side_effect=ValueError),self.assertRaises(ValueError):
            self.apply("novambr")
        self.assertEqual(self.path.read_bytes(),before)
        self.assertIn('"revertido"',w.LOG.read_text().splitlines()[-1])
        def intervening(path,expected):
            path.write_bytes(b"other")
            raise ValueError
        with patch.object(w,"validate_installed",side_effect=intervening),self.assertRaises(ValueError):
            self.apply("novambr")
        self.assertEqual(self.path.read_bytes(),b"other")
        self.assertIn('"revisao_manual"',w.LOG.read_text().splitlines()[-1])

    def test_planner_proposes_without_executing(self):
        import json
        from rescue_os import planner, orchestrator
        self.setup_table("gpt")
        with self.path.open("r+b") as f:
            f.seek(512)
            f.write(bytes(8))
        before=self.path.read_bytes()
        replies=iter([dict(acao="oficina",analise="Verificar a cópia",fontes=[]),
                      dict(acao="hipotese",analise="Revisar GPT na cópia",fontes=["oficina"],
                           reparo="oficina_recuperargpt")])
        case=planner.Case()
        planner.run(lambda *args:json.dumps(next(replies)),lambda *args:None,case=case)
        offer=orchestrator.prepare(case)
        self.assertEqual(offer[:2],("oficina","recuperargpt"))
        self.assertEqual(before,self.path.read_bytes())
        with patch.object(w,"commit",return_value=None) as action:
            orchestrator.apply_offer(offer)
            action.assert_called_once_with("recuperargpt",offer[2])

    def test_conflicting_valid_gpt_headers(self):
        import struct
        import zlib
        self.setup_table("gpt")
        image=bytearray(self.path.read_bytes())
        image[512+56]^=1  # A different disk GUID, with a valid primary CRC.
        struct.pack_into("<I",image,512+16,0)
        struct.pack_into("<I",image,512+16,zlib.crc32(image[512:512+92]))
        self.path.write_bytes(image)
        with self.assertRaises(ValueError):
            w.inspect("recuperargpt")
        self.assertEqual(self.path.read_bytes(),image)

    def test_no_room_before_backup_gpt(self):
        self.setup_table("gpt")
        original=self.path.read_bytes()
        # Fits the file exactly but would consume the backup GPT.
        (self.root/"tamanho.txt").write_text("14336")
        with self.assertRaises(ValueError):
            w.inspect("ampliar")
        self.assertEqual(self.path.read_bytes(),original)
