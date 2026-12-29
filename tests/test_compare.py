import json
from pathlib import Path
import runpy
import unittest
from unittest.mock import patch

from rescue_os import orchestrator

lab=runpy.run_path(str(Path(__file__).resolve().parents[1]/"scripts/compare-gpt.py"))


class Comparison(unittest.TestCase):
    def test_script_does_not_choose_damaged_backup(self):
        for second in (True,False):
            evidence={"primaria":False,"secundaria":second}
            self.assertEqual(lab["decision"]("script",evidence,None),
                             "restaurar" if second else "preservar")

    def test_manual_adapter(self):
        with patch("builtins.input",return_value="preservar"):
            self.assertEqual(lab["decision"]("manual",{},None),"preservar")

    def test_model_contract_and_cleanup(self):
        before=orchestrator.OPTIONS.copy()
        def answer(binary,env,cwd,evidence,history,question,**kwargs):
            self.assertEqual(orchestrator.OPTIONS[-2:],["--model","fixture"])
            self.assertFalse(kwargs["schema"]["additionalProperties"])
            self.assertEqual(evidence,{"primaria":False})
            return json.dumps({"acao":"restaurar"})
        with patch.object(orchestrator,"ask",side_effect=answer):
            choice=lab["decision"]("codex",{"primaria":False},({},"/tmp","fixture"))
        self.assertEqual(choice,"restaurar")
        self.assertEqual(before,orchestrator.OPTIONS)
