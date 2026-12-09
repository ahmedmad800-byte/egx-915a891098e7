#!/usr/bin/env python3
"""طبقة تطبيع تقويم الأحداث: من ملف الباحث لمخطط التطبيق، مع تحقق صريح. مابتكتبش على التطبيق.

المخطط المستهدف لكل صف:
  ticker, type, amount_paid, amount_adjusted, entitlement_date, ex_date, record_date,
  payment_date, meeting_date, ratio, status, provenance, source_url, source_name, id, flags[]
- amount_paid = المدفوع لكل سهم وقت الإعلان (من المصدر، مش مستخرج من نص).
- amount_adjusted = amount_paid × معامل تعديل السلسلة عند تاريخ الاستحقاق (يُحسب عندنا، مش من الملف).
- ex_date = الجلسة اللي بعد entitlement (الأحد-الخميس) لو مش موجود؛ ولو موجود بيتحقق.
- record_date حقل تانوي.
- provenance: disclosure | app_record | computed | researcher.
- flags: مبلغ ناقص / تاريخ ناقص / معلّق / مستبعد / مصدر أضعف.
"""
import json, sys, datetime

TYPES = {'cash_dividend','cash_dividend_instalment','bonus_shares','employee_stock_options',
         'ga_ordinary','ga_extraordinary','ga','earnings_release'}
CASH = {'cash_dividend','cash_dividend_instalment'}
EXCLUDED_IDS = set()          # صفوف مستبعدة بقرار (زي VLMRA 27/04/2026)
PENDING_TICKERS_TYPES = {}    # (ticker,type) معلّقة لحد مصدر

def is_session(d):
    return d.weekday() in (6,0,1,2,3)   # الأحد=6 .. الخميس=3 (Python: Mon=0)

def next_session(d):
    n = d + datetime.timedelta(days=1)
    while not is_session(n):
        n += datetime.timedelta(days=1)
    return n

def pd_(s):
    if not s: return None
    try: return datetime.date.fromisoformat(str(s)[:10])
    except Exception: return None

def normalize(row, universe, adj_factor=None):
    out = dict(row)
    f = []
    t = row.get('ticker'); ty = row.get('type')
    if t not in universe: f.append('سهم خارج الكون')
    if ty not in TYPES: f.append('نوع غير معروف')
    ent, ex, rec = pd_(row.get('entitlement_date')), pd_(row.get('ex_date')), pd_(row.get('record_date'))
    if ent and not ex:
        ex = next_session(ent); f.append('ex محسوب من نهاية الحق')
    elif ent and ex:
        want = next_session(ent)
        if ex != want: f.append('ex مخالف للجلسة اللي بعد نهاية الحق (%s)' % want.isoformat())
    if ent and not is_session(ent): f.append('نهاية الحق مش جلسة تداول')
    out['ex_date'] = ex.isoformat() if ex else None
    out['record_date'] = rec.isoformat() if rec else None
    if ty in CASH:
        ap = row.get('amount_paid')
        if ap in (None, '', 0):
            f.append('مبلغ ناقص')
            out['amount_paid'] = None
        else:
            out['amount_paid'] = ap
        out['amount_adjusted'] = (round(float(ap)*adj_factor, 6) if (ap not in (None,'',0) and adj_factor) else None)
    else:
        out['amount_paid'] = None; out['amount_adjusted'] = None
    if row.get('id') in EXCLUDED_IDS: f.append('مستبعد')
    out['provenance'] = row.get('provenance') or 'researcher'
    out['flags'] = f
    return out

def main(path, universe_path=None):
    d = json.load(open(path, encoding='utf-8'))
    rows = d['events'] if isinstance(d, dict) and 'events' in d else d
    meta = d.get('meta', {}) if isinstance(d, dict) else {}
    universe = set(meta.get('universe') or [r['ticker'] for r in rows])
    norm = [normalize(r, universe) for r in rows]
    cash = [r for r in norm if r['type'] in CASH]
    report = {
        'input_rows': len(rows),
        'types': {k: sum(1 for r in norm if r['type']==k) for k in sorted(TYPES)},
        'cash_rows': len(cash),
        'cash_missing_amount': sum(1 for r in cash if r['amount_paid'] is None),
        'cash_missing_amount_tickers': sorted({r['ticker'] for r in cash if r['amount_paid'] is None}),
        'rows_missing_any_date': sum(1 for r in norm if not (r.get('entitlement_date') or r.get('ex_date') or r.get('payment_date') or r.get('meeting_date'))),
        'ex_derived': sum(1 for r in norm if 'ex محسوب من نهاية الحق' in r['flags']),
        'ex_conflicts': [r['ticker'] for r in norm if any('مخالف' in x for x in r['flags'])],
        'excluded': [r['ticker'] for r in norm if 'مستبعد' in r['flags']],
    }
    print(json.dumps(report, ensure_ascii=False, indent=1))
    return norm, report

if __name__ == '__main__':
    norm, rep = main(sys.argv[1])
    if len(sys.argv) > 2:
        json.dump({'rows': norm, 'report': rep}, open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('written', sys.argv[2])
