import hashlib
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from rescue_os import orchestrator as chat, planner, repair


def step(action, proposal="nenhum", sources=()):
    return json.dumps(dict(acao=action, reparo=proposal, fontes=sources, analise="Teste"))


def fixture():
    case = planner.Case()
    decide = Mock(side_effect=[step("resolver"), step("hipotese", "live_localhost", ["resolver"])])
    planner.run(decide, Mock(), lambda name: {"localhost": False}, Mock(), case=case)
    return case


class Proposals(unittest.TestCase):
    def setUp(self):
        lab = tempfile.TemporaryDirectory()
        self.addCleanup(lab.cleanup)
        self.root = Path(lab.name)
        self.store = self.root / "vault"
        (self.root / "etc").mkdir(mode=0o755)
        self.path = self.root / "etc/hosts"
        self.path.write_bytes(b"# original\n")
        self.path.chmod(0o644)
        st = self.path.stat()
        self.stamp = f"{st.st_dev}:{st.st_ino}:{repair.digest(self.path.read_bytes())}"

    def execute(self, confirm, check):
        return repair.transaction(self.root, self.store, "localhost", confirm=confirm,
                                  expected=self.stamp, check=check)

    def test_hypothesis_is_not_permission(self):
        with patch.object(chat, "repair_command") as invoke, patch.object(planner, "snapshot", return_value=self.stamp):
            case = fixture()
            offer = chat.prepare(case)
            invoke.assert_not_called()
            chat.apply_offer(offer)
            invoke.assert_called_once_with("/reparar live localhost", self.stamp, case.identifier)

    def test_expiry(self):
        with patch.object(chat, "repair_command") as invoke:
            chat.apply_offer(("live", "dns", self.stamp, "case", -301))
            invoke.assert_not_called()

    def test_reject_injected_or_wrong_target(self):
        for name in ("linux_localhost", "live_dns", "live_localhost;id"):
            case = planner.Case()
            decide = Mock(side_effect=[step("resolver"), step("hipotese", name, ["resolver"])])
            planner.run(decide, Mock(), lambda _: {"localhost": False}, Mock(), case=case)
            self.assertEqual(case.proposal, "nenhum")

    def test_dns_requires_link_route_and_failed_lookup(self):
        data = {"resolver": {"nameserver": False}, "links": {"ipv4": 1, "portadora": 1},
                "rotas": {"ipv4": False}, "dns": {"indisponivel": "falha NSS ou timeout"}}
        self.assertNotIn("live_dns", planner.candidates(data))
        data["rotas"]["ipv4"] = True
        self.assertIn("live_dns", planner.candidates(data))
        data["dns"] = {"resolvido": True}
        self.assertNotIn("live_dns", planner.candidates(data))

    def test_content_changed_before_review(self):
        self.path.write_bytes(b"other")
        confirm = Mock()
        with self.assertRaises(ValueError):
            self.execute(confirm, Mock())
        confirm.assert_not_called()

    def test_wrong_code(self):
        check = Mock()
        self.assertIsNone(self.execute(lambda _: "yes", check))
        check.assert_not_called()
        self.assertFalse(list(self.store.glob("*.bak")))

    def test_functional_failure_reverts(self):
        def fail(action):
            self.assertIn(b"127.0.0.1 localhost", self.path.read_bytes())
            raise subprocess.TimeoutExpired("getent", 8)
        with self.assertRaises(repair.RolledBack):
            self.execute(lambda p: p.split()[-2], fail)
        self.assertEqual(self.path.read_bytes(), b"# original\n")
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o644)

    def test_concurrent_change_preserved(self):
        def conflict(action):
            self.path.write_bytes(b"third party")
            raise ValueError
        with self.assertRaisesRegex(ValueError, "Conflito externo"):
            self.execute(lambda p: p.split()[-2], conflict)
        self.assertEqual(self.path.read_bytes(), b"third party")

    def test_success_and_replay(self):
        check = Mock()
        key = self.execute(lambda p: p.split()[-2], check)
        self.assertEqual((self.store / (key+".bak")).read_bytes(), b"# original\n")
        check.assert_called_once_with("localhost")
        with self.assertRaises(ValueError):
            self.execute(lambda p: p.split()[-2], check)

    def test_executor_hash(self):
        self.assertEqual(hashlib.sha256(Path(repair.__file__).read_bytes()).hexdigest(), chat.REPAIR_HASH)

    def test_functional_localhost(self):
        repair.functional("localhost")
        with patch.object(subprocess, "run", return_value=subprocess.CompletedProcess([], 0, "192.0.2.1 STREAM localhost")):
            with self.assertRaises(ValueError):
                repair.functional("localhost")

    def test_chat_consumes_offer_only_once(self):
        with (patch.object(chat, "LOG", self.root/"audit"), patch.object(chat, "CLI", Path("/bin/true")),
              patch.object(chat.os, "geteuid", return_value=1000),
              patch.object(chat.sp, "run", return_value=subprocess.CompletedProcess([], 0)),
              patch.object(chat, "ask", side_effect=[step("resolver"), step("hipotese", "live_localhost", ["resolver"])]),
              patch.object(planner, "snapshot", return_value=self.stamp),
              patch.object(chat, "repair_command") as invoke,
              patch("builtins.input", side_effect=["/login", "teste", "/aplicar", "/aplicar", "/sair"]),
              patch("builtins.print")):
            with patch("pathlib.Path.read_text", return_value=""):
                chat.chat()
            invoke.assert_called_once()

    def test_expired_approval_writes_nothing(self):
        with patch.object(repair.time, "monotonic", side_effect=[0, 120]):
            with self.assertRaisesRegex(ValueError, "Código expirado"):
                self.execute(lambda p: p.split()[-2], Mock())
        self.assertEqual(self.path.read_bytes(), b"# original\n")
        self.assertFalse(list(self.store.glob("*.bak")))

    def test_proposal_to_rollback_audit(self):
        case = fixture()
        def sandbox(argv, **kwargs):
            self.assertEqual(argv[-4:], ["live", "localhost", "", self.stamp])
            with self.assertRaises(repair.RolledBack):
                repair.transaction(self.root, self.store, argv[-3], expected=argv[-1],
                                   confirm=lambda p: p.split()[-2],
                                   check=Mock(side_effect=ValueError("falha simulada")))
            return subprocess.CompletedProcess([], 4)
        with (patch.object(chat, "LOG", self.root / "audit"),
              patch.object(planner, "snapshot", return_value=self.stamp),
              patch.object(Path, "is_mount", lambda p: p == Path("/run/live/medium")),
              patch.object(chat.sp, "run", side_effect=sandbox)):
            chat.apply_offer(chat.prepare(case))
        log = (self.root / "audit").read_text()
        self.assertIn("rolled_back", log)
        self.assertIn(case.identifier, log)
        self.assertEqual(self.path.read_bytes(), b"# original\n")

    def test_overlay_device_difference_is_not_a_mount(self):
        with patch.object(Path, "is_mount", return_value=True):
            self.assertFalse(repair.file_mount(self.path))
            self.assertTrue(self.execute(lambda p: p.split()[-2], Mock()))

    def test_distinct_mount_ids_block_before_approval(self):
        confirm = Mock()
        with patch.object(repair, "mount_id", side_effect=[101, 102]):
            with self.assertRaisesRegex(ValueError, "montagem recusada"):
                self.execute(confirm, Mock())
        confirm.assert_not_called()

    def test_mount_info_missing_fails_closed(self):
        with patch.object(Path, "read_text", return_value="pos: 0"):
            with self.assertRaisesRegex(ValueError, "montagem indisponível"):
                repair.file_mount(self.path)
