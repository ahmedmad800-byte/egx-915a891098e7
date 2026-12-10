"""حارس: صف مشتق والمسافة بينه وبين الصف اللي قبله ≠ 3 شهور ⇒ غير صالح.

مبرشر بيطرح تراكمين على مدى نص سنة ويحطهم في خانة ربع (7 صفوف في الدفعة دي).
الحارس ده بيمسك النوع ده من غير ما نفتح إفصاح.
"""
import json, os, collections
BASE = os.path.join(os.path.dirname(__file__), '..', 'p', '7720a1c09b6aea13dc735626')
Q = json.load(open(os.path.join(BASE, 'quarterly_all.json'), encoding='utf-8'))
if (Q.get('__meta__') or {}).get('canonical'):
    print('السلسلة كانونية — الحارس بيشتغل عند المصدر، والسكربت ده للفحص فقط')
stats = collections.Counter(); log = []
for t, o in Q.items():
    if str(t).startswith('__'):
        continue
    ps = sorted([p for p in (o.get('periods') or []) if p.get('months') == 3], key=lambda p: p['period_end'])
    for i in range(1, len(ps)):
        p, q = ps[i], ps[i - 1]
        if p.get('status') not in ('derived', 'derived_partial'):
            continue
        d = (int(p['period_end'][:4]) - int(q['period_end'][:4])) * 12 + (int(p['period_end'][5:7]) - int(q['period_end'][5:7]))
        if d != 3:
            log.append((t, p['period_end'], q['period_end'], d))
            stats['non_quarter_derived'] += 1
print(dict(stats))
for r in log:
    print(' ', r)
json.dump({'at': '2026-12-09', 'rule': 'صف مشتق بمسافة غير 3 شهور = اشتقاق على مدى غير ربعي ⇒ غير صالح',
           'found': len(log), 'rows': log}, open(os.path.join(BASE, 'nonquarter_derived.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
