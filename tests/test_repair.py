import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from rescue_os import repair, orchestrator
from rescue_os.investigation import investigate


def approve(prompt):
    return prompt.split()[-2]


class Lab(unittest.TestCase):
    def setUp(self):
        lab = tempfile.TemporaryDirectory()
        self.addCleanup(lab.cleanup)
        self.root = Path(lab.name)
        self.store = self.root / "backup"
        (self.root / "etc").mkdir(mode=0o755)
        self.hosts = self.root / "etc/hosts"
        self.original = b"# fixture\n"
        self.hosts.write_bytes(self.original)
        self.hosts.chmod(0o644)

    def execute(self, **kw):
        return repair.transaction(self.root, self.store, "localhost", **kw)

    def test_unsafe_mode(self):
        self.hosts.chmod(0o664)
        with self.assertRaises(ValueError):
            self.execute(confirm=approve)

    def test_refusal(self):
        self.assertIsNone(self.execute(confirm=lambda _: "sim"))
        self.assertEqual(self.hosts.read_bytes(), self.original)

    def test_rollback_and_conflict(self):
        key = self.execute(confirm=approve)
        self.assertIn(b"127.0.0.1 localhost", self.hosts.read_bytes())
        self.execute(confirm=approve, undo=key)
        self.assertEqual(self.hosts.read_bytes(), self.original)
        self.hosts.write_bytes(b"other")
        with self.assertRaises(ValueError):
            self.execute(confirm=approve, undo=key)

    def test_check_failure_restores(self):
        with patch.object(repair, "verify", side_effect=ValueError("fault")):
            with self.assertRaises(ValueError):
                self.execute(confirm=approve)
        self.assertEqual(self.hosts.read_bytes(), self.original)

    def test_dns(self):
        dns = self.root / "etc/resolv.conf"
        dns.write_bytes(b"search example.test\n")
        dns.chmod(0o644)
        with self.assertRaises(ValueError):
            repair.transaction(self.root, self.store, "dns", "bad", confirm=approve)
        repair.transaction(self.root, self.store, "dns", "192.0.2.1", confirm=approve)
        self.assertEqual(dns.read_bytes(), b"search example.test\nnameserver 192.0.2.1\n")
        with self.assertRaises(ValueError):
            repair.transaction(self.root, self.store, "dns", "192.0.2.2", confirm=approve)

    def test_symlink_and_tamper(self):
        key = self.execute(confirm=approve)
        (self.store / (key + ".bak")).write_bytes(b"tampered")
        with self.assertRaises(ValueError):
            self.execute(confirm=approve, undo=key)
        self.hosts.unlink()
        self.hosts.symlink_to("/etc/hosts")
        with self.assertRaises(ValueError):
            self.execute(confirm=approve)

    def test_change_during_confirmation(self):
        def edit(prompt):
            self.hosts.write_bytes(b"new")
            return approve(prompt)
        with self.assertRaises(ValueError):
            self.execute(confirm=edit)
        self.assertEqual(self.hosts.read_bytes(), b"new")

    def test_reject_command_injection(self):
        with patch.object(orchestrator.sp, "run") as call:
            orchestrator.repair_command("/reparar live dns; touch x")
            orchestrator.repair_command("/reparar /dev/sda localhost")
            call.assert_not_called()

    def test_do_not_offer_managed_file_or_dns_without_route(self):
        etc = self.root / "etc"
        self.hosts.unlink()
        self.hosts.symlink_to("/etc/hosts")
        (etc / "resolv.conf").touch(mode=0o644)
        info = {"hosts": False, "resolv.conf": False, "links": 0, "rota_ipv4": False}
        notes = list(agent for agent in orchestrator.recommendations(info, etc))
        self.assertEqual(len(notes), 2)
        self.assertNotIn("/reparar", str(notes))

    def test_adaptive(self):
        info = dict(links_ativos=0, rota_padrao_ipv4=False, discos=[], livre_raiz_MiB=600)
        with patch("rescue_os.investigation.probe", return_value=None) as call:
            self.assertIn("rede", investigate("internet caiu", info))
            call.assert_not_called()
            result = investigate("não inicia", info)
            self.assertIn("boot", result)
            self.assertIn("armazenamento", result)
            self.assertNotIn("rede", result)
