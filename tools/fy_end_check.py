"""حد السنة المالية من السلسلة نفسها، مش من افتراض.

التراكمي بيكبر جوّه السنة وبيرجع لصفر عند بداية سنة جديدة ⇒ نقطة الرجوع = رأس السنة المالية.
التصنيف: inferred==12 → مؤكد من السلسلة · inferred!=12 → تعارض ومحتاج إفصاح · مفيش رجوع → غير متحقق.
"""
import json, os, collections

BASE = os.path.join(os.path.dirname(__file__), '..', 'p', '7720a1c09b6aea13dc735626')
Q = json.load(open(os.path.join(BASE, 'quarterly_all.json'), encoding='utf-8'))

def num(x):
    return x if isinstance(x, (int, float)) and not isinstance(x, bool) else None

out = {'at': '2026-12-09', 'rule': 'نقطة هبوط التراكمي = رأس السنة المالية. مفيش هبوط ⇒ التراكمي مش على سنة مالية.', 'tickers': {}}
counts = collections.Counter()
for t, o in Q.items():
    pts = []
    for p in o.get('periods') or []:
        if p.get('months') != 3:
            continue
        a = ((p.get('derivation') or {}).get('anchors') or {}).get('revenue') or {}
        ct = num(a.get('cumulative_to_period'))
        if ct is not None:
            pts.append((p['period_end'], ct))
    pts.sort()
    resets = []
    for i in range(1, len(pts)):
        if pts[i][1] < pts[i - 1][1]:
            resets.append({'after': pts[i - 1][0], 'at': pts[i][0]})
    inferred = None
    if resets:
        inferred = int(resets[-1]['after'][5:7])   # شهر آخر عمود قبل الرجوع
    stored = o.get('fiscal_year_end_month')
    src = str(o.get('fiscal_year_end_source') or '')
    # الفجوة ربعية، فالشهر مش دقيق: بنقبل أي شهر داخل (آخر عمود قبل الرجوع .. أول عمود بعده)
    ok = None
    if resets:
        m1 = int(resets[-1]['after'][5:7]); m2 = int(resets[-1]['at'][5:7])
        span = [(m1 - 1 + k) % 12 + 1 for k in range(((m2 - m1) % 12) + 1)]
        ok = stored in span
    if not pts:
        cls = 'no_cumulative_series'
    elif not resets:
        cls = 'no_reset_found'
    elif ok:
        cls = 'confirmed_from_series'
    else:
        cls = 'conflict_series_vs_stored'
    counts[cls] += 1
    strength = None
    if resets:
        strength = 'exact' if stored == int(resets[-1]['after'][5:7]) else ('within_interval' if ok else 'contradicted')
    out['tickers'][t] = {'strength': strength, 'inferred_fy_end_month': inferred, 'stored_fy_end_month': stored,
                         'stored_source': src, 'class': cls, 'resets': resets[-3:],
                         'resets_count': len(resets)}
out['counts'] = dict(counts)
out['strength'] = dict(collections.Counter(v['strength'] for v in out['tickers'].values()))
json.dump(out, open(os.path.join(BASE, 'fy_end_check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(dict(counts), 'total', len(out['tickers']))
print('strength:', out['strength'])
print('within_interval:', [t for t, v in out['tickers'].items() if v['strength'] == 'within_interval'])
for t, v in out['tickers'].items():
    if v['class'] != 'confirmed_from_series':
        print(' ', t, v['class'], 'inferred', v['inferred_fy_end_month'], 'stored', v['stored_fy_end_month'], 'resets', v['resets_count'], v['resets'][-1:] )
