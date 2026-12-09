"""حارس فترة العمود: نوع الفترة من الإفصاح نفسه، مقارن باسم العمود.

قاعدة 9 ديسمبر 2026: عمود اسمه «ربع» وجواه ٩ أشهر = العمود يتبطل، مش يتصحح.
الأدلة بتتسجل في column_period_check.json من الإفصاح، والحارس بيشتغل على الـ32.
"""
import json, os, collections
import sys as _sys
_Q0 = json.load(open(os.path.join(os.path.dirname(__file__), '..', 'p', '7720a1c09b6aea13dc735626', 'quarterly_all.json'), encoding='utf-8')) if 'json' in dir() else {}
if isinstance(_Q0, dict) and (_Q0.get('__meta__') or {}).get('canonical'):
    print('SUPERSEDED: السلسلة كانونية — الحارس ده اتنقل لمصدر البيانات')
    raise SystemExit(0)


BASE = os.path.join(os.path.dirname(__file__), '..', 'p', '7720a1c09b6aea13dc735626')
Q = json.load(open(os.path.join(BASE, 'quarterly_all.json'), encoding='utf-8'))
CHK = json.load(open(os.path.join(BASE, 'column_period_check.json'), encoding='utf-8'))

stats = collections.Counter()
log = []
for t, o in Q.items():
    periods = o.get('periods') or []
    bad = {}
    for ev in (CHK.get('checks') or {}).get(t, []):
        end = ev['period_end']
        if ev.get('actual_months') != ev.get('declared_months'):
            bad[end] = ev
    if not bad:
        continue
    for p in periods:
        if p['period_end'] in bad:
            ev = bad[p['period_end']]
            p['status'] = 'unavailable'
            p['column_kind'] = 'period_unknown'
            p['unavailable_reason'] = 'عمود المصدر فترة مختلفة عن اسمه: الاسم %s أشهر، والإفصاح %s منتهية %s' % (
                ev.get('declared_months'), ev.get('actual_months'), ev.get('actual_end'))
            for k, v in (p.get('key_items') or {}).items():
                if isinstance(v, dict) and v.get('value') is not None:
                    v['derived_value_rejected'] = v['value']
                    v['value'] = None
                    v['status'] = 'unavailable'
            stats['column_invalidated'] += 1
            log.append((t, p['period_end'], ev.get('declared_months'), ev.get('actual_months')))
    # أي ربع مشتق مرساته على عمود مبطول ⇒ يتبطل هو كمان
    bad_ends = set(bad)
    for p in periods:
        if p['period_end'] in bad_ends or p.get('status') not in ('derived', 'derived_partial'):
            continue
        a = ((p.get('derivation') or {}).get('anchors') or {}).get('revenue') or {}
        if a.get('cumulative_before_period') is not None and p['period_end'] > min(bad_ends):
            pass
    for p in periods:
        if p.get('status') in ('derived', 'derived_partial') and p['period_end'] > min(bad_ends):
            p['status'] = 'unavailable'
            p['unavailable_reason'] = 'مرساته على عمود مبطول (%s)' % min(bad_ends)
            for k, v in (p.get('key_items') or {}).items():
                if isinstance(v, dict) and v.get('value') is not None:
                    v['derived_value_rejected'] = v['value']
                    v['value'] = None
                    v['status'] = 'unavailable'
            stats['dependent_quarter_invalidated'] += 1
            log.append((t, p['period_end'], 'derived_after_invalid_column', min(bad_ends)))

json.dump(Q, open(os.path.join(BASE, 'quarterly_all.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(dict(stats))
for r in log:
    print(' ', r)
