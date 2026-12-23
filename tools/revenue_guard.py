# -*- coding: utf-8 -*-
"""حارس الإيراد: إيراد المصدر مقابل الإيراد المطبوع لنفس الفترة.
لو المصدر > 2 × المطبوع ⇒ ممنوع عرض إيراد المصدر، يتعرض المطبوع.
الأسهم اللي مفيش لها إيراد مطبوع موثق بتتسجل unverified — مش نضيفة."""
import csv, json, os
D = 'p/7720a1c09b6aea13dc735626'
CANON = '/downloads/quarterly_series_canonical-35879656.csv'
RATIO = 2.0

# إيرادات مطبوعة موثقة: (سهم، آخر فترة، الأرباع الداخلة في الفترة، المطبوع، المصدر)
PRINTED = [
    ('AMIA', '2026-09-30', ['2026-03-31', '2026-06-30', '2026-09-30'], 381.96,
     'بيان الشركة المطبوع 9 أشهر 2026 (إيراد 381.96) — مبرشر 2,089.74'),
    ('BONY', '2026-06-30', ['2026-03-31', '2026-06-30'], 605.28,
     'بيان نصف 2026 المطبوع — يطابق المصدر للقرش'),
    ('AMOC', '2026-06-30', ['2025-09-30', '2025-12-31', '2026-03-31', '2026-06-30'], 46958.76,
     'نصّا السنة المطبوعان (يوليو–ديسمبر 2025 + يناير–يونيو 2026)'),
]

rows = list(csv.DictReader(open(CANON, encoding='utf-8-sig')))
rev = {}
for r in rows:
    if (r['row_usable'] or '').strip() == 'yes' and r['revenue_m'] not in ('', None):
        rev[(r['ticker'], r['period_end'])] = float(r['revenue_m'])
tickers = sorted({r['ticker'] for r in rows})

fired, ok, unverified, errors = [], [], [], []
for tk, last, quarters, printed, note in PRINTED:
    have = [q for q in quarters if (tk, q) in rev]
    if len(have) != len(quarters):
        errors.append('%s %s: أرباع ناقصة %s' % (tk, last, [q for q in quarters if q not in rev]))
        continue
    src = round(sum(rev[(tk, q)] for q in quarters), 2)
    ratio = round(src / printed, 2) if printed else None
    rec = {'ticker': tk, 'period': last, 'quarters': quarters, 'source_revenue_m': src,
           'printed_revenue_m': printed, 'ratio': ratio, 'printed_source': note,
           'display': 'printed' if (ratio is not None and ratio > RATIO) else 'source'}
    (fired if rec['display'] == 'printed' else ok).append(rec)

checked = {p[0] for p in PRINTED}
unverified = [t for t in tickers if t not in checked]
assert len(fired) + len(ok) + len(errors) == len(PRINTED), (len(fired), len(ok), len(errors))
for rec in fired:
    assert rec['ratio'] > RATIO and rec['source_revenue_m'] > 2 * rec['printed_revenue_m']
for rec in ok:
    assert rec['ratio'] is None or rec['ratio'] <= RATIO
assert len(set(unverified)) == len(unverified) and not (set(unverified) & checked)
assert len(tickers) == 32, len(tickers)

out = {'ratio_limit': RATIO, 'rule': 'إيراد المصدر > ضعف المطبوع ⇒ اعرض المطبوع؛ مفيش مطبوع ⇒ «غير متاح» ويسجل unverified',
       'universe': len(tickers), 'checked': len(PRINTED), 'fired': fired, 'ok': ok,
       'unverified_tickers': unverified, 'errors': errors,
       'counts': {'fired': len(fired), 'ok': len(ok), 'unverified': len(unverified), 'errors': len(errors)}}
json.dump(out, open(os.path.join(D, 'revenue_guard.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print(json.dumps(out['counts'], ensure_ascii=False))
for r in fired: print('FIRE', r['ticker'], r['period'], r['source_revenue_m'], 'vs', r['printed_revenue_m'], r['ratio'])
for r in ok: print('ok  ', r['ticker'], r['source_revenue_m'], 'vs', r['printed_revenue_m'], r['ratio'])
for e in errors: print('ERR', e)
print('unverified:', len(unverified))
