# -*- coding: utf-8 -*-
"""فحص السنة ≥ مجموع الفترات الأقصر (قرار 9 ديسمبر 2026).
أي صف سنوي (12 شهر) لازم يكون أكبر من أو يساوي مجموع الأرباع المتاحة في نفس السنة
وأكبر من أكبر تراكم أقل من سنة في نفس السنة. الصف اللي بيفشل ميتعرضش خالص ⇒ «سلسلة غير صالحة».
الفحص على الـ32، والإيراد وصافي الربح كل واحد لوحده."""
import json, os
from datetime import date

BASE = 'p/7720a1c09b6aea13dc735626'
Q = json.load(open(os.path.join(BASE, 'quarterly_all.json'), encoding='utf-8'))
FIELDS = ['revenue', 'net_income']
TOL = 0.05


def val(p, k):
    v = ((p.get('key_items') or {}).get(k) or {}).get('value')
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def months_between(a, b):
    return (b.year - a.year) * 12 + (b.month - a.month)


fails, checked, no_data = [], 0, []
for tk in sorted(k for k in Q if k != '__meta__'):
    o = Q[tk]
    ps = [p for p in (o.get('periods') or []) if p.get('period_end')]
    for p in ps:
        # الكانوني بيسجّل months=3 على كل صف، فالسنة الكاملة بتتعرف من period_basis مش من months.
        # (قرار 10 ديسمبر: الحارس ده كان بيرجع checked=0 على كل نسخة من v4 — فحص بيدور على حقل مش موجود.)
        _annual = (p.get('months') == 12) or ((p.get('period_basis') or '') == 'full_year')
        if not _annual:
            continue
        end = date.fromisoformat(p['period_end'])
        start = date(end.year - 1, end.month + 1, 1) if end.month < 12 else date(end.year - 1, 1, 1)
        if end.month < 12:
            start = date(end.year - 1, end.month + 1, 1)
        else:
            start = date(end.year, 1, 1)
        shorter = [x for x in ps if x.get('months') in (3, 6, 9) and x.get('row_usable', True)
                   and start <= date.fromisoformat(x['period_end']) <= end]
        for f in FIELDS:
            a = val(p, f)
            if a is None:
                no_data.append((tk, p['period_end'], f))
                continue
            vals = [val(x, f) for x in shorter]
            vals = [v for v in vals if v is not None]
            if not vals:
                continue
            checked += 1
            s = round(sum(vals), 2)
            mx = round(max(vals), 2)
            if a + TOL < s or a + TOL < mx:
                fails.append({'ticker': tk, 'period_end': p['period_end'], 'field': f,
                              'annual': a, 'sum_shorter': s, 'max_shorter': mx,
                              'n_shorter': len(vals),
                              'gap_vs_sum': round(a - s, 2)})

out = {'rule': 'سنة (12 شهر) لازم ≥ مجموع الأرباع المتاحة في نفس السنة و≥ أكبر تراكم أقل من سنة؛ الفاشل ميتعرضش ⇒ «سلسلة غير صالحة»',
       'tolerance_m': TOL, 'cells_checked': checked, 'failed': fails,
       'counts': {'checked': checked, 'failed': len(fails),
                  'tickers_failed': len(sorted({f['ticker'] for f in fails})),
                  'no_annual_value': len(no_data)}}
json.dump(out, open(os.path.join(BASE, 'annual_check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(json.dumps(out['counts'], ensure_ascii=False))
for f in fails:
    print('FAIL %-6s %s %-10s سنوي %10.2f < مجموع %10.2f (أكبر فترة أقصر %10.2f)' %
          (f['ticker'], f['period_end'], f['field'], f['annual'], f['sum_shorter'], f['max_shorter']))
