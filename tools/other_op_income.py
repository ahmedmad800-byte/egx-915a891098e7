#!/usr/bin/env python3
"""يحدّث other_op_income.json (window.OOI) من الكانوني.

ليه: الملف ده كان مبني على صفوف Mubasher، وفيه `op` و`rev` قديمين. BONY كان شايل 293.63
والقائمة المطبوعة بتقول 317.12، والاتنين كانوا بيظهروا على نفس الشاشة. المطبوعة أولى.

القاعدة:
1) `op` و`rev` بيتاخدوا من الكانوني (quarterly_all.json) لنفس `period_end`، بشرط `row_usable`.
2) `value` (بند الإيرادات التشغيلية الأخرى) مش في الكانوني — بيفضل زي ما هو من الفيد،
   وبيتعلم `value_unverified = true` عشان الشاشة تقول مصدره.
3) `pct` بيتحسب من `value / |op|` بالرقم الجديد.
4) أي صف مالوش مقابل صالح في الكانوني: يتعلم `canonical_row = null` والسبب، وميتشالش.

  python3 tools/other_op_income.py --check
  python3 tools/other_op_income.py --write
"""
import json, os, sys

BASE = os.path.join(os.path.dirname(__file__), '..', 'p', '7720a1c09b6aea13dc735626')
Q = json.load(open(os.path.join(BASE, 'quarterly_all.json'), encoding='utf-8'))
PATH = os.path.join(BASE, 'other_op_income.json')
DOC = json.load(open(PATH, encoding='utf-8'))
ROWS = {t: {p['period_end']: p for p in (o.get('periods') or [])}
        for t, o in Q.items() if t != '__meta__'}

diffs = []
for tk, rec in (DOC.get('s') or {}).items():
    pe = rec.get('period_end')
    row = (ROWS.get(tk) or {}).get(pe)
    old_op, old_rev = rec.get('op'), rec.get('rev')
    if not row:
        rec['canonical_row'] = None
        rec['canonical_note'] = 'الصف مش موجود في الكانوني — الأرقام من الفيد'
        continue
    ki = row.get('key_items') or {}
    ok = bool(row.get('row_usable')) and (ki.get('operating_profit') or {}).get('value') is not None
    if not ok:
        rec['canonical_row'] = None
        rec['canonical_note'] = 'الصف في الكانوني مش صالح للاستخدام (%s) — الأرقام من الفيد' % (row.get('row_state') or 'بدون حالة')
        continue
    new_op = ki['operating_profit']['value']
    new_rev = (ki.get('revenue') or {}).get('value')
    if old_op != new_op:
        diffs.append((tk, 'op', old_op, new_op))
        rec['op'] = new_op
    if old_rev != new_rev:
        diffs.append((tk, 'rev', old_rev, new_rev))
        rec['rev'] = new_rev
    if rec.get('value') is not None and new_op:
        rec['pct'] = round(rec['value'] / abs(new_op) * 100, 1)
    rec['canonical_row'] = 'quarterly_all:%s' % pe
    rec['value_unverified'] = True
    rec['source'] = 'op/rev من الكانوني (مطبوع) · بند الإيرادات التشغيلية الأخرى من الفيد'

print('أسهم:', len(DOC.get('s') or {}), '| حقول مختلفة:', len(diffs))
for d in diffs:
    print('   %-6s %-4s قديم %-10s جديد %s' % d)
if '--write' in sys.argv:
    json.dump(DOC, open(PATH, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('اتكتب other_op_income.json')
