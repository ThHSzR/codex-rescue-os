import json

import unittest

from rescue_os.core import append_audit, independent_validate, validate_device_mutation


class CoreTests(unittest.TestCase):
    def test_block_device_write_is_always_disabled(self):
        with self.assertRaisesRegex(PermissionError, "explicit confirmation"):
            validate_device_mutation("/dev/sdb")
        with self.assertRaisesRegex(PermissionError, "disabled in V1"):
            validate_device_mutation("/dev/sdb", confirmed=True)


    def test_rejects_non_device_target(self):
        with self.assertRaises(ValueError):
            validate_device_mutation("sdb", confirmed=True)


    def test_audit_round_trip_and_independent_validation(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as directory:
            audit = Path(directory) / "events.jsonl"
            append_audit(audit, "1000", "diagnose", "completed", {"finding_count": 1})
            self.assertEqual(independent_validate(audit), {"valid": True, "events": 1})
            self.assertEqual(json.loads(audit.read_text())["action"], "diagnose")


    def test_audit_rejects_missing_fields(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as directory:
            audit = Path(directory) / "bad.jsonl"
            audit.write_text('{"actor":"1000"}\n')
            with self.assertRaisesRegex(ValueError, "missing required fields"):
                independent_validate(audit)
