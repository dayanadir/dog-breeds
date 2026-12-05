// Builds www/ – the self-contained web bundle that Capacitor packs into the iOS/Android apps.
// The website itself is still served straight from the repository root (GitHub Pages, no build);
// this script only copies the same files, so there is a single source of truth.
//
// It also verifies that the bundle works offline:
//   • every image referenced in data.js exists
//   • every file referenced by fonts.css exists
//   • no http(s):// URL is referenced by the HTML/JS/CSS (no CDN, no tracking, no server)
import { cpSync, rmSync, mkdirSync, readFileSync, existsSync, statSync, readdirSync } from 'node:fs';
import { join, dirname, extname } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const www = join(root, 'www');

// Everything the page needs – keep in sync with index.html when adding files.
const FILES = ['index.html', 'data.js', 'storage.js', 'native.js', 'manifest.webmanifest', 'icon-180.png', 'icon-512.png'];
const DIRS = ['img', 'fonts'];

rmSync(www, { recursive: true, force: true });
mkdirSync(www, { recursive: true });
for (const f of FILES) cpSync(join(root, f), join(www, f));
for (const d of DIRS) cpSync(join(root, d), join(www, d), { recursive: true });

// ---------- offline checks ----------
const errors = [];
const html = readFileSync(join(www, 'index.html'), 'utf8');

// local references from index.html (src/href) must exist
for (const m of html.matchAll(/\b(?:src|href)="([^"#:]+)"/g)) {
  if (m[1].includes("${")) continue; // template literal inside the app script, not a file
  if (!existsSync(join(www, m[1]))) errors.push(`index.html → missing ${m[1]}`);
}
// images used by the data
const dataSrc = readFileSync(join(www, 'data.js'), 'utf8');
const data = JSON.parse(dataSrc.slice(dataSrc.indexOf('{'), dataSrc.lastIndexOf('}') + 1));
let images = 0;
for (const dog of data.dogs) for (const im of dog.images) {
  images++;
  if (!existsSync(join(www, im.src))) errors.push(`data.js → missing ${im.src} (${dog.name_en})`);
}
// fonts
const fontsCss = readFileSync(join(www, 'fonts', 'fonts.css'), 'utf8');
for (const m of fontsCss.matchAll(/url\("([^"]+)"\)/g)) {
  if (!existsSync(join(www, 'fonts', m[1]))) errors.push(`fonts.css → missing ${m[1]}`);
}
// no remote URLs in code (SVG namespace URIs are identifiers, not requests)
for (const f of ['index.html', 'data.js', 'storage.js', 'native.js', 'fonts/fonts.css']) {
  const src = readFileSync(join(www, f), 'utf8');
  for (const m of src.matchAll(/https?:\/\/[^\s"'()<>]+/g)) {
    if (!m[0].startsWith('http://www.w3.org/')) errors.push(`${f} → remote URL ${m[0]}`);
  }
}

function size(p) {
  const st = statSync(p);
  return st.isDirectory() ? readdirSync(p).reduce((n, c) => n + size(join(p, c)), 0) : st.size;
}
const mb = b => (b / 1024 / 1024).toFixed(1) + ' MB';

if (errors.length) {
  console.error('✗ www build failed:\n  ' + errors.join('\n  '));
  process.exit(1);
}
console.log(`✓ www/ built – ${data.dogs.length} breeds, ${images} images, ${mb(size(www))} total (img ${mb(size(join(www, 'img')))}, fonts ${mb(size(join(www, 'fonts')))})`);
console.log('✓ offline check passed: all referenced files bundled, no remote URLs');
