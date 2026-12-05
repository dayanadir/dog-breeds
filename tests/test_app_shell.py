"""App-shell tests for the packaged web bundle (www/), simulating what can be simulated without a device:

  A. "Airplane mode" first launch: every request that is not to the local bundle is blocked and recorded.
     The app must start, make zero external requests, render with the bundled fonts and load every image.
  B. Native storage path: a mocked Capacitor runtime (isNativePlatform, Preferences, App) is injected.
     Checks persistence in Preferences, survival when WebView localStorage is wiped, one-time import of
     existing localStorage data (without deleting it), Preferences winning over stale localStorage,
     fallback when Preferences fails, and the Android back-button behaviour.
  C. Screen sizes (phones / small phone / tablet): no horizontal overflow, nav buttons fully visible and
     large enough for touch, sheets fit on screen.
  D. Hebrew / RTL.

Usage: python3 tests/test_app_shell.py http://localhost:PORT/   (served from www/)
"""
import json, os, sys, tempfile
from playwright.sync_api import sync_playwright

URL = sys.argv[1].rstrip('/') + '/index.html'
HOST = URL.split('/')[2]
KEY, CKEY = 'dogs-study-v1', 'dogs-custom-groups-v1'
SHOTS = os.environ.get('SHOTS_DIR') or tempfile.mkdtemp(prefix='shots-')
fails = []
def check(cond, msg):
    print(('PASS ' if cond else 'FAIL ') + msg)
    if not cond: fails.append(msg)

# ---- mocked Capacitor native runtime (same shape the native bridge injects: Capacitor.Plugins.X) ----
MOCK = r"""
(() => {
  const MODE = %s;                       // 'ok' | 'fail' | 'hang'
  const load = () => JSON.parse(localStorage.getItem('__mockPrefs') || '{}');
  const save = d => localStorage.setItem('__mockPrefs', JSON.stringify(d));
  const listeners = {};
  window.__minimized = 0;
  window.__fireNative = (name) => (listeners[name] || []).forEach(cb => cb({}));
  const guard = fn => (...a) => MODE === 'fail' ? Promise.reject(new Error('boom'))
                              : MODE === 'hang' ? new Promise(() => {}) : fn(...a);
  window.Capacitor = {
    isNativePlatform: () => true,
    getPlatform: () => 'android',
    Plugins: {
      Preferences: {
        get: guard(async ({ key }) => ({ value: key in load() ? load()[key] : null })),
        set: guard(async ({ key, value }) => { const d = load(); d[key] = value; save(d); }),
        remove: guard(async ({ key }) => { const d = load(); delete d[key]; save(d); }),
        keys: guard(async () => ({ keys: Object.keys(load()) }))
      },
      App: {
        addListener: (name, cb) => { (listeners[name] = listeners[name] || []).push(cb); return Promise.resolve({ remove() {} }); },
        minimizeApp: () => { window.__minimized++; return Promise.resolve(); }
      }
    }
  };
})();
"""

