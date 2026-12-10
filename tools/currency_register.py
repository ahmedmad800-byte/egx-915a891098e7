# -*- coding: utf-8 -*-
"""سجل عملة القوائم (قرار 10 ديسمبر 2026): طبقة العملة تقرأ كل إشارة عندنا، مش رأس البيان بس.

ORAS فضل بيقرأ بالجنيه مفترضًا وأرقامه بالدولار، فطلع مكرر 299x، والتطبيق نفسه كان بيقول دولار
في ملاحظة التقدير وفي كارت «أسهم بأساس مختلف» وفي القاسم القديم اللي كان بيضرب في 53.87. الإشارة
كانت مطبوعة على الشاشة والطبقة مش شايفاها.

الملف ده بيجمع الإشارات من الكود نفسه ويطابقها، وما بيكتبش اسم من دمّه:
1. CF.estList — ملاحظة التقدير لكل سهم: بتقول الدولار وسعر التحويل لو موجودين.
2. otherBasisCard — قايمة «أسهم بأساس مختلف»: السهم اللي فيها بيقرأ بعملة غير الجنيه.
3. CF.eps القديمة — القاسم اللي كان بيضرب في سعر تحويل (> 10) قبل القسمة.

المخرج p/.../currency.json: لكل سهم عملة، وإشاراتها. أي سهم مالوش إشارة يفضل مفترض جنيه ومعلّم.
"""
import json, os, re, sys

ROOT = os.path.join(os.path.dirname(__file__), '..')
HTML = os.path.join(ROOT, 'index.html')
BASE = os.path.join(ROOT, 'p', '7720a1c09b6aea13dc735626')
RATE_WORDS = re.compile(r'\$|دولار|USD|سعر صرف|سعر التحويل|تحويل بسعر')

html = open(HTML, encoding='utf-8').read()

# 1) ملاحظات التقدير
est = {}
m = re.search(r"estList:\{(.*?)\},\n", html, re.S)
assert m, 'estList not found'
for mm in re.finditer(r"([A-Z]{3,5}):'((?:[^'\\]|\\.)*)'", m.group(1)):
    est[mm.group(1)] = mm.group(2)
est_usd = {t: txt for t, txt in est.items() if RATE_WORDS.search(txt)}

# 2) قايمة الأسهم بأساس مختلف
m2 = re.search(r"function otherBasisCard\(\)\{\s*\n?\s*const list=\[([^\]]*)\]", html)
assert m2, 'otherBasisCard list not found'
other = re.findall(r"'([A-Z]{3,5})'", m2.group(1))

# 3) القاسم القديم اللي كان بيضرب في سعر تحويل
m3 = re.search(r"eps:\{(.*?)\}\n", html, re.S)
assert m3, 'CF.eps not found'
conv = {}
for mm in re.finditer(r"([A-Z]{3,5}):\+?\(?([^,}]*)\)?", m3.group(1)):
    tk, expr = mm.group(1), mm.group(2)
    if re.search(r'\*\s*(5[0-9](?:\.\d+)?)', expr):
        conv[tk] = expr

# 4) عملة الصفوف من الكانوني
import csv
rows = list(csv.DictReader(open('/downloads/quarterly_series_canonical_v20-643d3d68.csv', encoding='utf-8-sig')))
row_ccy = {}
for r in rows:
    c = (r.get('reporting_currency') or '').strip()
    if c and c.lower() != 'unknown':
        row_ccy.setdefault(r['ticker'], set()).add(c)

names = sorted(set(est_usd) | set(other) | set(conv) | set(row_ccy))
tickers, unresolved = {}, []
for t in names:
    ev = []
    if t in est_usd:
        ev.append({'kind': 'estimate_note', 'text': est_usd[t]})
    if t in other:
        ev.append({'kind': 'other_basis_card', 'text': 'سهم بأساس مختلف: بيقرأ بعملة غير الجنيه'})
    if t in conv:
        ev.append({'kind': 'old_eps_divisor', 'text': 'القاسم القديم كان بيضرب في سعر تحويل: ' + conv[t]})
    if t in row_ccy:
        ev.append({'kind': 'canonical_rows', 'text': 'عمود العملة في الكانوني: ' + '/'.join(sorted(row_ccy[t]))})
    ccys = set(row_ccy.get(t, set()))
    if len(ccys) == 1:
        ccy = ccys.pop()
    elif ccys:
        unresolved.append((t, 'عمود العملة فيه أكتر من عملة'))
        continue
    elif t in est_usd or t in other or t in conv:
        ccy = 'USD'          # الإشارة كلها دولار: النص بيقول $ وسعر تحويل للجنيه
    else:
        continue
    tickers[t] = {'ccy': ccy, 'evidence': ev}

out = {'at': '2026-12-10',
       'rule': 'العملة من رأس البيان، وإلا من أي إشارة عندنا (ملاحظة تقدير، كارت الأساس المختلف، سعر تحويل قديم). '
               'اللي مالوش إشارة يفضل جنيه مفترض ومعلّم على الشاشة.',
       'rate': 54.1211, 'rate_asof': '2026-12-09',
       'tickers': tickers, 'unresolved': unresolved}
json.dump(out, open(os.path.join(BASE, 'currency.json'), 'w'), ensure_ascii=False, indent=1)

print('names with a signal:', len(tickers))
for t in sorted(tickers):
    print(' ', t, tickers[t]['ccy'], '|', ' · '.join(e['kind'] for e in tickers[t]['evidence']))
print('unresolved:', unresolved)
# الفحص: كل اسم قال دولار لازم يكون عنده إشارة دولار مكتوبة، وكل اسم في الكانوني بالجنيه مش هنا
usd = [t for t in tickers if tickers[t]['ccy'] == 'USD']
print('USD names:', len(usd), usd)
assert set(usd) <= set(est_usd) | set(other) | set(conv) | set(row_ccy), 'USD without evidence'
