import subprocess
import unittest

from scripts.console.loading import patch_init


class EarlyLoading(unittest.TestCase):
    def setUp(self):
        self.base = """
mount -t devtmpfs -o nosuid,mode=0755 udev /dev
run_scripts /scripts/init-top
run_scripts /scripts/init-premount
mountroot
"""

    def test_reject_unexpected_init(self):
        for text in ('', self.base * 2):
            with self.assertRaises(ValueError):
                patch_init(text)

    def run_stage(self, args):
        script = patch_init(self.base)
        for line in self.base.strip().splitlines():
            script = script.replace(line, ':')
        script = script.replace('$(cat /proc/cmdline)', args)
        script = script.replace('[ -c /dev/tty1 ]', 'true').replace('>/dev/tty1', '')
        return subprocess.check_output(['dash','-c',script], text=True)

    def test_progress(self):
        stages = self.run_stage('boot=live components persistence quiet splash')
        self.assertIn('L A Z A R U S', stages)
        self.assertLess(stages.index('drivers'), stages.index('midia'))
        self.assertLess(stages.index('midia'), stages.index('montado'))

    def test_recovery_is_quiet(self):
        for args in ('boot=live nosplash', 'boot=live quiet splash debug',
                     'boot=live quiet splash break=mount', 'splash'):
            self.assertEqual(self.run_stage(args), '')
