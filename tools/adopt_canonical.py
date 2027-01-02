"""اعتماد السلسلة الكانونية: نسخة واحدة من وكيل البيانات، بهاش بيتحقق.

قاعدة 9 ديسمبر 2026: السلسلة نسخة واحدة. التطبيق يقرأ الكانوني، وسلسلته القديمة تتشال.
الصف غير الصالح (row_usable=no) ميدخلش أي حساب، والسهم نفسه يفضل شغال بصفوفه السليمة.
"""
import csv, hashlib, json, os, sys, collections, datetime

BASE = os.path.join(os.path.dirname(__file__), '..', 'p', '7720a1c09b6aea13dc735626')
SRC = '/downloads/quarterly_series_canonical_v29-e87b27d0-b52aaa93.csv'
EXPECTED = 'e87b27d0359744c5'

def sha(path):
    # الملف يتقفل قبل الهاش: هاش على ملف لسه بيتكتب بيطلع صح وهو غلط
    with open(path, 'rb') as f:
        h = hashlib.sha256()
        for chunk in iter(lambda: f.read(1 << 16), b''):
            h.update(chunk)
    return h.hexdigest()

h = sha(SRC)
if not h.startswith(EXPECTED):
    raise SystemExit('فشل: هاش الكانوني مش مطابق. متوقع %s وطلع %s' % (EXPECTED, h[:16]))

old = json.load(open(os.path.join(BASE, 'quarterly_all.json'), encoding='utf-8'))
meta = {t: {k: o.get(k) for k in ('fiscal_year_end_month', 'fiscal_year_end_source', 'source', 'annual_override')} for t, o in old.items()}

rows = list(csv.DictReader(open(SRC, encoding='utf-8')))
num = lambda x: (float(x) if x not in (None, '', 'None') else None)
out = {'__meta__': {'canonical': True, 'sha256': h, 'rows': len(rows), 'at': datetime.date.today().isoformat(),
                    'source_file': os.path.basename(SRC),
                    'rule': 'الصف row_usable=no ميدخلش أي حساب؛ السهم يفضل شغال بصفوفه السليمة.'}}
