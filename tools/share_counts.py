# -*- coding: utf-8 -*-
"""سجل عدد الأسهم: العدد اللي بيتبني عليه EPS، ومصدره، وفحص التعارض.

قرار 10 ديسمبر 2026:
1. العدد الموثوق اللي التطبيق بيطبع بيه القيمة السوقية: cap ÷ close من market.json.
2. لو مفيش، العدد المطبوع من البيان (السجل تحت).
3. لو الاتنين موجودين وبيختلفوا أكتر من 1% ⇒ **توقف وبلّغ**، ممنوع نختار واحد ونكمل.
4. لكل سهم: EPS المطبوع في الملاحظة بيقسم إيه — صافي منسوب ولا حاجة تانية. لو حاجة تانية،
   EPS المطبوع مينفعش يبقى فحص للخلية.
"""
import json, os
BASE = os.path.join(os.path.dirname(__file__), '..', 'p', '7720a1c09b6aea13dc735626')

# العدد المطبوع — يتكتب بس من بيان مقروء، مع تاريخه. فاضي = لسه مقروءش.
PRINTED = {
    'ADIB': [{'asof': '2025-12-31', 'shares_m': 1200.0, 'note': 'مطبوع في ملاحظة EPS — العدد اتغيّر خلال 2026'},
             {'asof': '2026-09-30', 'shares_m': 1500.0, 'note': 'مطبوع في ملاحظة EPS'}],
    'LCSW': [{'asof': '2026-09-30', 'shares_m': 80.0, 'note': '80,000,000 مطبوع، ثابت على أربع أعمدة'}],
    'ISPH': [{'asof': '2026-09-30', 'shares_m': 1008.0, 'note': '1,008,000,000 مطبوع'}],
}
# البسط اللي ملاحظة EPS بتقسمه. attributable = صافي منسوب؛ other = حاجة تانية ⇒ ممنوع الفحص.
NUMERATOR = {
    'ADIB': {'basis': 'other',
             'why': 'Q2-2025: EPS مطبوع 3.29 × 1,200 مليون = 3,948 مقابل صافي منسوب 3,192 (+24%)، وQ3-2026 أقل شوية — بسط مختلف، مش خلية بايظة'},
}
TOL = 0.01

def main():
    mk = json.load(open(os.path.join(BASE, 'market.json'), encoding='utf-8'))
    mcap = {}
    for r in mk['rows']:
        if len(r) > 5 and r[5] and r[3]:
            mcap[r[0]] = {'shares_m': round(r[5] / r[3], 2), 'cap': r[5], 'close': r[3], 'asof': mk['asof']}
    out = {'at': '2026-12-10', 'rule': 'العدد: القيمة السوقية ÷ الإغلاق، وإلا المطبوع. اختلاف > 1% ⇒ توقف وبلّغ.',
           'tickers': {}, 'stops': []}
    for t in sorted(set(list(mcap) + list(PRINTED))):
        m = mcap.get(t)
        pr = PRINTED.get(t) or []
        last = pr[-1] if pr else None
        rec = {'mcap_shares_m': m['shares_m'] if m else None, 'mcap_asof': m['asof'] if m else None,
               'printed': pr, 'numerator_basis': (NUMERATOR.get(t) or {}).get('basis', 'unknown'),
               'numerator_why': (NUMERATOR.get(t) or {}).get('why'),
               'diff_pct': None, 'verdict': None}
        if m and last:
            d = abs(m['shares_m'] / last['shares_m'] - 1) * 100
            rec['diff_pct'] = round(d, 2)
            if d > TOL * 100:
                rec['verdict'] = 'STOP: العدد اللي وراء القيمة السوقية يخالف المطبوع'
                out['stops'].append({'ticker': t, 'mcap_shares_m': m['shares_m'], 'printed_shares_m': last['shares_m'],
                                     'printed_asof': last['asof'], 'diff_pct': round(d, 2)})
            else:
                rec['verdict'] = 'مطابق'
        elif m:
            rec['verdict'] = 'العدد من القيمة السوقية (مفيش مطبوع للسهم ده لسه)'
        out['tickers'][t] = rec
    json.dump(out, open(os.path.join(BASE, 'share_counts.json'), 'w'), ensure_ascii=False, indent=1)
    print('written share_counts.json — tickers', len(out['tickers']), 'stops', len(out['stops']))
    for s in out['stops']:
        print('  STOP', s['ticker'], 'mcap', s['mcap_shares_m'], 'printed', s['printed_shares_m'], s['printed_asof'], s['diff_pct'], '%')

if __name__ == '__main__':
    main()
