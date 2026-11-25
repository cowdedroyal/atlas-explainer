#!/usr/bin/env node
// Thin CLI entry point forwarding to the bundled kit/audit.mjs single source of truth.
import { spawnSync } from 'node:child_process';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const target = path.resolve(here, '../src/atlas_explainer/kit/audit.mjs');
const res = spawnSync(process.execPath, [target, ...process.argv.slice(2)], { stdio: 'inherit' });
process.exit(res.status ?? 1);