with sync_playwright() as p:
    kw = {'executable_path': os.environ['CHROME_PATH']} if os.environ.get('CHROME_PATH') else {}
    b = p.chromium.launch(**kw)

    # ================= A. airplane mode first launch =================
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    external = []
    def gate(route):
        if route.request.url.split('/')[2] == HOST: route.continue_()
        else: external.append(route.request.url); route.abort('internetdisconnected')
    ctx.route('**/*', gate)
    page = ctx.new_page()
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('requestfailed', lambda r: errors.append('failed ' + r.url))
    page.goto(URL); page.wait_for_load_state('networkidle')
    check(page.is_visible('#gallery .photo'), 'first launch offline: app renders a dog')
    check(not external, f'zero external requests (blocked: {external})')
    fonts = page.evaluate("""async () => {
      const want = [['400 16px Heebo','א'],['500 16px Heebo','א'],['600 16px Heebo','א'],['400 16px Heebo','A'],['600 16px Heebo','A'],
                    ['500 30px "Frank Ruhl Libre"','א'],['700 30px "Frank Ruhl Libre"','א'],['700 30px "Frank Ruhl Libre"','A']];
      const out = [];
      for (const [f, t] of want) { const faces = await document.fonts.load(f, t); out.push([f, t, faces.length > 0 && faces.every(x => x.status === 'loaded')]); }
      return out; }""")
    check(all(ok for *_, ok in fonts), f'every bundled font face (Hebrew + Latin, all weights) loads offline: {[f[:2] for f in fonts if not f[2]]}')
    page.click('#btnReveal'); page.wait_for_timeout(300)
    check(page.evaluate("getComputedStyle(document.getElementById('nameHe')).fontFamily").startswith('"Frank Ruhl Libre"'), 'breed name uses Frank Ruhl Libre')
    imgs = page.evaluate("""async () => {
      const srcs = DOGS_DATA.dogs.flatMap(d => d.images.map(i => i.src)); const bad = [];
      await Promise.all(srcs.map(src => new Promise(res => { const im = new Image(); im.onload = () => { if (!im.naturalWidth) bad.push(src); res(); }; im.onerror = () => { bad.push(src); res(); }; im.src = src; })));
      return { n: srcs.length, bad }; }""")
    check(imgs['n'] == 185 and not imgs['bad'], f"all {imgs['n']} images load offline (bad: {imgs['bad'][:5]})")
    check(DOGS := page.evaluate('DOGS_DATA.dogs.length') == 101, 'all 101 breeds bundled')
    for _ in range(3): page.click('#btnRandom')
    page.click('#btnNext'); page.click('#btnPrev')
    check(not external and not errors, f'navigation offline without errors {errors[:3]}')
    page.screenshot(path=os.path.join(SHOTS, 'offline_first_launch.png'))
    ctx.close()

    # ================= B. native storage path (mocked Capacitor) =================
    def native_ctx(mode='ok'):
        c = b.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True)
        c.add_init_script(MOCK % json.dumps(mode))
        return c
    def prefs(pg): return pg.evaluate("JSON.parse(localStorage.getItem('__mockPrefs') || '{}')")

    ctx = native_ctx(); page = ctx.new_page(); errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.goto(URL); page.evaluate('localStorage.clear()'); page.reload()
    check(page.evaluate("document.documentElement.classList.contains('is-native') && document.documentElement.classList.contains('platform-android')"), 'native.js marks <html> as native')
    check(page.evaluate('AppStorage.isNative') is True, 'AppStorage uses Preferences in the app')
    # create a personal group with the current dog, select it, move on
    page.click('#btnCustom'); page.fill('#addNew input', 'קשים לי'); page.keyboard.press('Enter')
    first = page.get_attribute('#gallery .photo', 'src')
    page.click('#btnNext'); page.click('#btnCustom')        # one group → one tap adds
    page.click('#groupPill'); page.click('#selNone'); page.click('#customList input'); page.click('#btnApply')
    page.click('#btnNext')
    page.evaluate('AppStorage.flush()'); page.wait_for_timeout(100)
    pr = prefs(page)
    cg = json.loads(pr.get(CKEY, 'null') or 'null'); st = json.loads(pr.get(KEY, 'null') or 'null')
    check(cg and len(cg['groups']) == 1 and len(cg['groups'][0]['dogs']) == 2, f'personal group saved in Preferences: {cg}')
    check(st and st['groups'] == [cg['groups'][0]['id']], f'selection saved in Preferences: {st}')
    before = (page.text_content('#counter').strip(), page.get_attribute('#gallery .photo', 'src'))
    # simulate the OS wiping WebView localStorage + full restart: only Preferences survives
    page.evaluate("Object.keys(localStorage).filter(k => k !== '__mockPrefs').forEach(k => localStorage.removeItem(k))")
    page.reload()
    after = (page.text_content('#counter').strip(), page.get_attribute('#gallery .photo', 'src'))
    check(after == before, f'state restored from Preferences after restart with wiped WebView storage {before} → {after}')
    check(page.text_content('#groupName') == 'קשים לי', 'personal-group selection restored')

    # Android back button
    page.click('#groupPill'); page.evaluate("__fireNative('backButton')")
    check(not page.is_visible('#groupSheet'), 'back closes the group picker')
    page.click('#btnCustom') if page.locator('#btnCustom[aria-haspopup]').count() else None
    page.click('#btnReveal'); page.evaluate("__fireNative('backButton')")
    check(page.is_hidden('#card'), 'back hides revealed info')
    n0 = page.evaluate('__minimized'); page.evaluate("__fireNative('backButton')")
    check(page.evaluate('__minimized') == n0 + 1, 'back on the main screen sends the app to background (state kept)')
    check(not errs, f'no JS errors in native mode {errs[:3]}')
    ctx.close()

    # one-time import of existing localStorage data (same storage environment), never deleted
    ctx = native_ctx(); page = ctx.new_page()
    page.goto(URL)
    legacy_c = json.dumps({'version': 1, 'groups': [{'id': 'cOld', 'name': 'ישנה', 'dogs': [5, 6, 7]}]})
    legacy_s = json.dumps({'groups': ['cOld'], 'index': 1})
    page.evaluate(f"localStorage.clear(); localStorage.setItem('{CKEY}', {json.dumps(legacy_c)}); localStorage.setItem('{KEY}', {json.dumps(legacy_s)})")
    page.reload()
    check(page.text_content('#counter').strip().replace(' ', '') == '2/3', f"legacy data used on first app start ({page.text_content('#counter').strip()})")
    pr = prefs(page)
    check(pr.get(CKEY) == legacy_c and pr.get(KEY) is not None, 'legacy data imported into Preferences')
    check(page.evaluate(f"localStorage.getItem('{CKEY}')") == legacy_c, 'legacy localStorage data not deleted')
    # Preferences is the source of truth when both exist and differ
    page.evaluate(f"localStorage.setItem('{KEY}', JSON.stringify({{groups: [1], index: 0}}))")
    page.reload()
    check(page.text_content('#counter').strip().replace(' ', '').endswith('/3'), 'Preferences wins over stale localStorage')
    ctx.close()

    # Preferences failing / hanging → still starts (localStorage fallback)
    for mode in ('fail', 'hang'):
        ctx = native_ctx(mode); page = ctx.new_page()
        page.goto(URL); page.wait_for_selector('#gallery .photo', timeout=8000)
        check(page.evaluate('AppStorage.isNative') is False and page.is_visible('#gallery .photo'), f'Preferences "{mode}" → app still starts with localStorage')
        ctx.close()

    # ================= C. screen sizes =================
    sizes = [('iPhone SE (1st)', 320, 568), ('iPhone SE', 375, 667), ('iPhone 15', 393, 852), ('iPhone Pro Max', 430, 932),
             ('Android small', 360, 640), ('Pixel', 412, 915), ('Galaxy Fold (folded)', 344, 882), ('iPad', 820, 1180), ('Android tablet', 800, 1280)]
    for name, w, h in sizes:
        ctx = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, is_mobile=w < 700, has_touch=True)
        page = ctx.new_page(); page.goto(URL); page.wait_for_selector('#gallery .photo')
        m = page.evaluate("""() => {
          const r = id => document.getElementById(id).getBoundingClientRect();
          const nav = ['btnPrev','btnRandom','btnNext'].map(r);
          return { overflow: document.documentElement.scrollWidth - innerWidth,
                   navOk: nav.every(b => b.left >= 0 && b.right <= innerWidth + 0.5 && b.bottom <= innerHeight + 0.5 && b.height >= 44),
                   navMinW: Math.min(...nav.map(b => b.width)),
                   pillCounterOverlap: r('groupPill').left < r('counter').right && r('groupPill').right > r('counter').left,
                   actionsOk: ['btnReveal','btnCustom'].map(r).every(b => b.right <= innerWidth + 0.5 && b.left >= 0 && b.height >= 44) }; }""")
        page.click('#groupPill'); page.wait_for_timeout(350)
        sheet = page.evaluate("(() => { const s = document.getElementById('groupSheet').getBoundingClientRect(), a = document.getElementById('btnApply').getBoundingClientRect(); return s.top >= 0 && a.bottom <= innerHeight + 0.5; })()")
        page.screenshot(path=os.path.join(SHOTS, f'size_{w}x{h}_sheet.png')); page.keyboard.press('Escape')
        page.screenshot(path=os.path.join(SHOTS, f'size_{w}x{h}.png'))
        check(m['overflow'] <= 0 and m['navOk'] and m['actionsOk'] and not m['pillCounterOverlap'] and sheet,
              f"{name} {w}×{h}: no overflow, touch targets ≥44px, sheet fits ({m})")
        ctx.close()

    # ================= D. Hebrew / RTL =================
    ctx = b.new_context(viewport={'width': 390, 'height': 844}); page = ctx.new_page(); page.goto(URL)
    d = page.evaluate("({ dir: document.documentElement.dir, lang: document.documentElement.lang, body: getComputedStyle(document.body).direction, en: getComputedStyle(document.getElementById('nameEn')).direction })")
    check(d == {'dir': 'rtl', 'lang': 'he', 'body': 'rtl', 'en': 'ltr'}, f'RTL document, English names isolated LTR {d}')
    nav = page.evaluate("[...document.querySelectorAll('.nav button')].map(b => [b.textContent.trim(), Math.round(b.getBoundingClientRect().left)])")
    check(nav[0][0] == 'הקודם' and nav[0][1] > nav[2][1], f'RTL nav order: "הקודם" on the right, "הבא" on the left {nav}')
    ctx.close()
    b.close()

print('\nscreenshots:', SHOTS)
print('FAILURES:', fails if fails else 'none')
sys.exit(1 if fails else 0)
