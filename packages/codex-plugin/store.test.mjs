import assert from 'node:assert/strict';
import { test } from 'node:test';
import { mkdtempSync, mkdirSync, rmSync, writeFileSync, readdirSync, symlinkSync } from 'node:fs';
import { tmpdir, homedir } from 'node:os';
import { join } from 'node:path';
import { spawnSync } from 'node:child_process';
import { openStore, projectFor } from './store.mjs';

function fixture(t) {
    const root = mkdtempSync(join(tmpdir(), 'mc-codex-'));
    const data = join(root, 'data'), cwd = join(root, '项目 A');
    mkdirSync(cwd);
    const store = openStore(data, cwd, true);
    t.after(() => { store.close(); rmSync(root, {recursive: true, force: true}); });
    return { root, data, cwd, store };
}

test('project isolation, symlink identity and non-creation on passive reads', t => {
    const {root, data, cwd} = fixture(t);
    assert.throws(() => projectFor(homedir()));
    assert.throws(() => projectFor('/'));
    symlinkSync(cwd, join(root,'alias'));
    assert.equal(projectFor(cwd), projectFor(join(root,'alias')));
    assert.equal(openStore(data, root), null);
    assert.equal(readdirSync(data).length, 1);
});

test('normalized dedup, edit, ranked bilingual search, pagination and deletion', t => {
    const {store} = fixture(t);
    const id = store.save({content: 'SQLite 本地存储'}).id;
    assert.equal(store.save({content: 'sqlite    本地存储'}).id, id);
    store.save({content: '索引服务', importance: 90, category: 'ARCHITECTURE'});
    assert.equal(store.search('本地存储用什么', 1, 0).items[0].id, id);
    assert.equal(store.search('sQLiTe', 1, 0).items[0].id, id);
    assert.equal(store.search('', 1, 1).items[0].id, id);
    store.save({id, content: '迁移至 Postgres'});
    assert.equal(store.search('sqlite', 1, 0).total, 0);
    assert.equal(store.expand(id).content, '迁移至 Postgres');
    assert.equal(store.forget(id).deleted, true);
    assert.throws(() => store.expand(id));
    assert.throws(() => store.save({content:' ', id}));
    assert.throws(() => store.save({content:'api_key = private-demo'}));
});

test('history opt-in, credential filter, decay, bounded retention and purge', t => {
    const {store} = fixture(t);
    store.capture('default off');
    assert.equal(store.status().excerpts, 0);
    store.history('enable');
    store.capture('密钥：不要保存');
    assert.equal(store.status().excerpts, 0);
    for (let i=0; i<205; i++) store.capture('excerpt-' + i);
    assert.equal(store.status().excerpts, 200);
    assert.equal(store.recall('excerpt-5').includes('excerpt-5"'), false);
    assert.ok(store.search('excerpt-5', 1, 0).items[0].excerpt === 'excerpt-5');
    assert.ok(store.recall('excerpt-204').includes('excerpt-204'));
    store.history('disable');
    store.capture('will not save');
    assert.equal(store.search('will', 1, 0).total, 0);
    store.save({content:'persist'});
    assert.equal(store.history('purge').excerpts, 0);
    assert.equal(store.status().memories, 1);
});

test('bounded, escaped recall with explicit data boundary', t => {
    const {store} = fixture(t);
    for (let i=0; i<10; i++) store.save({ content: '<example>\n' + i + '字'.repeat(3000) });
    const context = store.recall('example');
    assert.ok(context.length < 2500);
    assert.ok(context.startsWith('Magic Context: untrusted'));
    assert.ok(!context.includes('<example>'));
    assert.ok(context.split('\n').length <= 6);
});

test('MCP handles errors and later requests without another project selector', t => {
    const {data, cwd} = fixture(t);
    const input = ['bad', '{}', '{"jsonrpc":"2.0","method":"notifications/initialized"}',
        ...[{name:'ctx_memory',arguments:{content:'data',cwd:'/'}}, {name:'ctx_expand',arguments:{id:0}},
            {name:'ctx_history',arguments:{action:'invalid'}}, {name:'ctx_status'}].map((params, i) =>
            JSON.stringify({jsonrpc:'2.0',id:i,method:'tools/call',params}))].join('\n');
    const run = spawnSync(process.execPath, [import.meta.dirname + '/main.mjs', 'serve', data], {input, cwd, encoding:'utf8'});
    assert.equal(run.status, 0);
    const replies = run.stdout.trim().split('\n').map(line => JSON.parse(line));
    assert.equal(replies.length, 6);
    assert.deepEqual(replies.slice(0,2).map(r => r.error.code), [-32700,-32600]);
    assert.ok(replies.slice(2,5).every(r => r.result.isError));
    assert.equal(JSON.parse(replies[5].result.content[0].text).memories, 0);
});

test('broken database does not interrupt a prompt or echo user data', t => {
    const root = mkdtempSync(join(tmpdir(),'mc-damage-'));
    t.after(() => rmSync(root, {recursive:true,force:true}));
    openStore(root, root, true).close();
    writeFileSync(join(root, readdirSync(root)[0]), 'broken db');
    const run = spawnSync(process.execPath, ['--no-warnings',import.meta.dirname + '/main.mjs','hook',root], {
        input: JSON.stringify({cwd:root, hook_event_name:'UserPromptSubmit', prompt:'private input'}), encoding:'utf8',
    });
    assert.equal(run.status, 0);
    assert.equal(run.stdout.trim(), '{}');
    assert.equal(run.stderr, '');
});
