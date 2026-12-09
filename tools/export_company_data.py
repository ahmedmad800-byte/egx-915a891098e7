#!/usr/bin/env python3
"""تصدير بيانات الشركات المنشورة فقط — بدون أي بيانات محفظة أو حسابات.

الملف ده هو اللي المعادلات بتقراه: أرقام الشركات لكل سهم وربع/سنة.
مفيش أسعار شراء، ولا كميات، ولا تكلفة، ولا معرف حساب.
"""
import json, csv, os

BASE = os.path.join(os.path.dirname(__file__), '..', 'p', '7720a1c09b6aea13dc735626')
OUT = '/downloads/egx_company_data.csv'
Q = json.load(open(os.path.join(BASE, 'quarterly_all.json'), encoding='utf-8'))
SS = json.load(open(os.path.join(BASE, 'series_status.json'), encoding='utf-8'))
DEP = {}
DEPCSV = '/downloads/dep_annual_complete-d3a8235a.csv'
if os.path.exists(DEPCSV):
    for r in csv.DictReader(open(DEPCSV, encoding='utf-8')):
        DEP[(r['ticker'], r['year'])] = r

def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return ''

rows = []
for tk in sorted(Q):
    o = Q[tk]
    st = (SS['tickers'].get(tk) or {}).get('status', '')
    for p in (o.get('periods') or []):
        ki = p.get('key_items') or {}
        def v(k):
            return num((ki.get(k) or {}).get('value'))
        src = ','.join(sorted({(ki.get(k) or {}).get('source') for k in ki if (ki.get(k) or {}).get('source')})) or 'mubasher_inherited'
        d = DEP.get((tk, p['period_end'][:4]), {}) if p.get('months') == 3 else {}
        rows.append({
            'ticker': tk,
            'period_end': p['period_end'],
            'months': p.get('months', ''),
            'fiscal_year': p.get('fiscal_year', ''),
            'revenue': v('revenue'),
            'gross_profit_mubasher': v('gross_profit'),
            'operating_profit': v('operating_profit'),
            'net_income_owners': v('net_income'),
            'eps': v('eps'),
            'annual_depreciation': num(d.get('depreciation_magnitude_m')) if d else '',
            'annual_mubasher_gross': num(d.get('gross_profit_m')) if d else '',
            'row_source': src,
            'series_status': st,
            'period_status': p.get('status', ''),
        })
cols = ['ticker', 'period_end', 'months', 'fiscal_year', 'revenue', 'gross_profit_mubasher',
        'operating_profit', 'net_income_owners', 'eps', 'annual_depreciation', 'annual_mubasher_gross',
        'row_source', 'series_status', 'period_status']
with open(OUT, 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=cols)
    w.writeheader()
    w.writerows(rows)
print('rows', len(rows), 'tickers', len({r['ticker'] for r in rows}), '->', OUT)
