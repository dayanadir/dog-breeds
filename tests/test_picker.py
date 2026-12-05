import json, os, sys, tempfile
from playwright.sync_api import sync_playwright

URL = sys.argv[1]
KEY = 'dogs-study-v1'
fails = []
SHOTS = os.environ.get('SHOTS_DIR') or tempfile.mkdtemp(prefix='shots-')
shot = lambda name: os.path.join(SHOTS, name)
def check(cond, msg):
    print(('PASS ' if cond else 'FAIL ') + msg)
    if not cond: fails.append(msg)

with sync_playwright() as p:
    b = p.chromium.launch(**({'executable_path': os.environ['CHROME_PATH']} if os.environ.get('CHROME_PATH') else {}))
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    page = ctx.new_page()
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('console', lambda m: m.type == 'error' and errors.append(m.text))
    page.route('**/fonts.googleapis.com/**', lambda r: r.abort())
    page.route('**/fonts.gstatic.com/**', lambda r: r.abort())

    def info():
        return page.evaluate("""() => ({
          counter: document.getElementById('counter').textContent.trim(),
          label: document.getElementById('groupName').textContent,
          eyebrow: document.getElementById('eyebrow').textContent,
          name: document.querySelector('#gallery .photo').getAttribute('src'),
          stored: localStorage.getItem('dogs-study-v1')})""")
    def group_of():
        return int(info()['eyebrow'].split('·')[0].replace('קבוצה', '').strip())
    def total():
        return int(info()['counter'].split('/')[1])

    # 1. default = all groups
    page.goto(URL); page.evaluate('localStorage.clear()'); page.reload()
    i = info()
    check(i['label'] == 'כל הגזעים' and total() == 101, f"default all: {i['label']} {i['counter']}")
    check(not page.is_visible('#groupSheet'), 'sheet closed initially')
    page.screenshot(path=shot('01_main.png'))

    # 2. open sheet, all checked
    page.click('#groupPill')
    check(page.is_visible('#groupSheet'), 'sheet opens on pill click')
    check(page.eval_on_selector_all('#groupList input', 'bs => bs.every(b => b.checked)'), 'all boxes checked')
    check(page.is_disabled('#selAll') and not page.is_disabled('#selNone'), 'select-all disabled when all selected')
    page.screenshot(path=shot('02_sheet_all.png'))

    # 3. clear → empty can't be confirmed
    page.click('#selNone')
    check(page.is_disabled('#btnApply'), 'apply disabled on empty selection')
    check('לפחות' in page.text_content('#sheetSummary'), 'empty hint shown')
    page.screenshot(path=shot('03_sheet_empty.png'))
    page.evaluate("document.getElementById('btnApply').click()")  # force click anyway
    check(page.is_visible('#groupSheet') and total() == 101, 'forced apply of empty does nothing')

    # 4. choose groups 6 + 10 (5 + 6 breeds)
    page.click('#groupList input[value="6"]'); page.click('#groupList input[value="10"]')
    s = page.text_content('#sheetSummary')
    check('2' in s and '11' in s, f'summary shows 2 groups / 11 breeds: {s}')
    page.screenshot(path=shot('04_sheet_two.png'))
    page.click('#btnApply')
    check(not page.is_visible('#groupSheet'), 'sheet closes on apply')
    i = info()
    check(total() == 11, f"union size 11: {i['counter']}")
    check(i['label'] == 'קבוצות 6, 10 · 11 גזעים', f"pill label: {i['label']}")
    check(json.loads(i['stored'])['groups'] == [6, 10], f"stored: {i['stored']}")
    page.screenshot(path=shot('05_main_two.png'))

    # 5. next/prev cycle stays in selection and wraps
    seen = []
    for _ in range(11):
        seen.append((info()['name'], group_of())); page.click('#btnNext')
    check(all(g in (6, 10) for _, g in seen), 'next stays in selected groups')
    check(len(set(n for n, _ in seen)) == 11, 'next visits all 11 breeds')
    check(info()['counter'].startswith('1'), 'next wraps to 1')
    page.click('#btnPrev')
    check(info()['counter'].startswith('11'), f"prev wraps to last: {info()['counter']}")
    check(group_of() in (6, 10), 'prev stays in selection')

    # 6. random: within selection, no repeats during a round
    for rnd in range(3):
        start = info()['name']; names = []
        for _ in range(10):
            page.click('#btnRandom'); names.append((info()['name'], group_of()))
        check(all(g in (6, 10) for _, g in names), f'round {rnd}: random within selection')
        ns = [n for n, _ in names]
        check(len(set(ns)) == 10 and start not in ns, f'round {rnd}: 10 distinct, none = start dog')

    # 6b. random after manual navigation never repeats current dog immediately
    rep = 0
    for _ in range(60):
        if _ % 3 == 0: page.click('#btnNext')
        before = info()['name']; page.click('#btnRandom')
        if info()['name'] == before: rep += 1
    check(rep == 0, f'no immediate repeat after next+random ({rep})')

    # 7. persistence across reload
    page.reload()
    i = info()
    check(total() == 11 and i['label'].startswith('קבוצות 6, 10'), 'selection persists after reload')

    # 8. cancel (Esc / close / backdrop) doesn't apply
    page.click('#groupPill'); page.click('#groupList input[value="1"]'); page.keyboard.press('Escape')
    check(not page.is_visible('#groupSheet') and total() == 11, 'Esc cancels')
    page.click('#groupPill')
    check(not page.is_checked('#groupList input[value="1"]'), 'draft reset on reopen')
    page.click('#groupList input[value="1"]'); page.click('#sheetClose')
    check(total() == 11, 'X closes without applying')
    page.click('#groupPill'); page.click('#groupList input[value="1"]'); page.mouse.click(195, 20)
    check(not page.is_visible('#groupSheet') and total() == 11, 'backdrop tap cancels')

    # 9. keeps current dog if still included when expanding selection
    cur = info()['name']
    page.click('#groupPill'); page.click('#groupList input[value="1"]'); page.click('#btnApply')
    check(total() == 33 and info()['name'] == cur, f'expanding keeps current dog ({info()["counter"]})')
    # random in new union hits group 1 too
    gs = set()
    for _ in range(32): page.click('#btnRandom'); gs.add(group_of())
    check(gs == {1, 6, 10}, f'random covers all of union: {gs}')

    # 10. single group label
    page.click('#groupPill'); page.click('#selNone'); page.click('#groupList input[value="5"]'); page.click('#btnApply')
    check(info()['label'] == 'קבוצה 5: כלבי שפיץ' and total() == 9, f"single label: {info()['label']}")
    # select all
    page.click('#groupPill'); page.click('#selAll'); page.click('#btnApply')
    check(info()['label'] == 'כל הגזעים' and total() == 101, 'select all → 101')

    # 11. keyboard nav disabled while sheet open; space toggles checkbox
    page.click('#groupPill'); before = info()['counter']
    page.keyboard.press('ArrowLeft'); page.keyboard.press('r')
    check(info()['counter'] == before, 'keys ignored while sheet open')
    page.keyboard.press('Escape')

    # 12. migration from previous version format
    for old, exp in [({'group': '7', 'index': 3}, (7, 4)), ({'group': 'all', 'index': 50}, (101, 51)),
                     ({'group': 99, 'index': 0}, (101, 1)), ({'group': '2', 'index': 500}, (17, 1)),
                     ({'groups': [], 'index': 0}, (101, 1)), ({'groups': [9, 9, 'x', 42, 1], 'index': 5}, (48, 6))]:
        page.evaluate(f"localStorage.setItem('{KEY}', {json.dumps(json.dumps(old))})"); page.reload()
        c = info()['counter']; t = total(); idx = int(c.split('/')[0])
        ok = (t == exp[0] or (exp[0] == 7 and t == 7)) and idx == exp[1]
        check(ok, f'migrate {old} → {c}; stored {info()["stored"]}')
    page.evaluate(f"localStorage.setItem('{KEY}', 'garbage{{')"); page.reload()
    check(total() == 101, 'corrupt storage → all')

    errors[:] = [x for x in errors if 'ERR_FAILED' not in x]; check(not errors, f'no console errors {errors}')

    # desktop look
    page.set_viewport_size({'width': 1200, 'height': 900}); page.click('#groupPill')
    page.screenshot(path=shot('06_desktop_sheet.png'))
    b.close()

print('\nFAILURES:', fails if fails else 'none')
sys.exit(1 if fails else 0)
