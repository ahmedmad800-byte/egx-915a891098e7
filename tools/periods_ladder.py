# -*- coding: utf-8 -*-
"""سلّم الفترات: لكل سهم أطول فترة مقارنة متاحة (سنة كاملة → 9 شهور → 6 → ربع)
   ومقارنتها بنفس الفترة من السنة اللي فاتت. المصدر: egx_quarterly_all.json (مباشر).
   المخرج: p/<id>/periods_gate.json — نسخة مقفولة بتاريخ، وممنوع تعديل طريقة سهم على حدة بعد النتيجة."""
import json, io, sys, datetime as dt

SRC = sys.argv[1] if len(sys.argv) > 1 else '/downloads/egx_quarterly_all-430e43f1.json'
OUT = sys.argv[2] if len(sys.argv) > 2 else 'p/7720a1c09b6aea13dc735626/periods_gate.json'
BANKS = {'ADIB', 'SAUD', 'FAIT'}
MIN_GROUP = 8  # أقل من كده = مقارنة ضعيفة، والسقف مراجعة مش بيع

def months_between(a, b):
    da = dt.date.fromisoformat(a); db = dt.date.fromisoformat(b)
    return (db.year - da.year) * 12 + (db.month - da.month) + (1 if db.day >= da.day else 0)

def val(item):
    if not item: return None
    v = item.get('cumulative_to_period')
    if v is None: v = item.get('value')
    return v

def build(name, e, force=None):
    ps = e.get('periods') or []
    if not ps: return None
    fys = sorted({p['fiscal_year'] for p in ps if p.get('fiscal_year')})
    if not fys: return None
    latest_fy = fys[-1]
    prev_fy = None
    for fy in reversed(fys):
        if fy < latest_fy and months_between(fy, latest_fy) >= 11:
            prev_fy = fy; break
    def pick(fy, span):
        best = None
        for p in ps:
            if p.get('fiscal_year') != fy: continue
            sp = months_between(fy, p['period_end'])
            if sp != span: continue
            ki = p.get('key_items') or {}
            if val(ki.get('net_income')) is None: continue
            if best is None or (p.get('status') == 'reported' and best.get('status') != 'reported'):
                best = p
        return best
    chosen = None
    for span in ([force] if force else (12, 9, 6, 3)):
        cur = pick(latest_fy, span)
        if not cur: continue
        if not prev_fy: continue
        prev = pick(prev_fy, span)
        if not prev: continue
        chosen = (span, cur, prev); break
    if not chosen: return {'ticker':name,'months':None,'period_label_ar':'مفيش فترة مقارنة','state':'nomatch','flag':False}
    if not chosen: return chosen
    span, cur, prev = chosen
    kc, kp = cur.get('key_items') or {}, prev.get('key_items') or {}
    def g(a, b):
        if a is None or b is None or b <= 0: return None
        return (a / b - 1) * 100
    ni_c, ni_p = val(kc.get('net_income')), val(kp.get('net_income'))
    rv_c, rv_p = val(kc.get('revenue')), val(kp.get('revenue'))
    op_c, op_p = val(kc.get('operating_profit')), val(kp.get('operating_profit'))
    mg_c = (op_c / rv_c * 100) if (op_c is not None and rv_c) else None
    mg_p = (op_p / rv_p * 100) if (op_p is not None and rv_p) else None
    mg_chg = ((mg_c - mg_p) / mg_p * 100) if (mg_c is not None and mg_p not in (None, 0)) else None
    lab = {12: 'سنة كاملة', 9: '9 شهور', 6: '6 شهور', 3: 'ربع واحد'}[span]
    return {'ticker': name, 'months': span, 'period_label_ar': lab,
            'period_end': cur['period_end'], 'prior_end': prev['period_end'],
            'ni_cur': ni_c, 'ni_prev': ni_p, 'growth': g(ni_c, ni_p),
            'rev_cur': rv_c, 'rev_prev': rv_p, 'rev_growth': g(rv_c, rv_p),
            'op_cur': op_c, 'op_prev': op_p, 'op_growth': g(op_c, op_p),
            'margin_cur': mg_c, 'margin_prev': mg_p, 'margin_chg': mg_chg,
            'bank': name in BANKS, 'weak_base': span == 3,
            'derived_q': sum(1 for p in ps if p.get('fiscal_year') == latest_fy and p.get('status') == 'derived'),
            'window_source': 'نافذة تراكمية منشورة',
            'cur_status': cur.get('status'), 'prior_status': prev.get('status')}

def median(xs):
    xs = sorted(x for x in xs if x is not None)
    if not xs: return None
    n = len(xs)
    return xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2

