import json, os, sys, tempfile
from playwright.sync_api import sync_playwright

URL = sys.argv[1]
KEY, CKEY = 'dogs-study-v1', 'dogs-custom-groups-v1'
fails = []
SHOTS = os.environ.get('SHOTS_DIR') or tempfile.mkdtemp(prefix='shots-')
shot = lambda name: os.path.join(SHOTS, name)
def check(cond, msg):
    print(('PASS ' if cond else 'FAIL ') + msg)
    if not cond: fails.append(msg)

with sync_playwright() as p:
    b = p.chromium.launch(**({'executable_path': os.environ['CHROME_PATH']} if os.environ.get('CHROME_PATH') else {}))
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    ctx.route('**/fonts.googleapis.com/**', lambda r: r.abort())
    ctx.route('**/fonts.gstatic.com/**', lambda r: r.abort())
    page = ctx.new_page()
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))

    def info():
        return page.evaluate("""() => ({
          counter: document.getElementById('counter').textContent.trim(),
          label: document.getElementById('groupName').textContent,
          eyebrow: document.getElementById('eyebrow').textContent,
          name: document.getElementById('nameHe').textContent,
          btn: document.getElementById('btnCustomText').textContent,
          isIn: document.getElementById('btnCustom').classList.contains('is-in'),
          cardHidden: document.getElementById('card').hidden,
          toast: document.getElementById('toast').hidden ? '' : document.getElementById('toastText').textContent,
          empty: !document.getElementById('emptyState').hidden,
          customs: (() => { try { return JSON.parse(localStorage.getItem('dogs-custom-groups-v1')); } catch (e) { return null; } })(),
          sel: JSON.parse(localStorage.getItem('dogs-study-v1') || 'null')})""")
    def dog_id():
        src = page.get_attribute('#gallery .photo', 'src')   # img/065_1.jpeg → 65 (names aren't unique)
        return int(src.split('/')[-1].split('_')[0])
    def group_of():
        return int(info()['eyebrow'].split('·')[0].replace('קבוצה', '').strip())
    def total():
        return int(info()['counter'].split('/')[1])
    def customs():
        c = info()['customs']; return c['groups'] if c else []
    snapshot = None

    page.goto(URL); page.evaluate('localStorage.clear()'); page.reload()
    snapshot = page.evaluate('JSON.stringify(DOGS_DATA)')

    # --- 1. no groups yet: button opens create sheet, info stays hidden
    i = info()
    check(i['btn'] == 'הוסף לקבוצה אישית' and not i['isIn'], f"initial button: {i['btn']}")
    page.screenshot(path=shot('01_main.png'))
    first_name = i['name']
    page.click('#btnCustom')
    check(page.is_visible('#addSheet') and page.is_hidden('#addFoot'), 'no groups → create sheet (no footer)')
    check(page.evaluate("document.activeElement.name") == 'name', 'name input focused')
    check(first_name not in page.text_content('#addSheet'), 'sheet does not reveal breed name')
    page.screenshot(path=shot('02_create_first.png'))
    page.fill('#addNew input', 'גזעים שאני מתקשה בהם'); page.keyboard.press('Enter')
    i = info()
    check(not page.is_visible('#addSheet'), 'sheet closes after creating first group')
    check(i['isIn'] and i['btn'] == 'בקבוצה אישית', f"button turns filled: {i['btn']}")
    check(i['cardHidden'], 'info stays hidden while assigning')
    check('נוצרה' in i['toast'] and first_name not in i['toast'], f"toast: {i['toast']}")
    cs = customs()
    check(len(cs) == 1 and cs[0]['name'] == 'גזעים שאני מתקשה בהם' and cs[0]['dogs'] == [dog_id()], f'stored: {cs}')
    page.screenshot(path=shot('03_added.png'))
    bg = page.eval_on_selector('#btnCustom', 'e => getComputedStyle(e).backgroundColor')
    check(bg == 'rgb(168, 90, 20)', f'filled amber bg {bg}')

    # --- 2. single group: one tap toggles, with undo
    page.click('#btnNext')
    check(not info()['isIn'], 'next dog not in group')
    page.click('#btnCustom')
    check(not page.is_visible('#addSheet') and info()['isIn'], 'one tap adds (no sheet)')
    check(info()['toast'].startswith('נוסף ל'), f"toast add: {info()['toast']}")
    page.click('#toastAction')
    check(not info()['isIn'] and len(customs()[0]['dogs']) == 1, 'undo add')
    page.click('#btnCustom'); check(info()['isIn'], 're-add')
    # collect dogs from different original groups (positions 30, 60, 90 in all)
    for _ in range(28): page.click('#btnNext')
    page.click('#btnCustom')
    for _ in range(40): page.click('#btnNext')
    page.click('#btnCustom')
    for _ in range(30): page.click('#btnNext')
    page.click('#btnCustom')
    hard = customs()[0]['dogs']
    check(len(hard) == 5, f'5 dogs in group: {hard}')
    hard_groups = sorted({page.evaluate('i => DOGS_DATA.dogs.find(d=>d.id===i).group', d) for d in hard})
    print('   hard dogs', hard, 'groups', hard_groups)

    # --- 3. picker shows custom section (amber, count) ; choose only custom
    page.click('#groupPill')
    row = page.locator('#customList .custom-row')
    check(row.count() == 1 and row.locator('.g-count').text_content() == '5', 'custom row with count 5')
    rowbg = row.evaluate('e => getComputedStyle(e).backgroundColor')
    check(rowbg != 'rgba(0, 0, 0, 0)', f'custom row tinted {rowbg}')
    s = page.text_content('#sheetSummary'); check('8 מתוך 9' in s, f'summary counts custom in total: {s}')
    page.click('#selNone'); row.locator('input').check()
    check('5' in page.text_content('#sheetSummary'), 'summary 5 breeds')
    page.screenshot(path=shot('04_picker_custom.png'))
    page.click('#btnApply')
    i = info()
    check(total() == 5 and i['label'] == 'גזעים שאני מתקשה בהם', f"custom-only: {i['label']} {i['counter']}")
    check(page.eval_on_selector('#groupPill', 'e => e.classList.contains("has-custom")'), 'pill marked custom')
    check(i['sel']['groups'] == [customs()[0]['id']], f"selection stored: {i['sel']}")
    page.screenshot(path=shot('05_custom_only.png'))

    # --- 4. next / prev / random only within the custom group
    seen = []; c0 = info()['counter']
    check(c0.startswith('5'), f'stays on current (last added) dog after apply: {c0}')
    for _ in range(5): seen.append(dog_id()); page.click('#btnNext')
    check(sorted(seen) == sorted(hard), 'next cycles exactly the custom group')
    check(info()['counter'] == c0, 'wraps around back to start')
    page.click('#btnNext'); check(info()['counter'].startswith('1 '), 'next from last → 1')
    page.click('#btnPrev'); check(info()['counter'].startswith('5'), 'prev from 1 wraps to 5')
    for r in range(3):
        start = dog_id(); got = []
        for _ in range(4): page.click('#btnRandom'); got.append(dog_id())
        check(set(got) <= set(hard) and len(set(got)) == 4 and start not in got, f'random round {r} ok {got}')

    # --- 5. remove the current dog (the displayed one)
    cur = dog_id(); name = info()['name']; pos = int(info()['counter'].split('/')[0])
    page.click('#btnCustom')
    i = info()
    check(i['name'] == name and i['counter'].startswith('–') and total() == 4, f"stays on screen, counter {i['counter']}")
    check('לא ייכלל' in i['toast'], f"toast: {i['toast']}")
    page.screenshot(path=shot('06_removed_current.png'))
    page.click('#toastAction')
    check(info()['counter'].startswith(str(pos)) and total() == 5, f"undo restores {info()['counter']}")
    page.click('#btnCustom')            # remove again
    rest = [d for d in hard if d != cur]
    order = sorted(hard, key=lambda x: x)  # deck order == id order
    exp_next = order[(order.index(cur) + 1) % 5]
    page.click('#btnNext')
    check(dog_id() == exp_next if exp_next != cur else True, f'next after removal continues to following dog ({dog_id()} vs {exp_next})')
    seen = set()
    for _ in range(12): page.click('#btnRandom'); seen.add(dog_id())
    check(cur not in seen and seen == set(rest), f'random never shows removed dog: {seen}')
    for _ in range(4): seen.add(dog_id()); page.click('#btnPrev')
    check(cur not in seen, 'prev never shows removed dog')

    # --- 6. empty the group completely → empty state
    for _ in range(4):
        page.click('#btnCustom'); page.click('#btnNext') if total() else None
    i = info()
    if not i['empty']: page.click('#btnNext'); i = info()
    check(i['empty'] and customs()[0]['dogs'] == [], f"empty state shown, group empty ({customs()[0]['dogs']})")
    check(page.is_disabled('#btnNext') and page.is_disabled('#btnRandom'), 'nav disabled in empty state')
    check(page.text_content('#emptyTitle') == 'הקבוצה האישית ריקה', 'empty title')
    page.screenshot(path=shot('07_empty.png'))
    page.reload()
    check(info()['empty'], 'empty state persists after reload')
    page.click('#emptyPick')
    check(page.is_visible('#groupSheet') and page.is_disabled('#btnApply'), 'picker from empty: apply disabled for empty custom')
    check('ריקה' in page.text_content('#sheetSummary'), f"summary: {page.text_content('#sheetSummary')}")
    page.keyboard.press('Escape')
    page.click('#emptyAll')
    check(total() == 101 and not info()['empty'], 'practice all from empty state')

    # --- 7. union de-dup: group 6 + custom group containing a group-6 dog + others
    g6 = page.evaluate('DOGS_DATA.dogs.filter(d=>d.group===6).map(d=>d.id)')
    page.evaluate(f"""() => {{ const c = JSON.parse(localStorage.getItem('{CKEY}')); c.groups[0].dogs = [{g6[0]}, {g6[1]}, 1, 100]; localStorage.setItem('{CKEY}', JSON.stringify(c)); }}""")
    page.reload()
    page.click('#groupPill'); page.click('#selNone')
    page.click('#customList input'); page.click('#groupList input[value="6"]')
    s = page.text_content('#sheetSummary')
    check('<b>' not in s and '7' in s, f'union deduped 5+4-2=7: {s}')
    page.click('#btnApply')
    check(total() == 7, f"pool 7: {info()['counter']}")
    check(info()['label'] == '2 קבוצות · 7 גזעים', f"label {info()['label']}")
    ids = []
    for _ in range(7): ids.append(dog_id()); page.click('#btnNext')
    check(len(set(ids)) == 7, f'no duplicates in pool: {ids}')
    # removing a dog that is also in group 6 keeps it in the pool
    while dog_id() != g6[0]: page.click('#btnNext')
    page.click('#btnCustom')
    check(total() == 7 and not info()['counter'].startswith('–') and dog_id() == g6[0], f"removed dog still in pool via group 6: {info()['counter']}")

    # --- 8. multiple groups: create in picker, rename, duplicate/empty name, add-sheet with checkboxes
    page.click('#groupPill')
    page.click('#pickerNew .add-row'); page.fill('#pickerNew input', 'כלבים גדולים'); page.click('#pickerNew button[type=submit]')
    check(page.locator('#customList .custom-row').count() == 2, 'second group created in picker')
    check('ריקה' in page.locator('#customList .custom-row').nth(1).text_content(), 'empty group labelled')
    page.click('#pickerNew .add-row'); page.fill('#pickerNew input', 'כלבים גדולים'); page.click('#pickerNew button[type=submit]')
    check(page.is_visible('#pickerNew .form-err'), 'duplicate name rejected')
    page.click('#pickerNew [data-act=new-cancel]')
    # select only the empty new group → can't apply
    page.click('#selNone'); page.locator('#customList .custom-row').nth(1).locator('input').check()
    check(page.is_disabled('#btnApply'), 'only-empty selection cannot be confirmed')
    # rename first group
    page.locator('#customList .custom-row').nth(0).locator('.row-edit').click()
    page.fill('#customList form input', ''); page.click('#customList form button[type=submit]')
    check(page.is_visible('#customList .form-err'), 'empty rename rejected')
    page.fill('#customList form input', 'כלבים גדולים'); page.click('#customList form button[type=submit]')
    check('קיימת' in page.text_content('#customList .form-err'), 'rename to duplicate rejected')
    page.fill('#customList form input', 'קשים לי'); page.click('#customList form button[type=submit]')
    check(customs()[0]['name'] == 'קשים לי', 'renamed')
    check(page.is_checked('#customList .custom-row:nth-child(2) input'), 'draft selection survives rename')
    page.screenshot(path=shot('08_picker_two.png'))
    page.click('#sheetClose')
    check(info()['label'] == '2 קבוצות · 7 גזעים', f"cancel keeps selection: {info()['label']}")
    # now the practice button opens the chooser
    page.click('#btnCustom')
    check(page.is_visible('#addSheet') and page.locator('#addList input').count() == 2, 'several groups → chooser sheet')
    page.screenshot(path=shot('09_add_sheet.png'))
    page.locator('#addList input').nth(1).check()
    check(page.locator('#addList .g-count').nth(1).text_content() == '1', 'count updates live')
    check(info()['btn'] == 'ב־2 קבוצות אישיות' or info()['btn'] == 'בקבוצה אישית', f"btn {info()['btn']}")
    page.locator('#addList input').nth(0).check()
    check(info()['btn'] == 'ב־2 קבוצות אישיות', f"in two groups: {info()['btn']}")
    page.click('#addNew .add-row'); page.fill('#addNew input', 'שלישית'); page.keyboard.press('Enter')
    check(page.is_visible('#addSheet') and page.locator('#addList input:checked').count() == 3, 'create from chooser adds current dog')
    page.keyboard.press('Escape')
    check(not page.is_visible('#addSheet') and info()['btn'] == 'ב־3 קבוצות אישיות', 'esc closes chooser')
    page.click('#btnReveal')
    check(page.locator('#customTags .tag-custom').count() == 3, 'tags in revealed card')
    page.screenshot(path=shot('10_revealed_tags.png'), full_page=True)

    # --- 9. delete a selected group (cancel first, then confirm)
    page.click('#groupPill')
    page.locator('#customList .custom-row').nth(0).locator('.row-edit').click()
    page.click('#customList [data-act=delete]')
    check('למחוק' in page.text_content('#customList'), 'delete asks for confirmation')
    page.screenshot(path=shot('11_delete_confirm.png'))
    page.click('#customList [data-act=edit-cancel]')
    check(len(customs()) == 3, 'cancel delete keeps group')
    page.locator('#customList .custom-row').nth(0).locator('.row-edit').click()
    page.click('#customList [data-act=delete]'); page.click('#customList [data-act=delete-yes]')
    check(len(customs()) == 2 and all(c['name'] != 'קשים לי' for c in customs()), 'deleted')
    sel = info()['sel']['groups']
    check(all(not isinstance(x, str) or x in [c['id'] for c in customs()] for x in sel), f'deleted id removed from selection {sel}')
    page.click('#sheetClose')
    check(total() == 5, f"pool now group 6 only: {info()['counter']}")

    # delete the only selected group → fallback to all
    page.click('#groupPill'); page.click('#selNone'); page.locator('#customList .custom-row').nth(1).locator('input').check(); page.click('#btnApply')
    cnt = total(); check(cnt == 1, f'third group has 1 dog: {cnt}')
    page.click('#btnRandom'); check('רק גזע אחד' in info()['toast'], 'random with single breed explains')
    page.click('#groupPill'); page.locator('#customList .custom-row').nth(1).locator('.row-edit').click()
    page.click('#customList [data-act=delete]'); page.click('#customList [data-act=delete-yes]'); page.click('#sheetClose')
    check(total() == 101 and info()['label'] == 'כל הגזעים', 'deleting only selected group → all')

    # --- 10. random round not reset by membership edits (pool unchanged = all)
    page.click('#groupPill'); page.click('#selAll'); page.click('#btnApply')
    start = dog_id(); got = []
    print('   customs now', [c['name'] for c in customs()], info()['sel'])
    for k in range(60):
        page.click('#btnRandom'); got.append(dog_id())
        if k % 7 == 0: page.click('#btnCustom') if page.locator('#btnCustom[aria-haspopup]').count() == 0 else None
    import collections; print('   dups', [x for x, n in collections.Counter(got).items() if n > 1], 'start in', start in got)
    check(len(set(got)) == 60 and start not in got, 'no repeats within round despite membership edits')

    # --- 11. persistence + robustness of stored data
    names_before = [c['name'] for c in customs()]
    page.reload()
    check([c['name'] for c in customs()] == names_before, 'groups persist after reload')
    page.evaluate(f"""localStorage.setItem('{CKEY}', JSON.stringify({{version:1, groups:[
        {{id:'cA', name:'  טובה  ', dogs:[3,3,999,'7']}}, {{id:'bad id', name:'x', dogs:[1]}}, {{id:'cA', name:'dup', dogs:[]}},
        {{id:'cB', name:'', dogs:'nope'}}, null]}}));
        localStorage.setItem('{KEY}', JSON.stringify({{groups:['cA','cZZ', 6], index: 2}}))""")
    page.reload()
    cs = page.evaluate("JSON.parse(localStorage.getItem('dogs-custom-groups-v1'))")
    page.click('#groupPill'); rows = page.locator('#customList .custom-row').all_text_contents(); page.click('#sheetClose')
    check(page.locator('#customList .custom-row').count() == 2, f'malformed entries dropped: {rows}')
    check(total() == 7, f"selection cA(3,7)+6(5) → 7; unknown cZZ dropped: {info()['counter']}")
    page.evaluate(f"localStorage.setItem('{CKEY}', '{{broken')"); page.reload()
    check(total() == 7 - 2 or total() == 5, f"corrupt custom storage → only group 6: {info()['counter']}")
    page.evaluate(f"localStorage.setItem('{KEY}', JSON.stringify({{group: '7', index: 1}}))"); page.reload()
    check(total() == 7 and info()['counter'].startswith('2'), 'old single-group format still migrates')

    # --- 12. cross-tab sync
    page.evaluate(f"localStorage.removeItem('{CKEY}')"); page.reload()
    p2 = ctx.new_page(); p2.goto(URL)
    p2.evaluate(f"localStorage.setItem('{CKEY}', JSON.stringify({{version:1, groups:[{{id:'cT', name:'מטאב אחר', dogs:[{dog_id()}]}}]}}))")
    page.wait_for_timeout(300)
    check(info()['isIn'], 'other tab change reflected')
    p2.close()

    # --- 13. original data untouched
    check(page.evaluate('JSON.stringify(DOGS_DATA)') == snapshot, 'DOGS_DATA unchanged')
    check(not errors, f'no JS errors {errors}')

    # narrow screen + desktop look
    page.set_viewport_size({'width': 320, 'height': 640}); page.screenshot(path=shot('12_narrow.png'))
    page.set_viewport_size({'width': 1200, 'height': 900}); page.click('#groupPill'); page.screenshot(path=shot('13_desktop.png'))
    b.close()

print('\nFAILURES:', fails if fails else 'none')
sys.exit(1 if fails else 0)