for r in rows:
    t = r['ticker']
    o = out.setdefault(t, dict(meta.get(t) or {}, ticker=t, periods=[]))
    ki = {}
    # v8: gross_profit_m بقى المطبوع، والمجمل اللي فيه الإهلاك اتنقل لعموده. الاتنين بيتخزنا باسمهم.
    for col, key in (('revenue_m', 'revenue'), ('gross_profit_m', 'gross_profit'),
                     ('gross_profit_before_depreciation_m', 'gross_profit_before_depreciation'),
                     ('operating_profit_m', 'operating_profit'), ('net_income_m', 'net_income'), ('net_income_total_m', 'net_income_total'), ('eps', 'eps')):
        v = num(r.get(col))
        if v is not None:
            # مصدر الصف: إفصاح لو مطبوع ومعاه ملف، وإلا كانوني (مشتق عند وكيل البيانات)
            _src = 'disclosure' if (r.get('status_mubasher') == 'reported' and (r.get('disclosure_pdf') or '').strip()) else 'canonical'
            ki[key] = {'value': v, 'source': _src}
    _cu, _cb = num(r.get('revenue_cumulative_to')), num(r.get('revenue_cumulative_before'))
    if 'revenue' in ki and (_cu is not None or _cb is not None):
        ki['revenue']['cumulative_to_period'] = _cu
        ki['revenue']['cumulative_before_period'] = _cb
    o['periods'].append({
        'period_end': r['period_end'], 'months': 3,
        'quarter_label_mubasher': r.get('quarter_label_mubasher'),
        # رقم الربع محسوب من period_end على السنة المالية الصح — هو اللي التطبيق يبني عليه، مش التسمية
        'quarter_number': (int(float(r['quarter_number'])) if (r.get('quarter_number') or '').strip() not in ('', 'None') else None),
        'date_basis': (r.get('date_basis') or '').strip() or None,
        'feed_period_end': (r.get('feed_period_end') or '').strip() or None,
        'status': r.get('status_mubasher') or 'reported',
        'column_kind': 'three_months' if (r.get('status_mubasher') == 'reported') else 'cumulative',
        'row_usable': (r.get('row_usable') or '').strip().lower() == 'yes',
        'row_state': (r.get('row_state') or '').strip() or None,
        'period_basis': (r.get('period_basis') or '').strip() or None,
        'period_source': (r.get('period_source') or '').strip() or None,
        # v11: مصدر الرقم — feed (متحققش من بيان مطبوع) · original (البيان وقتها) · comparative (عمود المقارنة في بيان لاحق)
        'figure_source': (r.get('figure_source') or '').strip() or None,
        'gross_basis': (r.get('gross_basis') or '').strip() or None,
        'operating_profit_basis': (r.get('operating_profit_basis') or '').strip() or None,
        # v16: هل EPS الربع مطبوع ولا مستخرج بالطرح — الصف بيعرف، والشاشة بتسأله (12 صف as_printed دلوقتي)
        'eps_basis': (r.get('eps_basis') or '').strip() or None,
        # v18: الإطار المحاسبي EAS / IFRS / unknown — أي مجموع أو نمو بيقطع إطارين مش رقم
        'reporting_framework': (r.get('reporting_framework') or '').strip() or None,
        # v20: عملة القوائم ووحدة EPS — VLMRA بيطبع بالدولار وEPS بالسنتات، والافتراضي جنيه خطر
        'reporting_currency': (r.get('reporting_currency') or '').strip() or None,
        'eps_unit': (r.get('eps_unit') or '').strip() or None,
        # v23: البسط اللي البيان قسمه فعلًا (بعد خصم حصة العاملين/المجلس) — غير net_income_m
        'eps_numerator_net': num(r.get('eps_numerator_net')),
        'eps_numerator_basis': (r.get('eps_numerator_basis') or '').strip() or None,
        'eps_numerator_rule': r.get('eps_numerator_rule') or None,
        'count_treasury_basis': (r.get('count_treasury_basis') or '').strip() or None,
        # v24: نوع الصف (ربع/نصف/تسعة أشهر) وعلم النافذة — اللي بيقول ليه الربع مش قابل للبناء
        'period_type': (r.get('period_type') or '').strip() or None,
        'window_flag': (r.get('window_flag') or '').strip() or None,
        # v26: نطاق البسط — منسوب للوالدة / إجمالي / مش معروف
        'eps_numerator_scope': (r.get('eps_numerator_scope') or '').strip() or None,
        'departs_from_printed': (r.get('departs_from_printed') or '').strip() or None,
        'cumulative_scope_break': (r.get('cumulative_scope_break') or '').strip() or None,
        'row_note': r.get('row_note') or None,
        'revenue_cumulative_to': num(r.get('revenue_cumulative_to')),
        'revenue_cumulative_before': num(r.get('revenue_cumulative_before')),
        'depreciation_m': num(r.get('depreciation_m')),
        'disclosure_pdf': r.get('disclosure_pdf') or None,
        'key_items': ki,
    })
for t, o in out.items():
    if t == '__meta__':
        continue
    o['periods'].sort(key=lambda p: p['period_end'])
    o['canonical_rows'] = len(o['periods'])
    o['canonical_unusable'] = sum(1 for p in o['periods'] if not p['row_usable'])

legacy = os.path.join(BASE, 'quarterly_all_legacy.json')
if not os.path.exists(legacy):
    json.dump(old, open(legacy, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
# قرار 2/1/2027: تصحيحات موثقة على السلسلة تعيش في canonical_overrides.json وبتتطبق بعد
# إعادة بناء الصفوف — الـoverride بيتشال من نفسه لو الـCSV بقى يحمل القيمة الصح.
try:
    import canonical_overrides
    canonical_overrides.apply(out, BASE, log=print)
except ImportError:
    pass
json.dump(out, open(os.path.join(BASE, 'quarterly_all.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
c = collections.Counter()
for t, o in out.items():
    if t != '__meta__':
        c['rows'] += len(o['periods']); c['unusable'] += o['canonical_unusable']
print('adopted canonical', h[:16], dict(c), 'tickers', len(out) - 1)
