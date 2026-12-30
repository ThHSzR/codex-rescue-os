import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from rescue_os import workshop as w, planner, bench, orchestrator
from rescue_os.core import independent_validate


class Isolation(unittest.TestCase):
    def setUp(self):
        self.addCleanup(os.umask,os.umask(0o077))
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root=Path(tmp.name)
        for mod,key,val in [(w,"ROOT",root),(w,"LOG",root/"audit"),(bench,"LOG",root/"audit")]:
            ctx=patch.object(mod,key,val)
            ctx.start()
            self.addCleanup(ctx.stop)
        self.sample=root/"amostra.bin"
        self.indicators=root/"indicadores.sha256"
        self.original=b"Inert sample test - no executable content"
        self.sample.write_bytes(self.original)
        self.indicators.write_text(w.sha(self.original).upper()+"\n")

    def test_agent_restore(self):
        result=planner.collect("triagem")
        self.assertTrue(result["coincidencia_exata"])
        self.assertNotIn(w.sha(self.original),str(result))
        case=planner.Case()
        replies=iter([dict(acao="oficina",analise="Verificar",fontes=[]),
                      dict(acao="hipotese",analise="Isolar",fontes=["oficina"],reparo="oficina_quarentena")])
        planner.run(lambda *a:json.dumps(next(replies)),lambda *a:None,case=case)
        offer=orchestrator.prepare(case)
        self.assertEqual(offer[:2],("oficina","quarentena"))
        approve=lambda prompt:prompt.split()[1]
        token=w.commit(offer[1],offer[2],approve)
        self.assertTrue(self.sample.read_bytes().startswith(b"LAZARUS:QUARANTINE:"))
        backup=w.ROOT/(token+".bak")
        self.assertEqual(backup.stat().st_mode&0o777,0o600)
        self.assertEqual(backup.read_bytes(),self.original)
        w.commit(offer[1],{"alvo":w.sha(self.sample.read_bytes())},approve,token)
        self.assertEqual(self.sample.read_bytes(),self.original)
        self.assertTrue(independent_validate(w.LOG)["valid"])
        self.assertNotIn(w.sha(self.original),w.LOG.read_text())

    def test_refusal_and_changed_list(self):
        stamp=w.inspect("quarentena")
        self.assertIsNone(w.commit("quarentena",stamp,lambda _: ""))
        def change(prompt):
            self.indicators.write_text(w.sha(b"different"))
            return prompt.split()[1]
        with self.assertRaises(ValueError):
            w.commit("quarentena",stamp,change)
        self.assertFalse(w.triage()["coincidencia_exata"])
        self.assertNotIn("quarentena",w.offers())
        self.assertEqual(self.original,self.sample.read_bytes())

    def test_invalid_list_and_symlink(self):
        self.indicators.write_text("bad")
        with self.assertRaises(ValueError):
            w.inspect("quarentena")
        self.indicators.unlink()
        self.indicators.symlink_to(self.sample)
        with self.assertRaises(ValueError):
            w.triage()
