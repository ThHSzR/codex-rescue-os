import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from rescue_os import offline as o, recovery as r, workshop as w, planner


class Offline(unittest.TestCase):
    def setUp(self):
        self.addCleanup(os.umask,os.umask(0o077))
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.src=self.root/"perfil"
        self.src.mkdir()
        self.dest=self.root/"copia"

    def test_windows_linux(self):
        for name,data in (("etc/fstab",b"dev / ext4 defaults 0 1\nbad\n"),
                          ("Windows/System32/config/SYSTEM",b"regf"),
                          ("boot/vmlinuz-1",b"kernel"),("Boot/BCD",b"xxx")):
            path=self.src/name
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(data)
        with patch.object(o,"ROOT",self.src),patch.object(Path,"is_mount",return_value=True):
            facts=planner.collect("sistema")
        self.assertEqual(facts["fstab_raizes"],1)
        self.assertEqual(facts["fstab_linhas_suspeitas"],1)
        self.assertEqual(facts["sem_initrd_debian"],1)
        self.assertEqual(facts["Windows/System32/config/SYSTEM"],"assinatura presente")
        self.assertEqual(facts["Boot/BCD"],"assinatura inesperada")

    def test_profile(self):
        (self.src/"sub").mkdir()
        (self.src/"sub"/"teste ç").write_bytes(b"arquivo")
        (self.src/"link").symlink_to("/etc")
        os.mkfifo(self.src/"pipe")
        result=o.copy_verified(self.src,self.dest)
        self.assertEqual(result,{"arquivos":1,"bytes":7,"ignorados":2})
        self.assertEqual(o.verify(self.dest),result)
        target=self.dest/"dados/sub/teste ç"
        target.write_bytes(b"alterou")
        with self.assertRaises(ValueError):
            o.verify(self.dest)
        with self.assertRaises(ValueError):
            o.copy_verified(self.src,self.dest)
        self.assertEqual((self.src/"sub/teste ç").read_bytes(),b"arquivo")

    def test_removal(self):
        (self.src/"x").write_bytes(b"a")
        def mismatch():
            raise ValueError
        with self.assertRaises(ValueError):
            o.copy_verified(self.src,self.dest,mismatch)
        self.assertFalse((self.dest/"resultado.json").exists())

    def test_symlink_and_traversal(self):
        (self.src/"Boot").symlink_to(self.root)
        self.assertEqual(o.probe(self.src)["Boot/BCD"],"inconclusivo")
        with self.assertRaises(ValueError):
            o.copy_verified(self.src,self.src/"loop")

    @unittest.skipUnless(shutil.which("ddrescue") and shutil.which("ddrescuelog"),"gddrescue")
    def test_partial(self):
        src=self.src/"source"
        src.write_bytes(os.urandom(65536))
        self.dest.mkdir()
        image=self.dest/"disk.img"
        log=self.dest/"map"
        subprocess.run(["ddrescue","-q","-s","4096",src,image,log],check=True)
        (self.dest/"partial.json").write_text(json.dumps(r.partial(self.dest,"A")))
        with self.assertRaises(ValueError):
            r.resume_check(self.dest,"B")
        r.resume_check(self.dest,"A")
        with src.open("rb") as stream:
            digest=r.transfer(stream.fileno(),self.dest,65536)
        self.assertEqual(digest,hashlib.sha256(src.read_bytes()).hexdigest())
        with self.assertRaises(ValueError):
            r.resume_check(self.dest,"A")

    def test_map_tamper(self):
        for file in ("disk.img","map"):
            (self.src/file).write_bytes(b"original")
        (self.src/"partial.json").write_text(json.dumps(r.partial(self.src,"A")))
        (self.src/"map").write_bytes(b"changed")
        with self.assertRaises(ValueError):
            r.resume_check(self.src,"A")

    @unittest.skipUnless(shutil.which("mkfs.fat") and shutil.which("fsck.fat"),"dosfstools")
    def test_fat(self):
        path=self.root/"volume.fat"
        with path.open("wb") as stream:
            stream.truncate(4*1024**2)
        w.cmd("mkfs.fat",str(path))
        with patch.object(w,"ROOT",self.root),patch.object(w,"LOG",self.root/"audit.jsonl"):
            self.assertIn("zero",w.scan()["fat"])
            token=w.commit("fat",w.inspect("fat"),lambda text:text.split()[1])
            self.assertTrue(token)
