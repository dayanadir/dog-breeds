// Applies app.config.json (single source of truth) to every place the native platforms keep a copy:
//   capacitor.config.json            appId, appName, backgroundColor
//   ios/App/App.xcodeproj            PRODUCT_BUNDLE_IDENTIFIER, MARKETING_VERSION, CURRENT_PROJECT_VERSION
//   ios/App/App/Info.plist           CFBundleDisplayName (home-screen name)
//   android/app/src/main/res/values/strings.xml   app_name, title_activity_main, package_name, custom_url_scheme
// (android/app/build.gradle reads app.config.json directly for applicationId / versionCode / versionName.)
// Runs automatically as part of `npm run sync`. Safe to run repeatedly.
import { readFileSync, writeFileSync, existsSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const cfg = JSON.parse(readFileSync(join(root, 'app.config.json'), 'utf8'));

// ---- validate ----
const problems = [];
if (!/^[a-zA-Z][\w]*(\.[a-zA-Z][\w]*)+$/.test(cfg.appId || '')) problems.push('appId must look like com.example.app');
if (!cfg.appName || !String(cfg.appName).trim()) problems.push('appName is empty');
if (!/^\d+\.\d+\.\d+$/.test(cfg.version || '')) problems.push('version must be MAJOR.MINOR.PATCH, e.g. 1.0.0');
if (!Number.isInteger(cfg.build) || cfg.build < 1 || cfg.build > 2100000000) problems.push('build must be a positive integer');
if (problems.length) { console.error('✗ app.config.json: ' + problems.join('; ')); process.exit(1); }

const xmlEscape = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/'/g, "\\'");
const changed = [];
function update(rel, fn) {
  const p = join(root, rel);
  if (!existsSync(p)) return;
  const before = readFileSync(p, 'utf8');
  const after = fn(before);
  if (after !== before) { writeFileSync(p, after); changed.push(rel); }
}

update('capacitor.config.json', s => {
  const c = JSON.parse(s);
  c.appId = cfg.appId; c.appName = cfg.appName;
  if (cfg.backgroundColor) c.backgroundColor = cfg.backgroundColor;
  return JSON.stringify(c, null, 2) + '\n';
});

update('ios/App/App.xcodeproj/project.pbxproj', s => s
  .replace(/PRODUCT_BUNDLE_IDENTIFIER = [^;]+;/g, `PRODUCT_BUNDLE_IDENTIFIER = ${cfg.appId};`)
  .replace(/MARKETING_VERSION = [^;]+;/g, `MARKETING_VERSION = ${cfg.version};`)
  .replace(/CURRENT_PROJECT_VERSION = [^;]+;/g, `CURRENT_PROJECT_VERSION = ${cfg.build};`));

update('ios/App/App/Info.plist', s => s.replace(
  /(<key>CFBundleDisplayName<\/key>\s*<string>)[^<]*(<\/string>)/,
  (_, a, b) => a + cfg.appName.replace(/&/g, '&amp;').replace(/</g, '&lt;') + b));

update('android/app/src/main/res/values/strings.xml', s => s
  .replace(/(<string name="app_name">)[^<]*(<\/string>)/, (_, a, b) => a + xmlEscape(cfg.appName) + b)
  .replace(/(<string name="title_activity_main">)[^<]*(<\/string>)/, (_, a, b) => a + xmlEscape(cfg.appName) + b)
  .replace(/(<string name="package_name">)[^<]*(<\/string>)/, (_, a, b) => a + cfg.appId + b)
  .replace(/(<string name="custom_url_scheme">)[^<]*(<\/string>)/, (_, a, b) => a + cfg.appId + b));

console.log(`✓ ${cfg.appName} · ${cfg.appId} · v${cfg.version} (build ${cfg.build})` +
  (changed.length ? ` – updated: ${changed.join(', ')}` : ' – native projects already up to date'));
