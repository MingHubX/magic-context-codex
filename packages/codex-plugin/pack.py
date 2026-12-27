"""Build the Codex-only npm archive from an explicit file list, outside Bun workspaces."""
import hashlib
import json
from pathlib import Path
import runpy
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
OUT = HERE / 'dist'


def pack():
    setup = runpy.run_path(str(HERE / 'setup.py'))
    sources = {name: setup['ROOT'] / name for name in setup['FILES']}
    sources['packages/codex-plugin/setup.py'] = HERE / 'setup.py'
    sources['package.json'] = HERE / 'npm/package.json'
    sources['cli.mjs'] = HERE / 'npm/cli.mjs'
    sources['README.md'] = HERE / 'README.md'
    OUT.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as staging:
        for name, path in sources.items():
            dest = Path(staging) / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(path, dest)
        raw = subprocess.check_output(['npm', 'pack', '--ignore-scripts', '--json',
                                       '--pack-destination', str(OUT)], cwd=staging)
    [report] = json.loads(raw)
    if {entry['path'] for entry in report['files']} != set(sources):
        raise RuntimeError('Unexpected file list in tarball')
    archive = OUT / report['filename']
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    (OUT / 'SHA256SUMS').write_text(f'{digest}  {archive.name}\n')
    print(archive, report['integrity'])


if __name__ == '__main__':
    pack()
