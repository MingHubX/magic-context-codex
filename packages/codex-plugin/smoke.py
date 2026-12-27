"""Exercise the installed MCP transport via a real Codex app-server, using temporary data."""
import json
import os
from pathlib import Path
import shlex
import signal
import subprocess
import sys
from tempfile import TemporaryDirectory

SETUP = Path(__file__).resolve().with_name('setup.py')


def exercise(root, installer=None):
    home, a, b = [root / name for name in ('test home', '项目 A', '项目 B')]
    for p in (home, a, b):
        p.mkdir()
    config = home / 'config.toml'
    original = b'# existing preferences\n[features]\nhooks = true\nmemories = true\n'
    config.write_bytes(original)

    def setup(action):
        cmd = [str(installer)] if installer else [sys.executable, str(SETUP)]
        subprocess.run([*cmd, action, '--home', str(home)], check=True)

    setup('install')
    snapshot = config.read_bytes()
    setup('install')
    assert snapshot == config.read_bytes()
    env = {**os.environ, 'CODEX_HOME': str(home)}
    with subprocess.Popen(['codex', 'app-server'], text=True, cwd=root, env=env,
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=root.joinpath('app.log').open('w')) as app:
        identifiers = iter(range(1000))

        def rpc(method, **params):
            ident = next(identifiers)
            app.stdin.write(json.dumps(dict(method=method, params=params, id=ident)) + '\n')
            app.stdin.flush()
            for line in app.stdout:
                msg = json.loads(line)
                if msg.get('id') == ident and 'method' not in msg:
                    assert 'error' not in msg, msg.get('error')
                    return msg['result']
            raise RuntimeError('app-server stopped')

        def start(project):
            return rpc('thread/start', cwd=str(project), ephemeral=True)['thread']['id']

        def call(thread, tool, **arguments):
            res = rpc('mcpServer/tool/call', threadId=thread, server='magic_context', tool=tool, arguments=arguments)
            assert not res.get('isError'), res
            return json.loads(res['content'][0]['text'])

        try:
            rpc('initialize', clientInfo=dict(name='mc_smoke', version='1'), capabilities=dict(experimentalApi=True))
            app.stdin.write('{"method":"initialized"}\n')
            inventory = rpc('hooks/list', cwds=[str(a)])['data'][0]
            assert not inventory['errors'], inventory['errors']
            hooks = {h['eventName']: h for h in inventory['hooks'] if '/codex-plugin/main.mjs' in h.get('command', '')}
            assert set(hooks) == {'userPromptSubmit', 'stop'}
            assert all(h['trustStatus'] == 'untrusted' for h in hooks.values())

            # Invoke the adapter directly with fixture events. Never change Codex trust settings.
            def event(project, name, **fields):
                h = hooks[name[0].lower() + name[1:]]
                data = json.dumps(dict(cwd=str(project), hook_event_name=name, **fields))
                run = subprocess.run(shlex.split(h['command']), cwd=project, input=data, capture_output=True,
                                     check=True, text=True, timeout=4)
                return json.loads(run.stdout)

            first, other, resumed = start(a), start(b), start(a)
            assert call(first, 'ctx_status')['project'] == str(a.resolve())
            assert call(other, 'ctx_status')['project'] == str(b.resolve())
            saved = call(first, 'ctx_memory', content='测试数据库选用 SQLite', category='ARCHITECTURE')
            assert call(other, 'ctx_search', query='SQLite')['total'] == 0
            assert call(resumed, 'ctx_search', query='数据库')['items'][0]['id'] == saved['id']
            assert call(resumed, 'ctx_expand', **saved)['content'].endswith('SQLite')
            assert event(b, 'UserPromptSubmit', prompt='数据库') == {}
            ctx = event(a, 'UserPromptSubmit', prompt='数据库')['hookSpecificOutput']
            assert ctx['hookEventName'] == 'UserPromptSubmit' and 'SQLite' in ctx['additionalContext']
            event(a, 'Stop', last_assistant_message='default-off')
            assert call(first, 'ctx_status')['excerpts'] == 0
            call(first, 'ctx_history', action='enable')
            event(a, 'Stop', last_assistant_message='已完成数据迁移')
            assert call(resumed, 'ctx_search', query='迁移')['total'] == 1
            assert call(first, 'ctx_history', action='purge')['excerpts'] == 0
            assert call(first, 'ctx_forget', **saved)['deleted']
            assert call(resumed, 'ctx_search')['total'] == 0
        finally:
            app.terminate()
    setup('uninstall')
    assert config.read_bytes() == original
    # Simulate a Codex config rewrite on reviewing a hook, using dummy data.
    extra = b'[hooks.state."fixture"]\ntrusted_hash = "fixture"\n[tui]\nscreen_reader_detection_done = true\n'
    marker = b'# <<< magic-context codex (managed) <<<'
    config.write_bytes(snapshot.replace(marker, b'\n' + extra + marker))
    setup('install')
    setup('uninstall')
    assert config.read_bytes() == original + extra
    print('PASS: app-server, 6 MCP tools, A/B/A isolation, hook fixtures, opt-in history and rollback')


if __name__ == '__main__':
    signal.alarm(45)
    with TemporaryDirectory(prefix='magic-context-') as temp:
        exercise(Path(temp).resolve(), sys.argv[1] if len(sys.argv) > 1 else None)
