#!/usr/bin/env python3
"""خريطة مصدر لكل ربع في التطبيق (1,235 صف).

القيم:
  disclosure_direct   — الصف نفسه بيقول مصدره إفصاح (حقل source على البنود) — دليل
  disclosure_rebuilt  — الصف اتبنى من الإفصاح في شغل موثّق (ORAS · ORWE 2025 · AMIA 2025Q3) — استنتاج
  inherited           — المصدر الوحيد المعروف هو التقاط السهم من مبرشر، مش إثبات على الصف نفسه
  unset               — مفيش أي مصدر

قاعدة 9 ديسمبر 2026: صف بلا مصدر مرفوض. و«موروث» مش إثبات — بيتعرض كذا ويتحسن لما يتقرأ على الصف.
"""
import json, os

BASE = os.path.join(os.path.dirname(__file__), '..', 'p', '7720a1c09b6aea13dc735626')
Q = json.load(open(os.path.join(BASE, 'quarterly_all.json'), encoding='utf-8'))
REBUILT = {'ORAS': None, 'ORWE': {'2025-03-31', '2025-06-30', '2025-09-30', '2025-12-31'},
           'AMIA': {'2025-09-30'}}

out = {'at': '2026-12-09', 'rows': {}, 'counts': {}}
for t, o in Q.items():
    site = (o.get('source') or {}).get('site')
    for p in (o.get('periods') or []):
        ki = p.get('key_items') or {}
        explicit = {k: v.get('source') for k, v in ki.items() if isinstance(v, dict) and v.get('source')}
        end = p['period_end']
        if explicit:
            src = 'disclosure_direct' if all(v == 'disclosure' for v in explicit.values()) else '+'.join(sorted(set(explicit.values())))
        elif t in REBUILT and (REBUILT[t] is None or end in REBUILT[t]):
            src = 'disclosure_rebuilt'
        elif site:
            src = 'inherited'
        else:
            src = 'unset'
        out['rows'].setdefault(t, {})[end] = src

from collections import Counter
c = Counter(s for t in out['rows'].values() for s in t.values())
out['counts'] = dict(c)
out['counts_note'] = 'تلات قيم منفصلة: disclosure_direct دليل · disclosure_rebuilt استنتاج · inherited موروث. ممنوع جمعهم في رقم واحد.'
out['disclosure_total'] = c.get('disclosure_direct', 0) + c.get('disclosure_rebuilt', 0)
json.dump(out, open(os.path.join(BASE, 'source_map.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(c)

def validate(rows):
    """الحارس: أي صف مصدره unset مرفوض. الموروث مسموح للعرض بس، مش للتحقق."""
    bad = [k for k, v in rows.items() if v == 'unset']
    return bad

if __name__ == '__main__':
    bad = validate({f'{t}:{e}': s for t, m in out['rows'].items() for e, s in m.items()})
    print('rejected rows (unset):', len(bad))
