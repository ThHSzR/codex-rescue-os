import json
from pathlib import Path
import os
import subprocess
import shutil
import tempfile
import unittest
from unittest.mock import patch
from rescue_os import bench, planner, workshop as w, orchestrator
from rescue_os.core import independent_validate


def approve(prompt):
    return prompt.split()[1]


class Lab(unittest.TestCase):
    def setUp(self):
        self.addCleanup(os.umask,os.umask(0o077))
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.log=self.root/"audit.jsonl"
        for mod,key,value in [(w,"ROOT",self.root),(w,"LOG",self.log),(bench,"LOG",self.log)]:
            effect=patch.object(mod,key,value)
            effect.start()
            self.addCleanup(effect.stop)

    def test_efi(self):
        for key,value in {"SecureBoot":b"\1","SetupMode":b"\0","BootOrder":b"\1\0\2\0","Boot0001":b"x"}.items():
            (self.root/(key+bench.GUID)).write_bytes(bytes(4)+value)
        self.assertEqual(bench.efi(self.root)["referencias_ausentes"],1)
        self.assertEqual(bench.efi(self.root)["SecureBoot"],1)

    def test_refuse(self):
        (self.root/"volume.ext4").symlink_to("/dev/null")
        self.assertFalse(w.offers())
        with self.assertRaises(ValueError):
            w.inspect("ext")
        with self.assertRaises(ValueError):
            bench.run("boot;reboot")

    def test_cancel_and_race(self):
        p=self.root/"volume.ext4"
        p.write_bytes(b"test")
        plan=w.inspect("ext")
        self.assertIsNone(w.commit("ext",plan,lambda _: ""))
        def race(prompt):
            p.write_bytes(b"changed")
            return approve(prompt)
        with self.assertRaises(ValueError):
            w.commit("ext",plan,race)
        self.assertEqual(p.read_bytes(),b"changed")

    @unittest.skipUnless(shutil.which("grub-script-check"),"grub-common")
    def test_grub_agent(self):
        p=self.root/"grub.cfg"
        p.write_bytes(b"menuentry {")
        good=self.root/"grub.cfg.good"
        good.write_bytes(b"menuentry 'Live' {\n echo Live\n}\n")
        case=planner.Case()
        replies=iter([{"acao":"oficina","analise":"examinar cópia","fontes":[]},
                      {"acao":"hipotese","analise":"restaurar cópia","fontes":["oficina"],"reparo":"oficina_grub"}])
        planner.run(lambda *a:json.dumps(next(replies)),lambda *a:None,case=case)
        offer=orchestrator.prepare(case)
        token=w.commit(offer[1],offer[2],approve)
        self.assertEqual(p.read_bytes(),good.read_bytes())
        w.commit("grub",w.inspect("grub"),approve,token)
        self.assertEqual(p.read_bytes(),b"menuentry {")
        self.assertTrue(independent_validate(self.log)["valid"])

    def test_failed_validation_never_commits(self):
        p=self.root/"volume.ext4"
        p.write_bytes(b"broken")
        with patch.object(w,"transform",side_effect=ValueError), self.assertRaises(ValueError):
            w.commit("ext",w.inspect("ext"),approve)
        self.assertEqual(p.read_bytes(),b"broken")
        self.assertEqual(len(list(self.root.glob("*.bak"))),1)

    @unittest.skipUnless(all(shutil.which(x) for x in ("sgdisk","sfdisk")),"gdisk+fdisk")
    def test_move(self):
        p=self.root/"disk.img"
        with p.open("wb") as f:
            f.truncate(8*1024*1024)
        w.cmd("sfdisk",str(p),stdin=b"label: gpt\nstart=2048,size=2048\n")
        with p.open("r+b") as f:
            f.seek(2048*512)
            f.write(b"payload")
        (self.root/"setor.txt").write_text("8192")
        before=w.sha(p.read_bytes())
        token=w.commit("gpt",w.inspect("gpt"),approve)
        self.assertEqual(p.read_bytes()[8192*512:8192*512+7],b"payload")
        w.commit("gpt",{"alvo":w.sha(p.read_bytes())},approve,token)
        self.assertEqual(w.sha(p.read_bytes()),before)

    @unittest.skipUnless(all(shutil.which(x) for x in ("mkfs.ext4","e2fsck","dumpe2fs","debugfs")),"e2fsprogs")
    def test_ext(self):
        p=self.root/"volume.ext4"
        with p.open("wb") as f:
            f.truncate(16*1024*1024)
        w.cmd("mkfs.ext4","-q",str(p))
        w.cmd("debugfs","-w","-R","set_super_value free_blocks_count 1",str(p))
        before=w.sha(p.read_bytes())
        w.commit("ext",w.inspect("ext"),approve)
        self.assertNotEqual(before,w.sha(p.read_bytes()))
        w.cmd("e2fsck","-fn",str(p))

    def test_report(self):
        with patch.object(bench,"collect",return_value={"ok":True}):
            p=bench.report()
        self.assertEqual(p.stat().st_mode & 0o777,0o600)
        self.assertEqual(set(json.loads(p.read_text())["sondas"]),set(bench.CATALOG))
