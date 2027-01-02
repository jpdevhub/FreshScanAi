#!/usr/bin/env node
import { existsSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const root = dirname(dirname(fileURLToPath(import.meta.url)));
const args = process.argv.slice(2);
const mode = args[0] ?? '--all';
if (args.length > 1 || !['--all', '--frontend-only', '--backend-only', '--services'].includes(mode)) {
  console.error('Usage: npm run check [-- --frontend-only|--backend-only|--services]');
  process.exit(2);
}

function run(command, commandArgs, options = {}) {
  const result = spawnSync(command, commandArgs, {
    cwd: root,
    stdio: 'inherit',
    ...options,
  });
  if (result.error) {
    console.error(`Could not start ${command}: ${result.error.message}`);
  }
  if (result.error || result.status !== 0) process.exit(result.status || 1);
}

function pythonCommand() {
  const candidates = process.env.FRESHSCAN_PYTHON
    ? [process.env.FRESHSCAN_PYTHON]
    : [
        join(root, '.venv', 'Scripts', 'python.exe'),
        join(root, '.venv', 'bin', 'python'),
        'python3',
        'python',
      ];
  for (const candidate of candidates) {
    const result = spawnSync(candidate, ['-c', 'import sys; sys.exit(sys.version_info < (3, 12))'], {
      stdio: 'ignore',
    });
    if (!result.error && result.status === 0) return candidate;
  }
  console.error('Python 3.12+ is required. Create .venv or set FRESHSCAN_PYTHON to its interpreter.');
  process.exit(1);
}

const needsBackend = mode === '--all' || mode === '--backend-only';
const python = needsBackend || mode === '--services' ? pythonCommand() : undefined;

if (needsBackend) {
  const result = spawnSync(python, ['-c', 'import pytest, ruff, fastapi_cache, supabase'], {
    cwd: root,
    encoding: 'utf8',
  });
  if (result.error || result.status !== 0) {
    console.error('Backend review dependencies are missing or incompatible. Install them with:');
    console.error(`  "${python}" -m pip install -r backend/requirements-ci.txt`);
    if (result.stderr) console.error(result.stderr.trim());
    process.exit(1);
  }
}

if (mode === '--all' || mode === '--frontend-only') {
  if (!existsSync(join(root, 'node_modules'))) {
    console.error('Frontend dependencies are missing. Run npm ci first.');
    process.exit(1);
  }
  // npm_execpath points at npm-cli.js when invoked through npm run. Running it
  // with Node avoids shell quoting and Windows npm.cmd execution differences.
  const npmCli = process.env.npm_execpath;
  if (!npmCli || !existsSync(npmCli)) {
    console.error('Run this command through npm run check.');
    process.exit(1);
  }
  console.log('Checking frontend lint and production build...');
  run(process.execPath, [npmCli, 'run', 'lint']);
  run(process.execPath, [npmCli, 'run', 'build'], {
    env: { ...process.env, VITE_DEV_MODE: 'false' },
  });
}

if (needsBackend) {
  console.log('Checking backend lint and all isolated backend tests...');
  const env = {
    ...process.env,
    SUPABASE_URL: '',
    SUPABASE_KEY: '',
    SUPABASE_SERVICE_KEY: '',
    DEV_BYPASS_AUTH: 'false',
    DEV_BYPASS_TOKEN: 'ci-test-token',
    FRONTEND_URL: 'http://localhost:5173',
    API_BASE_URL: 'http://localhost:8000',
    TURNSTILE_SECRET_KEY: '',
  };
  const cwd = join(root, 'backend');
  run(python, ['-m', 'ruff', 'check', '.', '--config', 'ruff.toml'], { cwd, env });
  run(python, ['-m', 'pytest', 'tests', '-v'], { cwd, env });
}

if (mode === '--services') {
  console.log('Checking deployed health and market contracts without credentials...');
  run(python, [join(root, 'scripts', 'check-map-api.py')]);
}

console.log('Requested checks passed.');