def main():
    d = json.load(io.open(SRC, encoding='utf-8'))
    rows = []
    for t, e in d.items():
        r = build(t, e)
        if r: rows.append(r)
    # الوسيط على نفس الأسهم وبنفس أساس الفترة
    for months in (12, 9, 6, 3):
        grp = [r for r in rows if r['months'] == months]
        med = median([r['growth'] for r in grp])
        for r in grp: r['median_growth'] = med; r['median_n'] = len(grp)
    # الشروط الخمسة
    for r in rows:
        if r.get('state') == 'nomatch':
            r.update({'c1': None, 'c2': None, 'c3': None, 'c4': None, 'flag': False, 'median_n': 0}); continue
        g, med = r['growth'], r.get('median_growth')
        n = r.get('median_n') or 0
        c1 = (g is not None and g < -10)
        weakcmp = n < MIN_GROUP
        c2 = None if weakcmp else (g is not None and med is not None and (g - med) <= -10)
        r['weakcmp'] = weakcmp
        c3 = None
        if r['bank']:
            r['margin_note'] = 'لا ينطبق (بنك: مفيش مجمل ربح)'
        elif r['margin_chg'] is None:
            r['margin_note'] = 'الهامش مش مقروء'
        else:
            c3 = r['margin_chg'] <= -20
            r['margin_note'] = 'الهامش %+.1f%%' % r['margin_chg']
        c4 = (r['op_growth'] is not None and r['op_growth'] < 0)
        r['c1'], r['c2'], r['c3'], r['c4'] = c1, c2, c3, c4
        # الشرط الخامس: ربح تشغيلي مش مقروء أو أساس ربع واحد => مراجعة مش بيع
        if r['op_growth'] is None:
            r['state'] = 'opmiss'
        elif r.get('weakcmp'):
            r['state'] = 'weakcmp'
            r['cmp_note'] = 'مقارنة ضعيفة: مجموعة %d أسهم (الحد %d) — السقف مراجعة مش بيع' % (n, MIN_GROUP)
        elif r['weak_base']:
            r['state'] = 'weakbase'
        elif c3 is None and not r['bank']:
            r['state'] = 'margmiss'
        else:
            r['state'] = 'ok'
        r['flag'] = bool(c1 and (c2 is True) and (c3 is True) and c4 and r['state'] == 'ok')
        # القراءة التانية للـShadow: نفس الشروط من غير قاعدة المقارنة الضعيفة
        g2, med2 = r.get('growth'), r.get('median_growth')
        r['flag_noweakcmp'] = bool(c1 and g2 is not None and med2 is not None and (g2 - med2) <= -10 and (c3 is True) and c4 and r['state'] in ('ok', 'weakcmp'))
    # نفس الحساب على أساس 9 شهور بس، للمقارنة قبل/بعد
    nine = {}
    for t, e in d.items():
        r = build(t, e, force=9)
        if r and r.get('state') != 'nomatch':
            g, med = r['growth'], None
            grp = []
            nine[t] = r
    med9 = median([r['growth'] for r in nine.values()])
    for t, r in nine.items():
        g = r['growth']
        if r.get('state') == 'nomatch': r['flag9'] = False; continue
        c1 = g is not None and g < -10
        c2 = g is not None and med9 is not None and (g - med9) <= -10
        c3 = (r['margin_chg'] is not None and r['margin_chg'] <= -20) if not r['bank'] else None
        c4 = r['op_growth'] is not None and r['op_growth'] < 0
        r['median_growth'] = med9; r['median_n'] = len(nine)
        r['state'] = 'opmiss' if r['op_growth'] is None else ('weakbase' if r['weak_base'] else ('margmiss' if (c3 is None and not r['bank']) else 'ok'))
        r['flag9'] = bool(c1 and c2 and (c3 is True) and c4 and r['state'] == 'ok')
        r['c1'], r['c2'], r['c3'], r['c4'] = c1, c2, c3, c4
    out = {'nine_month_basis': {'median': med9, 'n': len(nine), 'flagged': [t for t, r in nine.items() if r.get('flag9')]},
           'generated': dt.date.today().isoformat(),
           'source': SRC.split('/')[-1],
           'rules': 'أطول فترة مقارنة متاحة لكل سهم (سنة → 9 شهور → 6 → ربع)، نفس الفترة من السنة اللي فاتت. الوسيط على نفس الأسهم وبنفس الفترة. البنوك: شرط الهامش لا ينطبق. ربح تشغيلي مش مقروء أو أساس ربع واحد = مراجعة مش بيع.',
           'rows': rows}
    io.open(OUT, 'w', encoding='utf-8').write(json.dumps(out, ensure_ascii=False, indent=1))
    # ملخص
    print('%-6s %-10s %6s %6s %6s %6s %6s %s' % ('tk', 'period', 'growth', 'median', 'margin', 'op%', 'flag', 'state'))
    for r in sorted(rows, key=lambda x: x['ticker']):
        print('%-6s %-10s %6s %6s %6s %6s %6s %s' % (
            r['ticker'], r['period_label_ar'],
            '—' if r.get('growth') is None else '%.1f' % r['growth'],
            '—' if r.get('median_growth') is None else '%.1f' % r['median_growth'],
            '—' if r.get('margin_chg') is None else '%.1f' % r['margin_chg'],
            '—' if r.get('op_growth') is None else '%.1f' % r['op_growth'],
            'YES' if r['flag'] else '', r['state']))
    print('names', len(rows), 'flagged', [r['ticker'] for r in rows if r['flag']])
    print('9M basis: median %.1f n=%d flagged %s' % (med9 or 0, len(nine), [t for t, r in nine.items() if r.get('flag9')]))
    print('MOVED (9M -> longest):')
    for r in sorted(rows, key=lambda x: x['ticker']):
        f9 = nine.get(r['ticker'], {}).get('flag9')
        if bool(f9) != bool(r['flag']):
            print('  ', r['ticker'], 'flag9=' + str(f9), '->', 'flag=' + str(r['flag']), r['period_label_ar'], r['state'])
    from collections import Counter
    print('by period', Counter(r['period_label_ar'] for r in rows))

main()
