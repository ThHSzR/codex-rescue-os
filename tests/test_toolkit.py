import os
from pathlib import Path
import runpy
import shutil
import subprocess
import tempfile
import unittest


class LauncherTest(unittest.TestCase):
    def test_relative_absolute_and_path(self):
        module = Path(__file__).resolve().parents[1] / "scripts/console/toolkit.py"
        launcher = runpy.run_path(str(module))["launcher"]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "kit local"
            for folder in ("bin", "lib", "programs"):
                (root / folder).mkdir(parents=True)
            shutil.copy("/bin/echo", root / "programs/mock")
            script = root / "bin/mock"
            script.write_text(launcher("mock"))
            script.chmod(0o700)
            env = dict(os.environ, PATH=f"{script.parent}:/usr/bin:/bin")
            for command, cwd in (("./mock", script.parent), (str(script), tmp), ("mock", tmp)):
                with self.subTest(command=command):
                    out = subprocess.check_output([command, "a b", "*"], cwd=cwd, env=env)
                    self.assertEqual(out, b"a b *\n")
