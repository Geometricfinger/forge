"""The local operator can scan real folders without executing source or hiding gaps."""
import http.client
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

from forge_core import corpus, folder_scan
from forge_core.common import Blocked
from forge_core.server import Console
from forge_core.workspace import initialize


class FolderScanHTTPTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name).resolve()
        self.source = self.root / 'source'
        self.source.mkdir()
        self.marker = self.root / 'executed'
        self.code = self.source / 'helpers.py'
        self.code.write_text("from pathlib import Path\n"
                             f"Path({str(self.marker)!r}).write_text('executed')\n"
                             "def scale(value):\n    return value * 2\n")
        self.app = initialize(self.root / 'home')
        self.server = Console(self.app)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        if self.server.worker:
            self.server.worker.join(60)
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(10)
        self.temp.cleanup()

    def request(self, path, body=None, *, auth=True, origin=None):
        conn = http.client.HTTPConnection('127.0.0.1', self.server.server_address[1], timeout=15)
        headers = {'Content-Type': 'application/json'}
        if auth:
            headers['Authorization'] = 'Bearer ' + self.server.token
        if origin:
            headers['Origin'] = origin
        conn.request('GET' if body is None else 'POST', path,
                     None if body is None else json.dumps(body), headers)
        result = conn.getresponse()
        status, raw = result.status, result.read()
        conn.close()
        return status, json.loads(raw)

    def start(self, run_id='sample', **extra):
        return self.request('/api/corpus-run', {'source_root': str(self.source), 'run_id': run_id, **extra})

    def finish(self):
        self.server.worker.join(60)
        self.assertFalse(self.server.worker.is_alive(), 'folder scan did not finish')
        status, state = self.request('/api/state')
        self.assertEqual(status, 200)
        return state['operation']

    def test_scan_search_and_resume_without_executing_or_changing_source(self):
        original = self.code.read_bytes()
        self.assertEqual(self.start(), (200, {'started': True, 'run_id': 'sample'}))
        result = self.finish()
        self.assertEqual(result['result'], 'COMPLETED_FOR_SELECTED_CONTAINERS')
        self.assertEqual(result['coverage']['inspected_containers'], 1)
        self.assertFalse(result['upstream_code_executed'])
        status, search = self.request('/api/corpus?run=sample&q=scale')
        self.assertEqual(status, 200)
        self.assertIn('scale', [row['name'] for row in search['results']])
        self.assertEqual(self.start()[0], 200)
        self.assertEqual(self.finish()['result'], 'COMPLETED_FOR_SELECTED_CONTAINERS')
        self.assertFalse(self.marker.exists())
        self.assertEqual(self.code.read_bytes(), original)
        self.assertEqual([p.name for p in self.source.iterdir()], ['helpers.py'])

    def test_changed_folder_preserves_previous_run_and_requires_new_name(self):
        self.start(); self.finish()
        report = self.app.home / 'corpora/sample/corpus.json'
        previous = report.read_bytes()
        self.code.write_text('def changed():\n    return 3\n')
        self.start()
        result = self.finish()
        self.assertEqual(result['status'], 'BLOCKED')
        self.assertEqual(result['reason'], 'CORPUS_BINDING_CHANGED_NEW_RUN_REQUIRED')
        self.assertEqual(report.read_bytes(), previous)
        self.assertEqual(self.start('changed')[0], 200)
        self.assertEqual(self.finish()['result'], 'COMPLETED_FOR_SELECTED_CONTAINERS')

    def test_invalid_python_remains_a_visible_gap(self):
        (self.source / 'broken.py').write_text('def broken(:\n')
        self.start()
        result = self.finish()
        self.assertEqual(result['result'], 'COMPLETED_WITH_GAPS')
        self.assertEqual(result['coverage']['inspected_containers'], 2)
        self.assertGreater(result['gap_count'], 0)
        self.assertTrue(result['gaps'])
        self.assertTrue(corpus.get(self.app, 'sample')['gaps'])

    def test_authentication_and_origin_required_before_source_access(self):
        body = {'source_root': str(self.source), 'run_id': 'sample'}
        for options in ({'auth': False}, {'origin': 'https://untrusted.invalid'}):
            with self.subTest(options=options), patch.object(folder_scan, 'validate') as validate:
                self.assertEqual(self.request('/api/corpus-run', body, **options)[0], 400)
                validate.assert_not_called()
        self.assertIsNone(self.server.worker)

    def test_invalid_fields_and_paths_do_not_create_scan_files(self):
        cases = [({'source_root': 'relative', 'run_id': 'ok'}, 'CORPUS_SCAN_SOURCE_PATH'),
                 ({'source_root': [], 'run_id': 'ok'}, 'CORPUS_SCAN_SOURCE_PATH'),
                 ({'source_root': str(self.source), 'run_id': '../escape'}, 'CORPUS_RUN_ID'),
                 ({'source_root': str(self.source), 'run_id': []}, 'CORPUS_RUN_ID'),
                 ({'source_root': str(self.source), 'run_id': 'ok', 'command': 'ignored'}, 'CORPUS_SCAN_REQUEST'),
                 ({'source_root': str(self.app.home), 'run_id': 'ok'}, 'CORPUS_SEPARATE_OUTPUT'),
                 ({'source_root': str(self.root), 'run_id': 'ok'}, 'CORPUS_SEPARATE_OUTPUT'),
                 ({'source_root': str(self.root / 'missing'), 'run_id': 'ok'}, 'SOURCE_ROOT')]
        for body, reason in cases:
            with self.subTest(reason=reason, body=body):
                self.assertEqual(self.request('/api/corpus-run', body), (400, {'error': reason}))
        self.assertFalse((self.app.home / 'manifests').exists())
        self.assertFalse((self.app.home / 'corpora').exists())

    def test_other_operations_cannot_overlap_and_shutdown_waits(self):
        entered, release = threading.Event(), threading.Event()
        def waiting_scan(*args, **kwargs):
            entered.set()
            release.wait(10)
            raise Blocked('LOCAL_FOLDER_EMPTY')
        with patch.object(folder_scan, 'run', side_effect=waiting_scan):
            try:
                self.assertEqual(self.start()[0], 200)
                self.assertTrue(entered.wait(5))
                self.assertEqual(self.start('second'), (400, {'error': 'OPERATION_RUNNING'}))
                self.assertEqual(self.request('/api/demo', {}), (400, {'error': 'OPERATION_RUNNING'}))
                self.assertEqual(self.request('/api/shutdown', {}),
                                 (400, {'error': 'FINISH_OR_CANCEL_ACTIVE_OPERATION_FIRST'}))
            finally:
                release.set()
                result = self.finish()
        self.assertEqual(result['reason'], 'LOCAL_FOLDER_EMPTY')
        self.assertEqual(result['corpus'], 'sample')

    def test_cli_checkpoint_can_resume_in_console(self):
        first = folder_scan.run(self.app, self.source, 'sample', max_containers=0)
        self.assertEqual(first['status'], 'INCOMPLETE')
        self.assertEqual(self.start()[0], 200)
        self.assertEqual(self.finish()['result'], 'COMPLETED_FOR_SELECTED_CONTAINERS')

    def test_no_arbitrary_arguments_added_to_fixed_demo(self):
        self.assertEqual(self.request('/api/corpus-demo', {'source_root': str(self.source)})[0], 400)
