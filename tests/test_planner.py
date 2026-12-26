import json
import unittest
from unittest.mock import Mock, patch

from rescue_os import planner


def decision(action, refs=()):
    return json.dumps(dict(acao=action, fontes=refs, analise="Teste"))


class PlannerTests(unittest.TestCase):
    def setUp(self):
        self.audit = Mock()
        self.show = Mock()

    def test_branch_by_evidence(self):
        def choose(state, schema, timeout):
            observed = state["resultados"]
            if not observed:
                return decision("links")
            if not observed["links"]["ok"]:
                return decision("inconclusivo", ["links"])
            if "rotas" not in observed:
                return decision("rotas", ["links"])
            return decision("hipotese", ["rotas"])
        for connected, expected in [(True, ["links", "rotas"]), (False, ["links"])]:
            calls = []
            def check(name):
                calls.append(name)
                return {"ok": connected}
            planner.run(choose, self.audit, check, self.show)
            self.assertEqual(calls, expected)

    def test_refuse_unknown_tool_arguments_or_fabricated_source(self):
        for raw in (decision("/reparar live dns"), decision("sudo"), decision("dns", ["rotas"]),
                    '[]', '{"acao":"links","analise":"ok","fontes":[],"cmd":"id"}'):
            read = Mock()
            result = planner.run(Mock(return_value=raw), self.audit, read, self.show)
            self.assertIn("Inconclusivo", result)
            read.assert_not_called()

    def test_no_repeat(self):
        read = Mock(return_value={"ok": True})
        planner.run(Mock(return_value=decision("links")), self.audit, read, self.show)
        read.assert_called_once_with("links")

    def test_no_diagnosis_from_failed_probe(self):
        choose = Mock(side_effect=[decision("io"), decision("hipotese", ["io"])])
        result = planner.run(choose, self.audit, Mock(side_effect=OSError), self.show)
        self.assertIn("Inconclusivo", result)

    def test_resume(self):
        case = planner.Case()
        read = Mock(return_value={"sensivel": "NAO_LOGAR"})
        choose = Mock(side_effect=[decision("links"), RuntimeError()])
        with self.assertRaises(RuntimeError):
            planner.run(choose, self.audit, read, self.show, case=case)
        def resume(state, schema, timeout):
            self.assertNotIn("links", state["disponiveis"])
            self.assertIn("links", state["resultados"])
            return decision("hipotese", ["links"])
        planner.run(resume, self.audit, read, self.show, case=case)
        read.assert_called_once()
        self.assertNotIn("NAO_LOGAR", str(self.audit.mock_calls))

    def test_limit(self):
        def greedy(state, schema, timeout):
            return decision(next(iter(state["disponiveis"]), "dns"))
        read = Mock(return_value={})
        planner.run(greedy, self.audit, read, self.show)
        self.assertEqual(read.call_count, planner.LIMIT)

    def test_timeout(self):
        choose = Mock()
        planner.run(choose, self.audit, budget=0)
        choose.assert_not_called()

    def test_dns_avoids_external_lookup_without_link(self):
        with patch.object(planner, "probe", return_value="[]") as probe:
            result = planner.collect("dns")
            self.assertIn("indisponivel", result)
            probe.assert_called_once_with(["ip", "-j", "address", "show"])

    def test_logged_in_chat_uses_model_and_resumes_same_case(self):
        from rescue_os import orchestrator as chat
        from subprocess import CompletedProcess
        from pathlib import Path
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "events"
            answers = [decision("memoria"), RuntimeError("offline"),
                       decision("hipotese", ["memoria"])]
            with (patch.object(chat, "LOG", log), patch.object(chat, "CLI", Path("/bin/true")),
                  patch.object(chat.os, "geteuid", return_value=1000),
                  patch.object(chat.sp, "run", return_value=CompletedProcess([], 0)),
                  patch.object(chat, "diagnose", side_effect=AssertionError("coleta genérica")),
                  patch.object(chat, "ask", side_effect=answers) as ask,
                  patch("builtins.input", side_effect=["/login", "relato privado", "/retomar", "/sair"]),
                  patch("builtins.print")):
                chat.chat()
            events = [json.loads(row) for row in log.read_text().splitlines()]
            tagged = [e for e in events if e["action"] == "planner"]
            self.assertEqual([e["result"] for e in tagged],
                             ["selected", "observed", "interrupted", "hipotese"])
            self.assertEqual(len({e["evidence"]["case"] for e in tagged}), 1)
            self.assertNotIn("relato privado", log.read_text())
            self.assertEqual(ask.call_args.args[-1], "relato privado")
