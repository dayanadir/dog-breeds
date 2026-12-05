"""Runs every browser test against the website (repo root) and the app bundle (www/).

Requirements: Node 24+, Python 3 with Playwright (`pip install playwright && python3 -m playwright install chromium`)
or an installed Chrome (set CHROME_PATH=/path/to/chrome).
Usage:  npm run test:web
"""
import functools, http.server, os, pathlib, subprocess, sys, threading

ROOT = pathlib.Path(__file__).resolve().parent.parent
TESTS = ROOT / 'tests'

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

def serve(directory):
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=str(directory)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return f'http://localhost:{srv.server_address[1]}'

def run(script, url):
    print(f'\n=== {script} @ {url} ===', flush=True)
    r = subprocess.run([sys.executable, str(TESTS / script), url], text=True, capture_output=True)
    lines = r.stdout.strip().splitlines()
    for l in lines:
        if not l.startswith('PASS'): print(l)
    passed = sum(l.startswith('PASS') for l in lines)
    print(f'{passed} passed' + ('' if r.returncode == 0 else ' – FAILED'))
    if r.returncode and r.stderr: print(r.stderr[-2000:])
    return r.returncode == 0

subprocess.run(['node', str(ROOT / 'scripts' / 'build-web.mjs')], check=True)
site, app = serve(ROOT), serve(ROOT / 'www')
ok = all([
    run('test_picker.py', site + '/index.html'),
    run('test_custom.py', site + '/index.html'),
    run('test_picker.py', app + '/index.html'),
    run('test_custom.py', app + '/index.html'),
    run('test_app_shell.py', app),
])
print('\nALL PASSED' if ok else '\nSOME TESTS FAILED')
sys.exit(0 if ok else 1)
