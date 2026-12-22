"""A declared suite budget remains bounded and interrupted runs retain progress."""
import contextlib
import io
import json
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

import verify
from forge_core.common import Blocked

ROOT = Path(__file__).resolve().parents[1]


class QualificationRunnerTests(unittest.TestCase):
    def test_default_and_selected_budget_are_applied_and_recorded(self):
        with tempfile.TemporaryDirectory() as temp:
            for value, expected in ((None, 300), ('900', 900)):
                out = Path(temp).resolve() / str(expected)
                argv = ['verify.py', '--out', str(out)]
                if value is not None:
                    argv += ['--workbench-timeout', value]
                with self.subTest(value=value), patch.object(sys, 'argv', argv), \
                        patch.object(verify, 'command', side_effect=Blocked('QUALIFICATION_TIMEOUT')) as command, \
                        contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(verify.main(), 2)
                self.assertEqual(command.call_args.args[-1], expected)
                report = json.loads((out / 'verification.json').read_text())
                self.assertEqual(report['workbench_timeout_seconds'], expected)
                self.assertEqual((report['status'], report['reason']), ('BLOCKED', 'QUALIFICATION_TIMEOUT'))

    def test_invalid_budget_refused_before_output_creation(self):
        with tempfile.TemporaryDirectory() as temp:
            for value in ('0', '-1', '59', '1801', 'nan', '60.5'):
                out = Path(temp).resolve() / 'report'
                argv = ['verify.py', '--out', str(out), '--workbench-timeout', value]
                with self.subTest(value=value), patch.object(sys, 'argv', argv), \
                        contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error:
                    verify.main()
                self.assertEqual(error.exception.code, 2)
                self.assertFalse(out.exists())

    def test_watchdog_terminates_descendants_and_keeps_log(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            ready, marker = root / 'ready', root / 'survived'
            child = "import pathlib,time; time.sleep(.6); pathlib.Path(%r).write_text('survived')" % str(marker)
            parent = ("import pathlib,subprocess,sys,time; "
                      "subprocess.Popen([sys.executable,'-c',%r]); "
                      "print('started',flush=True); "
                      "pathlib.Path(%r).write_text('ready'); time.sleep(20)") % (child, str(ready))
            # Start the command with a generous startup allowance, then expire
            # its process wait after the child has actually been launched.
            original_wait = subprocess.Popen.wait
            expired = False
            def wait(process, timeout=None):
                nonlocal expired
                if not expired and timeout is not None:
                    deadline = time.monotonic() + 5
                    while not ready.exists() and time.monotonic() < deadline:
                        time.sleep(.01)
                    self.assertTrue(ready.exists(), 'child did not start')
                    expired = True
                    raise subprocess.TimeoutExpired(process.args, timeout)
                return original_wait(process, timeout=timeout)
            with patch.object(subprocess.Popen, 'wait', wait), self.assertRaisesRegex(Blocked, 'QUALIFICATION_TIMEOUT'):
                verify.command([sys.executable, '-c', parent], root, root / 'command.log', 60)
            time.sleep(.7)
            self.assertFalse(marker.exists(), 'descendant survived qualification timeout')
            self.assertIn('started', (root / 'command.log').read_text())

    def test_interrupted_suite_preserves_progress_without_completion_receipt(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            package, out = root / 'package', root / 'results'
            for relative in ('run_tests.py', 'forge_core/__init__.py', 'forge_core/common.py',
                             'tools/test_environment.py'):
                target = package / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / relative, target)
            (package / 'tests').mkdir()
            (package / 'tests/test_progress.py').write_text(
                'import time,unittest\nclass Progress(unittest.TestCase):\n'
                ' def test_a_pass(self): self.assertTrue(True)\n'
                ' def test_b_wait(self): time.sleep(20)\n')
            process = subprocess.Popen([sys.executable, '-B', str(package / 'run_tests.py'), '--out', str(out)],
                                       stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            try:
                deadline = time.monotonic() + 5
                text = ''
                while time.monotonic() < deadline:
                    if (out / 'tests.txt').exists():
                        text = (out / 'tests.txt').read_text()
                        if 'test_b_wait' in text:
                            break
                    time.sleep(.01)
                self.assertIn('test_a_pass', text)
                self.assertIn('... ok', text)
                self.assertIn('test_b_wait', text)
            finally:
                process.terminate()
                try:process.communicate(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill();process.communicate()
            self.assertTrue((out / 'tests.txt').exists())
            self.assertEqual(stat.S_IMODE((out / 'tests.txt').stat().st_mode), 0o600)
            self.assertFalse((out / 'tests.json').exists())
