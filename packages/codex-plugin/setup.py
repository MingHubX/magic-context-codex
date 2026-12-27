"""Install the Codex adapter as a fixed snapshot. Python 3.11+, macOS/Linux."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import tempfile
import time
import tomllib

ROOT = Path(__file__).resolve().parents[2]
CORE = 'packages/plugin/src'
FILES = [
    'LICENSE',
    'packages/codex-plugin/main.mjs',
    'packages/codex-plugin/store.mjs',
    f'{CORE}/hooks/magic-context/decay-curve.ts',
    *[f'{CORE}/features/magic-context/memory/{name}.ts' for name in
      ('constants', 'normalize-hash', 'memory-selection')],
]
BEGIN = '# >>> magic-context codex (managed) >>>'
END = '# <<< magic-context codex (managed) <<<'


def snapshot(base):
    node = shutil.which('node')
    if not node or not os.path.isabs(node):
        raise SystemExit('Node 24.12+ is required on PATH')
    files = {name: (ROOT / name).read_bytes() for name in FILES}
    digest = hashlib.sha256()
    for name, data in files.items():
        digest.update(name.encode() + b'\0' + data + b'\0')
    target = base / 'releases' / digest.hexdigest()[:20]
    if not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
            for name, data in files.items():
                dest = Path(tmp) / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(data)
            (Path(tmp) / 'package.json').write_text('{"type":"module"}\n')
            Path(tmp).rename(target)
    for name, data in files.items():
        if (target / name).read_bytes() != data:
            raise SystemExit(f'Snapshot changed: {name}')
    entry = target / 'packages/codex-plugin/main.mjs'
    args = ['--no-warnings', str(entry)]
    folder = str(base / 'data')
    check = subprocess.run([node, *args, 'serve', folder], timeout=8, text=True, capture_output=True,
                           input='{"jsonrpc":"2.0","id":1,"method":"tools/list"}\n')
    if check.returncode or len(json.loads(check.stdout)['result']['tools']) != 6:
        raise SystemExit('Node runtime check failed: ' + check.stderr)
    return node, args, folder


def block(base):
    node, args, data = snapshot(base)
    command = shlex.join([node, *args, 'hook', data])
    lines = [BEGIN, '[mcp_servers.magic_context]', f'command = {json.dumps(node, ensure_ascii=False)}',
             f'args = {json.dumps([*args, "serve", data], ensure_ascii=False)}', 'enabled = true']
    for event in ('UserPromptSubmit', 'Stop'):
        lines += ['', f'[[hooks.{event}]]', f'[[hooks.{event}.hooks]]', 'type = "command"',
                  f'command = {json.dumps(command, ensure_ascii=False)}', 'timeout = 4']
    return '\n'.join([*lines, END, ''])


def unmanage(text):
    if BEGIN not in text and END not in text:
        return text
    if text.count(BEGIN) != 1 or text.count(END) != 1:
        raise SystemExit('Ambiguous managed config markers; no config changed.')
    before, rest = text.split(BEGIN)
    body, after = rest.split(END)
    # Codex can append trust state and other tables *before* the end comment.
    # Keep them verbatim. Never synthesize or revoke a user's trust decisions.
    lines = body.splitlines(keepends=True)
    seen_stop = False
    for index, line in enumerate(lines):
        if seen_stop and line.lstrip().startswith('['):
            body = ''.join(lines[:index]).rstrip('\n') + '\n'
            after = '\n' + ''.join(lines[index:]) + after.removeprefix('\n')
            break
        if line.strip() == '[[hooks.Stop.hooks]]':
            seen_stop = True
    config = tomllib.loads(body)
    hooks = config.get('hooks', {})
    servers = config.get('mcp_servers', {})
    if (set(config) != {'mcp_servers', 'hooks'} or set(servers) != {'magic_context'}
            or set(hooks) != {'UserPromptSubmit', 'Stop'}
            or any(len(groups) != 1 or len(groups[0]['hooks']) != 1 or
                   '/codex-plugin/main.mjs' not in groups[0]['hooks'][0]['command']
                   for groups in hooks.values())):
        raise SystemExit('Unexpected settings in managed section; no config changed.')
    return before + after.removeprefix('\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['install', 'status', 'uninstall'])
    parser.add_argument('--home', type=Path, default=Path(os.environ.get('CODEX_HOME') or Path.home() / '.codex'))
    opts = parser.parse_args()
    os.umask(0o077)
    home = opts.home.expanduser().resolve()
    config = home / 'config.toml'
    if config.is_symlink():
        raise SystemExit('Refusing to replace a symlinked config.toml')
    original = config.read_bytes() if config.exists() else b''
    text = original.decode()
    current = tomllib.loads(text)
    base = home / 'magic-context'
    if opts.action == 'status':
        print(json.dumps(dict(config=str(config), managed=BEGIN in text,
                              mcp=current.get('mcp_servers', {}).get('magic_context'),
                              hooks_feature=current.get('features', {}).get('hooks', True),
                              data=str(base / 'data')), ensure_ascii=False, indent=2))
        return
    clean = unmanage(text)
    updated = clean
    if opts.action == 'install':
        if 'magic_context' in tomllib.loads(clean).get('mcp_servers', {}):
            raise SystemExit('Existing magic_context registration is not owned by this installer.')
        if clean and not clean.endswith('\n'):
            updated += '\n'
        updated += block(base)
    tomllib.loads(updated)
    if updated == text:
        print('No config changes.')
        return
    backups = base / 'backups'
    backups.mkdir(parents=True, exist_ok=True)
    if config.exists():
        backup = backups / f'config-{time.time_ns()}.toml'
        backup.write_bytes(original)
        print('Backup:', backup)
    with tempfile.NamedTemporaryFile(dir=home, delete=False) as tmp:
        tmp.write(updated.encode())
        tmp.flush()
        os.fsync(tmp.fileno())
    try:
        if (config.read_bytes() if config.exists() else b'') != original or config.is_symlink():
            raise SystemExit('Config changed during installation; retry.')
        os.replace(tmp.name, config)
    finally:
        Path(tmp.name).unlink(missing_ok=True)
    print('Updated:', config)
    if opts.action == 'install':
        print('Review UserPromptSubmit and Stop in Codex /hooks. No hook trust was granted.')
    else:
        print('Data, snapshots and backups retained in', base)


if __name__ == '__main__':
    main()
