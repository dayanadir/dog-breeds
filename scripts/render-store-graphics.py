"""Renders store-listing graphics from the real app bundle (www/) with Playwright + Chrome.

  store/graphics/play-icon-512.png        Google Play app icon (512×512)
  store/graphics/feature-graphic.png      Google Play feature graphic (1024×500)
  store/screenshots/<device>/NN-*.png     DRAFT screenshots (iPhone 6.9", iPad 13", Android phone)

Screenshots show breed photos whose distribution rights must be verified first (store/CONTENT-RIGHTS.md).
Usage:  npm run web:build && python3 scripts/render-store-graphics.py [path-to-chrome]
"""
import functools, http.server, pathlib, sys, threading
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / 'store'
(OUT / 'graphics').mkdir(parents=True, exist_ok=True)

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=str(ROOT)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = f'http://localhost:{srv.server_address[1]}'

FEATURE = f"""<!doctype html><html lang="he" dir="rtl"><head><meta charset="utf-8">
<link rel="stylesheet" href="{BASE}/fonts/fonts.css"><style>
html,body{{margin:0}} body{{width:1024px;height:500px;background:#F5F6F2;display:flex;align-items:center;gap:56px;padding:0 84px;box-sizing:border-box;font-family:Heebo}}
img{{width:300px;height:300px;border-radius:68px;box-shadow:0 24px 50px -24px rgba(23,37,29,.55)}}
h1{{margin:0;font-family:"Frank Ruhl Libre";font-weight:700;font-size:84px;color:#17251D;line-height:1.05}}
p{{margin:18px 0 0;font-size:34px;font-weight:500;color:#2E6B4E}}
</style></head><body><img src="{BASE}/assets/icon-only.png"><div><h1>גזעי כלבים</h1><p>לימוד וזיהוי גזעים לפי תמונות</p></div></body></html>"""

DEVICES = {  # name: (css width, css height, device pixel ratio) → required store pixel sizes
    'iphone-6.9': (430, 932, 3),      # 1290×2796
    'ipad-13': (1032, 1376, 2),       # 2064×2752
    'android-phone': (360, 640, 3)    # 1080×1920 (9:16 – Play allows at most 2:1)
}

def scenes(page):
    page.goto(f'{BASE}/www/index.html'); page.evaluate('localStorage.clear()'); page.reload()
    page.wait_for_selector('#gallery .photo'); page.wait_for_timeout(400)
    for _ in range(14): page.click('#btnNext')
    page.wait_for_timeout(500); yield '01-practice'
    page.click('#btnReveal'); page.wait_for_timeout(600); yield '02-info'
    page.click('#btnReveal')
    page.click('#btnCustom'); page.fill('#addNew input', 'גזעים שאני מתקשה בהם'); page.keyboard.press('Enter')
    for step in (9, 23, 41):
        for _ in range(step): page.click('#btnNext')
        page.click('#btnCustom')
    page.wait_for_timeout(300); page.click('#toastAction') if False else None
    page.evaluate("document.getElementById('toast').hidden = true")
    page.click('#groupPill'); page.wait_for_timeout(600); yield '03-groups'
    page.keyboard.press('Escape')
    page.click('#groupPill'); page.click('#selNone'); page.click('#customList input'); page.click('#btnApply')
    page.wait_for_timeout(500); yield '04-personal-group'

with sync_playwright() as p:
    b = p.chromium.launch(**({'executable_path': sys.argv[1]} if len(sys.argv) > 1 else {}))
    pg = b.new_page(viewport={'width': 1024, 'height': 500})
    pg.set_content(FEATURE); pg.wait_for_timeout(600)
    pg.screenshot(path=str(OUT / 'graphics' / 'feature-graphic.png')); pg.close()
    pg = b.new_page(viewport={'width': 512, 'height': 512})
    pg.set_content(f'<body style="margin:0"><img src="{BASE}/assets/icon-only.png" style="width:512px;height:512px;display:block">')
    pg.wait_for_timeout(300); pg.screenshot(path=str(OUT / 'graphics' / 'play-icon-512.png')); pg.close()
    for dev, (w, h, dpr) in DEVICES.items():
        (OUT / 'screenshots' / dev).mkdir(parents=True, exist_ok=True)
        ctx = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=dpr, is_mobile=w < 700, has_touch=True)
        page = ctx.new_page()
        for name in scenes(page):
            page.screenshot(path=str(OUT / 'screenshots' / dev / f'{name}.jpg'), type='jpeg', quality=90)
        ctx.close()
    b.close()
print('store graphics + draft screenshots written to store/')
