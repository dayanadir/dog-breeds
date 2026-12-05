// Bumps the app version in app.config.json and always increments the build number
// (App Store Connect and Google Play both require a higher build number for every upload).
//   npm run version:bump -- patch   1.0.0 → 1.0.1
//   npm run version:bump -- minor   1.0.0 → 1.1.0
//   npm run version:bump -- major   1.0.0 → 2.0.0
//   npm run version:bump -- build   same version, build + 1 (re-upload)
import { readFileSync, writeFileSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { execFileSync } from 'node:child_process';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const file = join(root, 'app.config.json');
const cfg = JSON.parse(readFileSync(file, 'utf8'));
const kind = process.argv[2] || 'patch';
let [maj, min, pat] = cfg.version.split('.').map(Number);
if (kind === 'major') { maj++; min = 0; pat = 0; }
else if (kind === 'minor') { min++; pat = 0; }
else if (kind === 'patch') { pat++; }
else if (kind !== 'build') { console.error('usage: npm run version:bump -- [patch|minor|major|build]'); process.exit(1); }
const from = `${cfg.version} (${cfg.build})`;
cfg.version = `${maj}.${min}.${pat}`;
cfg.build += 1;
writeFileSync(file, JSON.stringify(cfg, null, 2) + '\n');
console.log(`version ${from} → ${cfg.version} (${cfg.build})`);
execFileSync(process.execPath, [join(root, 'scripts', 'configure-native.mjs')], { stdio: 'inherit' });
