#!/usr/bin/env python3
"""المجمل الداخلي = إيراد − تكلفة مبيعات شاملة الإهلاك.

القاعدة (قرار 9 ديسمبر 2026):
  ف1-ف3: المجمل = مجمل مبرشر − الإهلاك الربعي، لو الإهلاك سليم (موجب، ≤ المجمل، مش null).
  ف4:    من السنوي مش من الربع. المجمل السنوي = مجمل مبرشر السنوي − إهلاك السنة الكاملة،
         وبعدين ف4 = السنوي − (ف1+ف2+ف3). (ف4 = سنوي − 9 أشهر عند مبرشر، فإهلاكه بيشرب فرق التجميع.)
  الإهلاك الخربان (إشارة مقلوبة / قيمة مستحيلة / null) → «غير قابل للتصحيح ميكانيكيًا» ويحتاج إفصاح.
  البنوك (ADIB · SAUD · FAIT): القاعدة غير منطبقة — مفيش تكلفة مبيعات ولا مجمل.

مدخلات: p/7720a1c09b6aea13dc735626/dep_adj.json
  { "tickers": { "ORWE": {
      "years": { "2025": {
          "annual_dep": 135.06,            # إهلاك السنة الكاملة (سنوي)
          "annual_mubasher_gross": 3485.33,# مجمل مبرشر السنوي
          "quarters": { "2025-03-31": 295.29, "2025-06-30": 280.72, "2025-09-30": 269.54, "2025-12-31": -710.51 },
          "sign_flipped": ["2025-12-31"],  # أرباع كانت إشارتها مقلوبة في المصدر واتصلحت
          "status": "ok" } } } } }
مخرجات: gross_adj.json + ملخص على الشاشة.
"""
import json, os, sys

BASE = os.path.join(os.path.dirname(__file__), '..', 'p', '7720a1c09b6aea13dc735626')
BANKS = {'ADIB', 'SAUD', 'FAIT'}

def load(n, default=None):
    p = os.path.join(BASE, n)
    if not os.path.exists(p):
        return default
    with open(p, encoding='utf-8') as f:
        return json.load(f)

def dep_valid(dep, gross):
    if dep is None or not isinstance(dep, (int, float)):
        return False, 'null'
    if dep <= 0:
        return False, 'إشارة مقلوبة أو صفر'
    if gross is not None and dep > abs(gross):
        return False, 'الإهلاك أكبر من المجمل'
    return True, 'ok'

def build():
    Q = load('quarterly_all.json', {})
    D = load('dep_adj.json', {'tickers': {}})
    out = {'rule': 'المجمل الداخلي = مجمل مبرشر − الإهلاك (ف1-ف3) · ف4 = السنوي − (ف1+ف2+ف3) · البنوك غير منطبق',
           'tickers': {}}
    for tk, o in Q.items():
        if tk in BANKS:
            out['tickers'][tk] = {'na': True, 'why': 'بنك — مفيش تكلفة مبيعات ولا مجمل'}
            continue
        d = (D.get('tickers') or {}).get(tk) or {}
        per = {}
        for y, yd in (d.get('years') or {}).items():
            if yd.get('status') != 'ok':
                per[y] = {'state': 'needs_disclosure', 'why': yd.get('status') or 'بيانات الإهلاك ناقصة'}
                continue
            qs = {k: v for k, v in (yd.get('quarters') or {}).items() if k.startswith(y)}
            rows = {p['period_end']: p for p in (o.get('periods') or []) if p.get('months') == 3 and p['period_end'].startswith(y)}
            adj = {}
            for end in sorted(rows):
                g = ((rows[end].get('key_items') or {}).get('gross_profit') or {}).get('value')
                if end[5:7] == '12':
                    continue
                ok, why = dep_valid(qs.get(end), g)
                adj[end] = ({'gross_adj': round(g - qs[end], 2), 'dep': qs[end]} if ok and g is not None
                            else {'state': 'needs_disclosure', 'why': why})
            q4end = [e for e in sorted(rows) if e[5:7] == '12']
            if q4end and yd.get('annual_mubasher_gross') is not None and isinstance(yd.get('annual_dep'), (int, float)):
                g4 = ((rows[q4end[0]].get('key_items') or {}).get('gross_profit') or {}).get('value')
                annual_adj = yd['annual_mubasher_gross'] - yd['annual_dep']
                first3 = sum(v['gross_adj'] for v in adj.values() if 'gross_adj' in v)
                adj[q4end[0]] = {'gross_adj': round(annual_adj - first3, 2), 'derived_from': 'annual',
                                 'annual_adj': round(annual_adj, 2), 'first3': round(first3, 2), 'mubasher_q4': g4}
            per[y] = {'state': 'ok', 'quarters': adj, 'sign_flipped': yd.get('sign_flipped') or []}
        out['tickers'][tk] = {'na': False, 'years': per}
    with open(os.path.join(BASE, 'gross_adj.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    ok = sum(1 for t in out['tickers'].values() if not t['na'] and t.get('years'))
    print('tickers with dep data:', ok, 'of', len(out['tickers']))

if __name__ == '__main__':
    build()
