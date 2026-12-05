"""Renders the app icon / splash source images from assets/source/mark.svg (needs Python + Playwright + Chrome).

Outputs (inputs for `npx capacitor-assets generate`, see README):
  assets/icon-only.png        1024  full-bleed icon (iOS, legacy Android)
  assets/icon-foreground.png  1024  Android adaptive-icon foreground (transparent, inside the 66% safe zone)
  assets/icon-background.png  1024  Android adaptive-icon background
  assets/splash.png / splash-dark.png  2732  launch screen (light design in both modes)
Usage:  python3 scripts/render-assets.py [path-to-chrome]
"""
import sys, pathlib
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
MARK = (ROOT / 'assets/source/mark.svg').read_text()
GREEN, BG = '#2E6B4E', '#F5F6F2'

def svg(size, background, scale, rounded=0):
    s = scale * size / 1024
    off = (size - 1024 * s) / 2
    bg = '' if background is None else f'<rect width="{size}" height="{size}" rx="{rounded}" fill="{background}"/>'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 {size} {size}">{bg}'
            f'<g transform="translate({off} {off}) scale({s})">{MARK}</g></svg>')

def splash(size=2732, icon=520):
    # the full icon (rounded square) centred on the app background, like the Android 12+ system splash
    r = icon * 0.225
    inner = svg(1024, GREEN, 1.1).replace('<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="1024" viewBox="0 0 1024 1024">', '').replace('</svg>', '')
    off = (size - icon) / 2
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 {size} {size}">'
            f'<rect width="{size}" height="{size}" fill="{BG}"/>'
            f'<clipPath id="c"><rect x="{off}" y="{off}" width="{icon}" height="{icon}" rx="{r}"/></clipPath>'
            f'<g clip-path="url(#c)"><g transform="translate({off} {off}) scale({icon/1024})">{inner}</g></g></svg>')

OUT = {
    'icon-only.png': (svg(1024, GREEN, 1.1), 1024),
    'icon-foreground.png': (svg(1024, None, 1.1), 1024),
    'icon-background.png': (f'<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="1024"><rect width="1024" height="1024" fill="{GREEN}"/></svg>', 1024),
    'splash.png': (splash(), 2732),
    'splash-dark.png': (splash(), 2732),
    'source/preview-rounded.png': (svg(1024, GREEN, 1.1, rounded=230), 1024),
}

with sync_playwright() as p:
    kw = {'executable_path': sys.argv[1]} if len(sys.argv) > 1 else {}
    b = p.chromium.launch(**kw)
    for name, (markup, size) in OUT.items():
        page = b.new_page(viewport={'width': size, 'height': size})
        page.set_content(f'<html><body style="margin:0;background:transparent">{markup}</body></html>')
        page.locator('svg').first.screenshot(path=str(ROOT / 'assets' / name), omit_background=True)
        page.close()
        print('wrote assets/' + name)
    b.close()
