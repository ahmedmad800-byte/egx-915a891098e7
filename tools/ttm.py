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

def num(x):
    return x if isinstance(x, (int, float)) and not isinstance(x, bool) else None

def qval(p, k):
    v = ((p.get('key_items') or {}).get(k) or {}).get('value')
    return num(v)

out = {'at': '2026-12-09', 'rule': 'TTM = آخر 4 أرباع مقابل الـ4 اللي قبلهم. الربع معلومة مش إشارة.', 'tickers': {}}
counts = collections.Counter()
for t, o in Q.items():
    ps = sorted([p for p in (o.get('periods') or []) if p.get('months') == 3], key=lambda p: p['period_end'])
    if any(p.get('row_usable') is False for p in ps):
        pass
    ends = [p['period_end'] for p in ps]
    dup = len(ends) != len(set(ends))
    # تداخل: فترتين بينهم أقل من 3 شهور
    overlap = False
    for i in range(1, len(ps)):
        d1 = ps[i - 1]['period_end']; d2 = ps[i]['period_end']
        try:
            m = (int(d2[:4]) - int(d1[:4])) * 12 + (int(d2[5:7]) - int(d1[5:7]))
        except ValueError:
            continue
        if m < 3:
            overlap = True
    last8 = ps[-8:]
    unusable = [p['period_end'] for p in last8 if p.get('row_usable') is False]
    rec = {'periods': len(ps), 'last': ends[-1] if ends else None, 'duplicate_periods': dup, 'overlapping': overlap}
    # لازم الأرباع التمانية تكون متتالية فعلًا: أي فجوة أكبر من 3 شهور = ربع ناقص
    gap = False
    for i in range(1, len(last8)):
        d1 = last8[i - 1]['period_end']; d2 = last8[i]['period_end']
        mm = (int(d2[:4]) - int(d1[:4])) * 12 + (int(d2[5:7]) - int(d1[5:7]))
        if mm != 3:
            gap = True
    complete = len(last8) == 8 and not gap and all(qval(p, 'net_income') is not None and qval(p, 'operating_profit') is not None for p in last8)
    rec['gap_in_last8'] = gap
    rec['unusable_rows'] = unusable
    if overlap:
        rec['state'] = 'unavailable_overlap'
    elif unusable:
        rec['state'] = 'unavailable_unusable_rows'
        rec['missing_note'] = 'صفوف row_usable=no جوه النافذة: ' + ', '.join(unusable)
    elif not complete:
        rec['state'] = 'unavailable_missing_quarters'
        rec['missing_note'] = 'أرباع مش متتالية أو ناقصة في آخر 8 — TTM مش قابل للحساب' if gap or len(last8) < 8 else 'بند ناقص في أحد الأرباع'
    else:
        cur, prev = last8[-4:], last8[:4]
        s = lambda lst, k: round(sum(qval(p, k) for p in lst), 2)
        rec.update({'state': 'ok', 'ttm_from': cur[0]['period_end'], 'ttm_to': cur[-1]['period_end'],
                    'prev_from': prev[0]['period_end'], 'prev_to': prev[-1]['period_end'],
                    'revenue_ttm': s(cur, 'revenue'), 'revenue_prev': s(prev, 'revenue'),
                    'op_ttm': s(cur, 'operating_profit'), 'op_prev': s(prev, 'operating_profit'),
                    'ni_ttm': s(cur, 'net_income'), 'ni_prev': s(prev, 'net_income')})
        for k in ('revenue', 'op', 'ni'):
            a, b = rec[k + '_ttm'], rec[k + '_prev']
            rec[k + '_chg'] = round((a / b - 1) * 100, 1) if b else None
        # فحص مضاد: مجموع الأرباع مقابل السنوي المطبوع
        mism = []
        for fy in (G.get('published_annual', {}).get(t) or []):
            for k2, printed in (fy.get('items') or {}).items():
                kk = {'revenue': 'revenue', 'gross_profit': None, 'net_income': 'ni'}.get(k2)
                if not kk:
                    continue
                tot = round(sum(qval(p, 'net_income' if kk == 'ni' else kk) or 0 for p in ps if fy['from'] <= p['period_end'] <= fy['to']), 2)
                if abs(tot - printed) > 0.1:
                    mism.append({'fy': fy['label'], 'item': k2, 'sum': tot, 'printed': printed, 'diff': round(tot - printed, 2)})
        rec['annual_mismatch'] = mism
    counts[rec['state']] += 1
    out['tickers'][t] = rec
out['counts'] = dict(counts)
json.dump(out, open(os.path.join(BASE, 'ttm.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(dict(counts))
for t in ('LCSW', 'POUL', 'CIRA', 'MFPC'):
    print(t, json.dumps({k: v for k, v in out['tickers'][t].items() if k != 'annual_mismatch'}, ensure_ascii=False))
print('annual mismatches:', {t: v['annual_mismatch'] for t, v in out['tickers'].items() if v.get('annual_mismatch')})
