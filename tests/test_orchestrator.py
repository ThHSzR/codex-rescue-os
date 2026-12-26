import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from rescue_os import orchestrator as agent
from rescue_os.core import Finding


class ChatTests(unittest.TestCase):
    def test_redaction_and_unknown_network(self):
        data = dict(platform=dict(machine="amd64", release="6"),
                    filesystem=dict(free_bytes=1024**3),
                    block_devices=dict(json=dict(blockdevices=[
                        dict(type="disk", size="4G", ro=False, rm=True,
                             serial="private", mountpoints=["/private"])])),
                    ip_addresses=dict(json=[dict(operstate="UP", address="private")]),
                    routes=dict(json=None))
        result = agent.summary([Finding(k, "ok", "", v) for k, v in data.items()])
        self.assertNotIn("private", str(result))
        self.assertIsNone(result["rota_padrao_ipv4"])
        self.assertNotIn("Sem rota", agent.offline(result))

    def test_output_is_text_not_command(self):
        with tempfile.TemporaryDirectory() as tmp:
            marker = Path(tmp) / "never"
            def mock(argv, **opts):
                self.assertNotIn("private", str(argv))
                self.assertIn("read-only", argv)
                self.assertIn("private", opts["input"])
                Path(argv[-2]).write_text(f"\x1b[2Jtouch {marker}")
                return subprocess.CompletedProcess(argv, 0)
            with patch.object(agent.sp, "run", side_effect=mock) as call:
                result = agent.ask("mock", {}, tmp, {}, [], "private")
                self.assertEqual(call.call_count, 1)
                self.assertNotIn("\x1b", result)
                self.assertFalse(marker.exists())
                self.assertFalse(list(Path(tmp).iterdir()))

    def test_failure_does_not_expose_provider_error(self):
        with patch.object(agent.sp, "run", return_value=subprocess.CompletedProcess([], 1, stderr="secret")):
            with self.assertRaises(RuntimeError) as exc:
                agent.ask("mock", {}, None, {}, [], "q")
            self.assertNotIn("secret", str(exc.exception))
