#!/usr/bin/env node
'use strict';

const { spawnSync } = require('node:child_process');
const path = require('node:path');
const root = path.resolve(__dirname, '..');
const candidates = process.platform === 'win32'
  ? [['py', '-3'], ['python3'], ['python']]
  : [['python3'], ['python']];

function findPython() {
  for (const [command, ...prefix] of candidates) {
    const probe = spawnSync(command, [...prefix, '-c',
      'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)'],
    { stdio: 'ignore' });
    if (probe.status === 0) return { command, prefix };
  }
  return null;
}

function main(argv) {
  const interpreter = findPython();
  if (!interpreter) {
    console.error('GAICA requires Python 3.10+ on PATH.');
    return 1;
  }
  const action = argv[0];
  const demo = action === 'demo';
  const configure = action === 'configure';
  const claude = action === 'claude';
  const args = action === 'install' || demo || configure || claude ? argv.slice(1) : argv;
  if (demo && args.length) {
    console.error('Usage: gaica demo');
    return 2;
  }
  const script = path.join(root, claude ? 'cli/launch_claude.py' : demo ? 'tools/demo_quality_gate.py' : configure ? '.claude/engineering/configure.py' : 'install.py');
  const result = spawnSync(interpreter.command, [...interpreter.prefix, script, ...args],
    { stdio: 'inherit' });
  if (result.error) {
    console.error(result.error.message);
    return 1;
  }
  return result.status === null ? 1 : result.status;
}

process.exitCode = main(process.argv.slice(2));

