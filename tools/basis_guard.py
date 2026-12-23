# -*- coding: utf-8 -*-
"""حارس الأساس: أي صف period_basis بتاعه six_months / nine_months / full_year لازم row_usable = no.
غير كده رقم فترة أطول هيتجمّع في مجموع أرباع (زي MILS وBONY وLCSW)."""
import csv, json, os, collections

CSV = '/downloads/quarterly_series_canonical_v20-643d3d68.csv'
BASE = 'p/7720a1c09b6aea13dc735626'
rows = list(csv.DictReader(open(CSV, encoding='utf-8-sig')))
bad = [r for r in rows if (r.get('period_basis') or '') in ('six_months', 'nine_months', 'full_year')
       and (r.get('row_usable') or '') == 'yes']
counts = collections.Counter((r['ticker'], r['period_basis']) for r in bad)
out = {'rule': 'period_basis ∈ {six_months, nine_months, full_year} ⇒ row_usable = no',
       'violations': [{'ticker': r['ticker'], 'period_end': r['period_end'],
                       'period_basis': r['period_basis'], 'row_state': r.get('row_state'),
                       'revenue_m': r['revenue_m'], 'net_income_m': r['net_income_m']} for r in bad],
       'counts': {'violations': len(bad), 'tickers': len({r['ticker'] for r in bad})},
       'by_ticker_basis': {'%s|%s' % k: v for k, v in sorted(counts.items())}}
json.dump(out, open(os.path.join(BASE, 'basis_guard.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(json.dumps(out['counts'], ensure_ascii=False))
for v in out['violations']:
    print('  %-6s %s %-12s %s' % (v['ticker'], v['period_end'], v['period_basis'], v['row_state']))
