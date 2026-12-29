import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from rescue_os import bench, bootfiles, planner, orchestrator, workshop as w


class BootFiles(unittest.TestCase):
    def setUp(self):
        self.addCleanup(os.umask,os.umask(0o077))
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        for obj,key,val in [(w,"ROOT",self.root),(w,"LOG",self.root/"log")]:
            ctx=patch.object(obj,key,val)
            ctx.start()
            self.addCleanup(ctx.stop)

    def stage(self,key,data):
        path=self.root/w.TARGET[key]
        path.write_bytes(b"broken")
        (self.root/(path.name+".good")).write_bytes(data)
        return path

    def roundtrip(self,key,data):
        path=self.stage(key,data)
        plan=w.inspect(key)
        self.assertIsNone(w.commit(key,plan,lambda _: ""))
        self.assertEqual(path.read_bytes(),b"broken")
        approve=lambda prompt:prompt.split()[1]
        token=w.commit(key,plan,approve)
        self.assertEqual(path.read_bytes(),data)
        w.commit(key,{"alvo":w.sha(data)},approve,token)
        self.assertEqual(path.read_bytes(),b"broken")

    def test_fstab(self):
        self.roundtrip("fstab",b"UUID=example / ext4 defaults 0 1\n")

    def test_entry(self):
        self.roundtrip("entrada",b"title Linux\nlinux /vmlinuz\ninitrd /initrd.img\n")

    def test_agent_and_stale_source(self):
        path=self.stage("fstab",b"UUID=a / ext4 defaults 0 1\n")
        case=planner.Case()
        answers=iter([dict(acao="oficina",analise="Examinar",fontes=[]),
                      dict(acao="hipotese",analise="Restaurar",fontes=["oficina"],reparo="oficina_fstab")])
        planner.run(lambda *a:json.dumps(next(answers)),lambda *a:None,case=case)
        target,key,stamp=orchestrator.prepare(case)[:3]
        self.assertEqual((target,key),("oficina","fstab"))
        def approve(prompt):
            (self.root/"fstab.good").write_bytes(b"UUID=b / ext4 defaults 0 1\n")
            return prompt.split()[1]
        with self.assertRaises(ValueError):
            w.commit(key,stamp,approve)
        self.assertEqual(path.read_bytes(),b"broken")

    def test_invalid_backups(self):
        for key,data in [("entrada",b"title Bad\nlinux /../kernel"),("fstab",b"x / ext4 ro\ny / ext4 rw"),
                         ("bcd",b"regf"+bytes(8188)),("efi",b"MZ"),("bootmgr",bytes(1024)),
                         ("initrd",b"random")]:
            with self.subTest(key=key),self.assertRaises(ValueError):
                bootfiles.validate(key,data)

    @unittest.skipUnless(Path("/usr/lib/shim/shimx64.efi.signed").is_file() and shutil.which("objdump"),"shim and binutils")
    def test_real_efi(self):
        data=Path("/usr/lib/shim/shimx64.efi.signed").read_bytes()
        self.roundtrip("efi",data)
        with self.assertRaises(ValueError):
            bootfiles.validate("bootmgr",data)

    @unittest.skipUnless(shutil.which("cpio") and shutil.which("lsinitramfs"),"cpio and initramfs-tools")
    def test_initrd(self):
        import gzip
        (self.root/"init").write_text("#!/bin/sh\nexit 0\n")
        data=subprocess.check_output(["cpio","--quiet","-o","-H","newc"],cwd=self.root,input=b"init\n")
        self.roundtrip("initrd",gzip.compress(data))

    def test_storage_layers(self):
        for dev in ["md0","dm-0"]:
            (self.root/dev/"slaves").mkdir(parents=True)
        md=self.root/"md0/md"
        (md/"dev-x").mkdir(parents=True)
        (md/"dev-x/state").write_text("faulty\n")
        (md/"degraded").write_text("1")
        (md/"raid_disks").write_text("2")
        dm=self.root/"dm-0/dm"
        dm.mkdir()
        (dm/"uuid").write_text("LVM-private")
        result=bench.volumes([{"fstype":"BitLocker"}],self.root)
        self.assertNotIn("private",str(result))
        self.assertEqual(result["BitLocker"],1)
        self.assertEqual(result["camadas"][1]["membros_falhos"],1)
        self.assertEqual(result["camadas"][0]["tipo"],"LVM")
