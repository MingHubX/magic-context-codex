#!/usr/bin/env node
import { spawnSync } from 'node:child_process';
import { existsSync, readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const args = process.argv.slice(2);
const setup = fileURLToPath(new URL('./packages/codex-plugin/setup.py', import.meta.url));
if (args[0] === '--version' || args[0] === '-v') {
    console.log(JSON.parse(readFileSync(new URL('./package.json', import.meta.url))).version);
} else if (!args.length || args[0] === '--help' || args[0] === '-h') {
    console.log(`Usage: magic-context-codex <install|status|uninstall> [--home CODEX_HOME]
Requires macOS/Linux, Node.js 24.12+ and Python 3.11+.
install    Back up and update Codex config. Review hooks in Codex after installation.
status     Inspect the local adapter registration.
uninstall  Remove the registration, keeping data, snapshots and backups.`);
} else if (!existsSync(setup)) {
    console.error('Incomplete distribution. Run python3 packages/codex-plugin/pack.py in the repository first.');
    process.exitCode = 1;
} else {
    const [major, minor] = process.versions.node.split('.').map(Number);
    if (major < 24 || (major === 24 && minor < 12)) {
        console.error('Node.js 24.12+ required.');
        process.exit(1);
    }
    const python = process.env.MAGIC_CONTEXT_PYTHON || 'python3';
    const flags = ['-I', '-B'];
    const check = spawnSync(python, [...flags, '-c', 'import tomllib'], {stdio: 'ignore'});
    if (check.status !== 0) {
        console.error('Python 3.11+ required. Set MAGIC_CONTEXT_PYTHON to the Python executable path.');
        process.exit(1);
    }
    const result = spawnSync(python, [...flags, setup, ...args], {stdio: 'inherit'});
    if (result.error) console.error(result.error.message);
    process.exitCode = result.status ?? 1;
}
