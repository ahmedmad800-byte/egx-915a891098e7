"""طابور الإفصاح من السلسلة الكانونية: الصفوف row_usable=no والأسهم اللي TTM مش متاح لها."""
import json, os, collections
BASE = os.path.join(os.path.dirname(__file__), '..', 'p', '7720a1c09b6aea13dc735626')
Q = json.load(open(os.path.join(BASE, 'quarterly_all.json'), encoding='utf-8'))
T = json.load(open(os.path.join(BASE, 'ttm.json'), encoding='utf-8'))['tickers']
req = []
for t, o in Q.items():
    if str(t).startswith('__'):
        continue
    for p in o.get('periods') or []:
        if p.get('row_usable') is False:
            req.append({'ticker': t, 'period_end': p['period_end'], 'kind': 'row_unusable',
                        'reason_class': 'row_unusable: ' + (p.get('row_note') or 'غير صالح'),
                        'ask': 'الرقم الصحيح للربع من الإفصاح المنشور، وطول الفترة الفعلي',
                        'priority': 0})
for t, v in T.items():
    if v['state'] != 'ok':
        req.append({'ticker': t, 'kind': 'ttm_unavailable', 'reason_class': v['state'] + ': ' + (v.get('missing_note') or v.get('why') or ''),
                    'ask': 'الأرباع الناقصة أو غير الصالحة عشان TTM يتحسب على نافذة 12 شهر سليمة',
                    'priority': 1})
req.sort(key=lambda r: (r['priority'], r['ticker'], str(r.get('period_end') or '')))
out = {'at': '2026-12-09', 'count': len(req),
       'source': 'quarterly_series_canonical sha256 ' + str((Q.get('__meta__') or {}).get('sha256', ''))[:16],
       'rule': 'الصف غير الصالح ميدخلش أي حساب؛ والسهم يفضل شغال بصفوفه السليمة.',
       'requests': req}
json.dump(out, open(os.path.join(BASE, 'disclosure_requests.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
c = collections.Counter(r['reason_class'].split(':')[0] for r in req)
print('queue', len(req), dict(c))
