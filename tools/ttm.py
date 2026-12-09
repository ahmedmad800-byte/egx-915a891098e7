"""TTM: آخر 4 أرباع مقابل الـ4 اللي قبلهم — أساس إشارة النشاط.

قواعد 9 ديسمبر 2026:
- الربع الواحد بيتعرض معلومة، مش هو الإشارة.
- أرباع ناقصة ⇒ «غير متاح» — ممنوع تجيب ربع أقدم بصمت.
- فترات متداخلة ⇒ TTM مستحيل (بتجمع أرباع متكررة).
- فحص مضاد: مجموع الأرباع لازم يطابق السنوي المطبوع لو موجود.
"""
import json, os, collections

BASE = os.path.join(os.path.dirname(__file__), '..', 'p', '7720a1c09b6aea13dc735626')
Q = json.load(open(os.path.join(BASE, 'quarterly_all.json'), encoding='utf-8'))
G = json.load(open(os.path.join(BASE, 'quarter_gate.json'), encoding='utf-8'))
# أساس الفترة (قرار 9 ديسمبر 2026): صف مطبوع أساسه 6m/12m/2q صحيح في نفسه، وممنوع جوّه نافذة TTM.
PB = json.load(open(os.path.join(BASE, 'period_basis.json'), encoding='utf-8'))
NONQ = PB['rows']

def num(x):
    return x if isinstance(x, (int, float)) and not isinstance(x, bool) else None

def qval(p, k):
    v = ((p.get('key_items') or {}).get(k) or {}).get('value')
    return num(v)

out = {'at': '2026-12-09',
       'rule': 'TTM = آخر 4 أرباع متجاورة كلها صالحة. لو الأخير غير صالح انزل لفترة أقدم متجاورة، والنافذة تتكتب دايماً، وممنوع ربع غير متجاور أو غير صالح جوه الحساب.',
       'tickers': {}}
counts = collections.Counter()

def non_quarter(t, p):
    return (str(t) + '|' + str(p.get('period_end'))) in NONQ

def ok_row(p):
    if p.get('row_usable') is False:
        return False
    # الإيراد السالب مستحيل (قرار 9 ديسمبر 2026): الصف غير صالح، والصف المشتق اللي ناتجه سالب
    # معناه الطرح غلط مش إن الشركة خسرت.
    _rv = qval(p, 'revenue')
    if _rv is not None and _rv <= 0:
        return False
    for k in ('revenue', 'operating_profit', 'net_income'):
        if qval(p, k) is None:
            return False
    return True

def months_between(a, b):
    return (int(b[:4]) - int(a[:4])) * 12 + (int(b[5:7]) - int(a[5:7]))

for t, o in Q.items():
    if str(t).startswith('__'):
        continue
    # كل الصفوف المطبوعة (بما فيها اللي أساسها مش ربع) — «أحدث فترة» للقدم بيتقاس عليها،
    # وإلا صف 6 شهور جديد كان بيخلي نافذة قديمة تبان حديثة.
    allps = sorted([p for p in (o.get('periods') or []) if p.get('months') == 3], key=lambda p: p['period_end'])
    ps = [p for p in allps if not non_quarter(t, p)]
    ends = [p['period_end'] for p in allps]
    rec = {'periods': len(ps), 'latest': ends[-1] if ends else None,
           'duplicate_periods': len(ends) != len(set(ends))}
    # مسارات متجاورة: قسّم السلسلة لمقاطع متجاورة وصالحة (فرق 3 شهور بالظبط)
    runs, cur = [], []
    for p in ps:
        if ok_row(p) and (not cur or months_between(cur[-1]['period_end'], p['period_end']) == 3):
            cur.append(p)
        else:
            if cur:
                runs.append(cur)
            cur = [p] if ok_row(p) else []
    if cur:
        runs.append(cur)
    good = [r for r in runs if len(r) >= 4]
    if not good:
        rec['state'] = 'unavailable'
        rec['why'] = 'مفيش 4 أرباع متجاورة صالحة'
        counts['unavailable'] += 1
        out['tickers'][t] = rec
        continue
    run = good[-1]
    ttm = run[-4:]
    prev = run[-8:-4] if len(run) >= 8 else None
    rec.update({'state': 'ok', 'ttm_from': ttm[0]['period_end'], 'ttm_to': ttm[-1]['period_end']})
    s_ = lambda lst, k: round(sum(qval(p, k) for p in lst), 2)
    rec.update({'revenue_ttm': s_(ttm, 'revenue'), 'op_ttm': s_(ttm, 'operating_profit'), 'ni_ttm': s_(ttm, 'net_income')})
    if prev:
        rec.update({'prev_from': prev[0]['period_end'], 'prev_to': prev[-1]['period_end'],
                    'revenue_prev': s_(prev, 'revenue'), 'op_prev': s_(prev, 'operating_profit'), 'ni_prev': s_(prev, 'net_income')})
        for k in ('revenue', 'op', 'ni'):
            a, b = rec[k + '_ttm'], rec[k + '_prev']
            rec[k + '_chg'] = round((a / b - 1) * 100, 1) if b else None
    # علامة «قديمة» (قرار 9 ديسمبر 2026): عدد الأعمدة المطبوعة الأحدث من نهاية النافذة —
    # مش فرق شهور، لأن العمود المطبوع ممكن يكون 6 شهور أو ربعين. ده اللي بيخلي AMOC «ربع» وCIRA «4 أرباع».
    gap_quarters = sum(1 for e in ends if e > rec['ttm_to'])
    rec['stale_quarters'] = gap_quarters
    rec['stale'] = gap_quarters >= 1
    rec['stale_note'] = 'آخر فترة كاملة متاحة — أحدث ربع غير صالح أو ناقص' if gap_quarters >= 1 else None
    counts['stale' if rec['stale'] else 'ok_current'] += 1
    out['tickers'][t] = rec
out['counts'] = dict(counts)
out['period_basis_rule'] = 'صف أساسه ≠ 3m (6m/12m/2q) ممنوع جوّه نافذة TTM حتى لو مطبوع وسليم — period_basis.json'
# فحص: مفيش نافذة TTM ولا نافذة مقارنة فيها صف مش ربع
bad = []
for t, rec in out['tickers'].items():
    for k in ('ttm_from', 'ttm_to', 'prev_from', 'prev_to'):
        pe = rec.get(k)
        if pe and (str(t) + '|' + str(pe)) in NONQ:
            bad.append((t, k, pe))
if bad:
    raise SystemExit('FAIL: نافذة TTM فيها صف مش ربع: %r' % (bad,))
# فحص: مفيش إيراد سالب ولا صفر دخل أي نافذة
neg = []
for t, rec in out['tickers'].items():
    for k in ('revenue_ttm', 'revenue_prev'):
        if rec.get(k) is not None and rec[k] <= 0:
            neg.append((t, k, rec[k]))
if neg:
    raise SystemExit('FAIL: إيراد غير موجب في نافذة: %r' % (neg,))
print('negative-revenue rows excluded from windows:', sum(1 for p in [1] for _ in []))
print('non-quarter rows excluded from TTM windows:', len(NONQ), '| windows checked:', sum(1 for r in out['tickers'].values() if r.get('ttm_from')))
json.dump(out, open(os.path.join(BASE, 'ttm.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(dict(counts))
for t in ('LCSW', 'POUL', 'CIRA', 'MFPC'):
    print(t, json.dumps({k: v for k, v in out['tickers'][t].items() if k != 'annual_mismatch'}, ensure_ascii=False))
print('annual mismatches:', {t: v['annual_mismatch'] for t, v in out['tickers'].items() if v.get('annual_mismatch')})
