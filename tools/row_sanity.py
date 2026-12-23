"""حارس تماسك الصف: صافي أعلى من الإيراد بمرات، أو إيراد أقل 90% من الربع اللي قبله، مع عمود اسمه 3 شهور.

قاعدة 9 ديسمبر 2026: الرقم المتعارض مع نفسه ميتبنيش عليه TTM — يتوسم ويتشال.
"""
import json, os, collections
import sys as _sys
_Q0 = json.load(open(os.path.join(os.path.dirname(__file__), '..', 'p', '7720a1c09b6aea13dc735626', 'quarterly_all.json'), encoding='utf-8')) if 'json' in dir() else {}
if isinstance(_Q0, dict) and (_Q0.get('__meta__') or {}).get('canonical'):
    print('SUPERSEDED: السلسلة كانونية — الحارس ده اتنقل لمصدر البيانات')
    raise SystemExit(0)


BASE = os.path.join(os.path.dirname(__file__), '..', 'p', '7720a1c09b6aea13dc735626')
Q = json.load(open(os.path.join(BASE, 'quarterly_all.json'), encoding='utf-8'))

def num(x):
    return x if isinstance(x, (int, float)) and not isinstance(x, bool) else None

stats = collections.Counter()
log = []
for t, o in Q.items():
    ps = sorted([p for p in (o.get('periods') or []) if p.get('months') == 3], key=lambda p: p['period_end'])
    for i, p in enumerate(ps):
        if p.get('status') not in ('reported', 'derived'):
            continue
        g = lambda k: num(((p.get('key_items') or {}).get(k) or {}).get('value'))
        rev, op, ni = g('revenue'), g('operating_profit'), g('net_income')
        if rev is None or rev <= 0:
            continue
        prev_rev = None
        for q in reversed(ps[:i]):
            prev_rev = num(((q.get('key_items') or {}).get('revenue') or {}).get('value'))
            if prev_rev:
                break
        why = []
        if ni is not None and ni > rev * 2:
            why.append('صافي %.2f أعلى من الإيراد %.2f بأكتر من الضعف' % (ni, rev))
        if prev_rev and rev < prev_rev * 0.1:
            why.append('إيراد %.2f أقل من 10%% من الربع اللي قبله (%.2f)' % (rev, prev_rev))
        if not why:
            continue
        p['status'] = 'unavailable'
        p['unavailable_reason'] = 'الصف متعارض مع نفسه: ' + ' · '.join(why)
        p['sanity_rejected'] = {'revenue': rev, 'operating_profit': op, 'net_income': ni}
        for k, v in (p.get('key_items') or {}).items():
            if isinstance(v, dict) and v.get('value') is not None:
                v['derived_value_rejected'] = v['value']
                v['value'] = None
                v['status'] = 'unavailable'
        stats['row_rejected'] += 1
        log.append((t, p['period_end'], ' · '.join(why)))
json.dump(Q, open(os.path.join(BASE, 'quarterly_all.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(dict(stats))
for r in log:
    print(' ', r)
