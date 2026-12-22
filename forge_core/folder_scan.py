"""Shared plain-folder scans for the CLI and the authenticated local console."""
import re

from . import corpus
from .common import Blocked, canonical, read, safe_path, write


def validate(workbench, source_root, run_id):
    """Refuse invalid destinations before creating a manifest or scan output."""
    if not isinstance(run_id, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,80}', run_id):
        raise Blocked('CORPUS_RUN_ID')
    source = safe_path(source_root)
    if not source.is_dir():
        raise Blocked('SOURCE_ROOT')
    home = workbench.home
    if source == home or source.is_relative_to(home) or home.is_relative_to(source):
        raise Blocked('CORPUS_SEPARATE_OUTPUT')
    workbench.guard()
    return source


def run(workbench, source_root, run_id, *, profile=None, max_containers=20):
    source = validate(workbench, source_root, run_id)
    data = canonical({'schema': 1, 'files': corpus.local_rows(source)})
    folder = workbench.home / 'manifests'
    manifest = folder / (run_id + '.json')
    if manifest.exists():
        if read(manifest, 2_000_000) != data:
            raise Blocked('CORPUS_BINDING_CHANGED_NEW_RUN_REQUIRED')
    else:
        folder.mkdir(mode=0o700, exist_ok=True)
        write(manifest, data, new=True)
    return corpus.run(workbench, source, manifest, workbench.home / 'corpora' / run_id,
                      profile=profile, max_containers=max_containers)
