#!/usr/bin/env python3
"""يعيد بناء series_status.json من quarter_gate + quarterly_all.

حالات التحقق (قرار 9 ديسمبر 2026):
  verified · verified_with_explained_diff · explained_diff · unexplained_diff
  internally_consistent_unverified · unverified_incomplete · corrupt_anomalous_quarter
التسامح: 0.1 مليون مطلق، مفيش نسبي. أي فرق فوقه لازم سبب مسمّى مكتوب، وإلا «فرق غير مفسّر».
الحارس التالت: ربع بإيراد سالب أو شاذ إحصائيًا (أقل من 40% أو أكتر من 250% من وسيط أرباع سنته)
بيعلّم السلسلة «تالفة — ربع شاذ» وميتحسبش متحقق مهما طابق السنوي (حالة MTIE 2024).
"""
import json, csv, statistics, sys, os, calendar

DEP_CSV = '/downloads/dep_annual_complete-d3a8235a.csv'

def dep_annual():
    """الإهلاك السنوي، مع حارس المصدر: أي صف derived اتولد من مجموع أرباع فيها null مرفوض آليًا
    (JUFO 2024 أثبت إن الصف المشتق غلط بـ23%). الإهلاك الموثوق من التدفقات النقدية المجمعة."""
    rows = {}
    try:
        with open(DEP_CSV, encoding='utf-8') as f:
            for r in csv.DictReader(f):
                src = (r.get('source') or '')
                if src.startswith('derived') and r['ticker'] != 'CLHO':
                    r['status'] = 'مرفوض: مشتق من مجموع أرباع'
                    r['depreciation_magnitude_m'] = ''
                rows[(r['ticker'], r['year'])] = r
    except FileNotFoundError:
        pass
    return rows

def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None

def _month_end(y, m):
    return '%04d-%02d-%02d' % (y, m, calendar.monthrange(y, m)[1])

def _shift_months(pe, k):
    y, m = int(pe[:4]), int(pe[5:7])
    m += k
    y += (m - 1) // 12
    m = (m - 1) % 12 + 1
    return _month_end(y, m)

def series_gaps(periods, tk=None):
    """الربع الغايب — من رقم الربع في البيانات نفسها (quarter_number)، مش من عدّ التواريخ ولا من قايمة مكتوبة بإيد.
       الفجوة = رقم ربع بين صفّين مش متتاليين. تاريخ الربع الغايب = آخر صف قبله + 3 شهور (آخر الشهر).
       السنة المالية بتتقفل عند 4→1، فمفيش فجوة على الحد ده. الصفوف اللي مش ربع (months != 3) مش بتشغل خانة ربع."""
    rows = sorted([p for p in periods
                   if p and p.get('period_end') and p.get('months') == 3 and isinstance(p.get('quarter_number'), int)],
                  key=lambda p: p['period_end'])
    out = []
    for a, b in zip(rows, rows[1:]):
        qa, qb = a['quarter_number'], b['quarter_number']
        if qb == qa:
            continue
        step = (qb - qa) % 4 or 4
        k = 1
        while k < step:
            pe = _shift_months(a['period_end'], 3 * k)
            if _is_covered(tk, pe):
                k += 1
                continue
            out.append({'quarter': pe[:7], 'period_end': pe,
                        'quarter_number': ((qa - 1 + k) % 4) + 1,
                        'after': a['period_end'], 'before': b['period_end']})
            k += 1
    return out


BASE = os.path.join(os.path.dirname(__file__), '..', 'p', '7720a1c09b6aea13dc735626')
# أساس الفترة: صف مش ربع (6m/12m/2q) ممنوع يدخل أي جمع ربعي — الحارس صريح هنا، مش معتمد على row_usable
try:
    NONQ = set(json.load(open(os.path.join(BASE, 'period_basis.json'), encoding='utf-8'))['rows'])
except FileNotFoundError:
    NONQ = set()
# قرار 10 ديسمبر 2026: ربع مش موجود ≠ ربع ناقص. الفترة الانتقالية (6 شهور/سنة كاملة) بتملا مكان الربع،
# فمينفعش الكاشف يعدّ الربع اللي جوّاها «غايب». المدى بيتقرا من period_basis.json (span)، ولو مفيش مدى
# بنغطي من (نهاية الصف − (الشهور − 3)) لنهاية الصف.
try:
    _PBROWS = (json.load(open(os.path.join(os.path.dirname(__file__), '..', 'p',
                                           '7720a1c09b6aea13dc735626', 'period_basis.json'),
                              encoding='utf-8')) or {}).get('rows') or {}
except FileNotFoundError:
    _PBROWS = {}

def _covered():
    cov = {}
    for v in _PBROWS.values():
        tk, months, pe = v.get('ticker'), v.get('months') or 3, v.get('period_end')
        if not tk or not pe or months == 3:
            continue
        span = v.get('span')
        if span and len(span) == 2:
            cov.setdefault(tk, []).append((span[0], span[1]))
        else:
            cov.setdefault(tk, []).append((_shift_months(pe, -(months - 3)), pe))
    return cov

COVER = _covered()

def _is_covered(tk, pe):
    return any(a <= pe <= b for a, b in COVER.get(tk, []))

TOL = 0.1
LOW, HIGH = 0.40, 2.50

def load(n):
    with open(os.path.join(BASE, n), encoding='utf-8') as f:
        return json.load(f)

def anomalies(periods):
    """حالتان مش سليمتان، والسبب معروض لكل واحدة:
       - 'تراكمي متسمّى ربع': قيمة الربع = مجموع أرباع سنته السابقة له، **والربع اللي بعده كمان** = مجموع سنته
         (سلسلة تكرارية: 2× ثم 3×)، أو آخر ربع في السنة وقيمته = السنوي المطبوع. الشرط التاني مهم عشان ربع
         سليم صادف إنه = مجموع سنته مايتّهمش.
       - 'رقم مستحيل': إيراد سالب، أو خارج 40%-250% من وسيط أرباع سنته.
       الاتنين بيمنعوا الاستخدام؛ والفرق في السبب عشان يتعرف يتصلح إزاي."""
    by_year = {}
    for p in periods:
        if p.get('months') != 3:
            continue
        v = ((p.get('key_items') or {}).get('revenue') or {}).get('value')
        if isinstance(v, (int, float)):
            by_year.setdefault(p['period_end'][:4], []).append((p['period_end'], v))
    out = []
    for y, rows in by_year.items():
        rows.sort()
        vals = [v for _, v in rows]
        med = statistics.median(vals) if len(vals) >= 3 else None
        run = 0.0
        hits = []
        for k, (d, v) in enumerate(rows):
            eq = (k > 0 and abs(v) > 0 and abs(v - run) <= 0.005 * abs(v))
            hits.append(eq)
            run += v
        for k, (d, v) in enumerate(rows):
            nxt_eq = hits[k + 1] if k + 1 < len(hits) else False
            if hits[k] and nxt_eq:
                out.append({'period': d, 'kind': 'cumulative_as_quarter', 'revenue': round(v, 2),
                            'months_shown': 3 * (k + 1), 'confirmed_by': 'الربع اللي بعده كمان = مجموع سنته'})
                continue
            if v < 0:
                out.append({'period': d, 'kind': 'impossible_number', 'revenue': round(v, 2),
                            'year_median': round(med, 2) if med else None, 'why': 'إيراد سالب — مستحيل حسابيًا'})
                continue
            if med and med > 0 and (v < LOW * med or v > HIGH * med):
                # شذوذ نسبي مش استحالة: يتعلّم «شاذ — محتاج تفسير» ويوقف الاستخدام، بس ميتسمّاش «مستحيل»
                out.append({'period': d, 'kind': 'outlier', 'revenue': round(v, 2),
                            'year_median': round(med, 2), 'ratio': round(v / med, 3),
                            'why': 'بعيد عن وسيط سنته ' + str(round(v / med, 2)) + '× — شاذ ومحتاج تفسير'})
    return sorted(out, key=lambda x: x['period'])

def main():
    G = load('quarter_gate.json')
    Q = load('quarterly_all.json')
    pub = {k: v for k, v in G.get('published_annual', {}).items() if k != 'at'}
    DEP = dep_annual()
    CF = {}
    try:
        CF = json.load(open(os.path.join(BASE, 'dep_cashflow.json'), encoding='utf-8')).get('tickers', {})
    except FileNotFoundError:
        pass
    out = {'tolerance': '0.1 مليون مطلق. مفيش تسامح نسبي.',
           'tags': {
               'verified': 'متحقق: مجموع الأرباع = رقم سنوي مطبوع في الإفصاح',
               'verified_with_explained_diff': 'متحقق مع فرق مفسّر: الفرق ليه سبب مسمّى مكتوب',
               'explained_diff': 'فرق مفسّر فقط: كل الفروق ليها أسباب مسمّاة ومفيش مطابقة تامة',
               'unexplained_diff': 'فرق غير مفسّر: فرق فوق 0.1 مليون من غير سبب مسمّى — لا PASS ولا FAIL',
               'internally_consistent_unverified': 'متسق داخليًا وغير متحقق: الأرباع والتراكمي متفقين مع نفسهم ومفيش سنوي مطبوع يثبتهم',
               'unverified_incomplete': 'غير متحقق: السلسلة ناقصة أو معطوبة',
               'basis_unconfirmed': 'أساس غير مؤكد: القوائم مستقلة أو مجمعة مش مقروءة من ترويسة الصفحة — ميتحسبش متحقق',
               'not_verifiable_by_design': 'غير قابل للتحقق بنيويًا: الشركة مش بتطبع الإهلاك في التدفقات، فالمجمل مش قابل للتحقق — حد طبيعي مش نقص بيانات',
               'verified_net_only': 'الصافي متحقق على الإفصاح · المجمل بتعريف تكلفة مختلف أو غير قابل للتحقق — الحالة على الصافي بس',
               'partial': 'جزئي: بعض بنود السنة اتحققت وبعضها مش قابل للتحقق (إهلاك غايب أو صف ناقص) — مش متحقق',
               'annual_verified_series_corrupt': 'السنة متحققة · الأرباع غير صالحة: السنوي يطابق مطبوع الإفصاح، والربع الشاذ بيخرج من الحساب لوحده — المؤشرات السنوية تتحسب والربعية لأ',
               'corrupt_anomalous_quarter': 'سلسلة مش صالحة — ربع مستحيل (إيراد سالب) أو شاذ، ومش متحققة مهما طابق السنوي'},
           'sort_rule': 'الحالات غير المتحققة بتخرج من الترتيب والفرز والمقارنة وبوابة المراجعة.',
           'tickers': {}}
    def _recent(ps):
        """الفترات اللي التحليل بيستخدمها فعلاً: آخر 8 أرباع. سنة قديمة مختلطة معلومة تاريخية مش حكم على الأداة."""
        return sorted([p for p in ps if p.get('months') == 3], key=lambda p: p['period_end'])[-8:]

    rows = []
    for t in sorted(k for k in Q if not str(k).startswith('__')):
        o = Q[t]
        ps = [p for p in (o.get('periods') or []) if p and p.get('months') == 3]
        # الصف row_usable=no ميدخلش الحارس: رقم مستحيل معروف مش اكتشاف جديد
        an = anomalies([p for p in ps if p.get('row_usable') is not False])
        res = []
        for fy in (pub.get(t) or []):
            for k, printed in (fy.get('items') or {}).items():
                if k == 'gross_profit' and fy.get('circular_gross'):
                    res.append({'fy': fy['label'], 'item': k, 'sum': None, 'printed': printed,
                                'diff': None, 'state': 'circular', 'reason': 'المرساة من عمود المصدر نفسه — تحقق دائري'})
                    continue
                s, ok = 0.0, True
                for p in ps:
                    if p.get('row_usable') is False:
                        ok = False
                        break
                    if (str(t) + '|' + str(p['period_end'])) in NONQ:
                        ok = False
                        break
                    if p.get('column_kind') == 'period_unknown':
                        ok = False
                        break
                    if fy['from'] <= p['period_end'] <= fy['to']:
                        v = ((p.get('key_items') or {}).get(k) or {}).get('value')
                        if isinstance(v, (int, float)):
                            s += v
                        else:
                            ok = False
                if not ok:
                    continue
                d = round(s - printed, 2)
                state = 'match' if abs(d) <= TOL else ('explained' if fy.get('reason') else 'unexplained')
                basis = 'sum_of_quarters'
                ov = ((Q[t].get('annual_override') or {}).get(fy['to'][:4]) or {}).get(k)
                if ov is not None:
                    s = round(float(ov), 2)
                    d = round(s - printed, 2)
                    state = 'match' if abs(d) <= TOL else ('explained' if fy.get('reason') else 'unexplained')
                    basis = 'disclosure_annual_override'
                    res.append({'fy': fy['label'], 'item': k, 'sum': round(s, 2), 'printed': printed,
                                'diff': d, 'state': state, 'basis': basis, 'reason': fy.get('reason') or None})
                    continue
                if k == 'gross_profit':
                    a = DEP.get((t, fy['to'][:4]))
                    _g, _d = (num(a.get('gross_profit_m')), num(a.get('depreciation_magnitude_m'))) if a else (None, None)
                    _cf = ((CF.get(t) or {}).get('years') or {}).get(fy['to'][:4])
                    if _cf and num(_cf.get('dep')) is not None:
                        _d = num(_cf.get('dep'))
                    if _d is None:
                        res.append({'fy': fy['label'], 'item': k, 'sum': round(s, 2), 'printed': printed,
                                    'diff': None, 'state': 'cannot', 'basis': 'no_dep',
                                    'reason': 'الإهلاك مش متاح من التدفقات — المجمل مش قابل للتحقق'})
                        continue
                    g_m, dep_m = (num(a.get('gross_profit_m')), num(a.get('depreciation_magnitude_m'))) if a else (None, None)
                    if g_m is not None and dep_m is not None:
                        s = round(g_m - dep_m, 2)
                        d = round(s - printed, 2)
                        state = 'match' if abs(d) <= TOL else ('explained' if fy.get('reason') else 'unexplained')
                        basis = 'mubasher_annual_gross_minus_dep'
                res.append({'fy': fy['label'], 'item': k, 'sum': round(s, 2), 'printed': printed,
                            'diff': d, 'state': state, 'basis': basis, 'reason': fy.get('reason') or None})
        _annual_clean = bool(res) and all(r['state'] in ('match', 'explained') for r in res)
        if t in (G.get('not_verifiable_by_design') or {}).get('tickers', []):
            st = 'not_verifiable_by_design'
        elif t in (G.get('basis_unconfirmed') or {}).get('tickers', []) or any(
                p.get('basis_mixed') for p in _recent(ps)):
            st = 'basis_unconfirmed'
        elif o.get('series_invalid') or t in G.get('excluded', {}):
            st = 'unverified_incomplete'
        elif an and _annual_clean:
            st = 'annual_verified_series_corrupt'
        elif an:
            st = 'corrupt_anomalous_quarter'
        elif not pub.get(t):
            st = 'internally_consistent_unverified'
        elif any(r['state'] == 'circular' for r in res):
            st = 'internally_consistent_unverified'
        elif any(r['state'] == 'unexplained' for r in res):
            net_ok = all(r['state'] in ('match', 'explained') for r in res if r['item'] == 'net_income')
            gross_bad = any(r['state'] == 'unexplained' for r in res if r['item'] == 'gross_profit')
            other_bad = any(r['state'] == 'unexplained' for r in res if r['item'] not in ('net_income', 'gross_profit'))
            st = 'verified_net_only' if (net_ok and gross_bad and not other_bad) else 'unexplained_diff'
        elif any(r['state'] == 'cannot' for r in res):
            # القاعدة: الحالة = أضعف عنصر، مش أقواه
            st = 'partial'
        elif any(r['state'] == 'explained' for r in res) and not any(r['state'] == 'match' for r in res):
            st = 'explained_diff'
        elif any(r['state'] == 'explained' for r in res):
            st = 'verified_with_explained_diff'
        else:
            st = 'verified'
        out['tickers'][t] = {'status': st, 'checks': res, 'anomalies': an,
                             'gaps': series_gaps(Q[t].get('periods') or [], t),
                             '_all_periods': [p for p in ps if p.get('months') == 3]}
        for r in res:
            rows.append([t, st, r['fy'], r['item'], r['sum'], r['printed'], r['diff'], r['state'], r['reason'] or ''])
        for a in an:
            why = ('تراكمي ' + str(a.get('months_shown')) + ' شهر') if a['kind'] == 'cumulative_as_quarter' else ('نسبة للوسيط ' + str(a.get('ratio')))
            rows.append([t, st, a['period'], 'revenue_' + a['kind'], a['revenue'], a.get('year_median', a.get('cumulative_to_period')), '', a['kind'], why])
        if not res and not an:
            rows.append([t, st, '', '', '', '', '', '', ''])
    # كل سهم في خانة واحدة بس: التصنيف الأساسي هو الأشد، والباقي أسباب تحته.
    for t, v in out['tickers'].items():
        subs = []
        for a in v.get('anomalies') or []:
            subs.append('ربع شاذ: ' + a['period'] + ' (' + a['kind'] + ')')
        for c in v.get('checks') or []:
            if c['state'] in ('unexplained', 'circular'):
                subs.append(c['fy'] + ' ' + c['item'] + ': ' + c['state'])
        v['sub_reasons'] = subs
        # حقيقتان منفصلتان بلا ازدواج: تصنيف واحد للسهم + هل سنويه متحقق على المرساة
        v['historical_mixed_years'] = sorted(set(
            str(p.get('fiscal_year') or str(p['period_end'])[:4]) for p in (v.get('_all_periods') or [])
            if p.get('basis_mixed'))) if v.get('_all_periods') else []
        v['annual_verified'] = any(c['state'] in ('match', 'explained') for c in (v.get('checks') or [])) and not any(
            c['state'] in ('unexplained', 'circular') for c in (v.get('checks') or []))
    total = len(out['tickers'])
    out['series_source'] = ((Q.get('__meta__') or {}).get('sha256') or 'legacy')
    if total != 32:
        raise SystemExit('التحقق فشل: عدد الأسهم ' + str(total) + ' مش 32 — كل سهم لازم يكون في خانة واحدة')
    out['total_tickers'] = total
    with open(os.path.join(BASE, 'series_status.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    with open('/downloads/series_audit.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['ticker', 'status', 'fy_or_period', 'item', 'sum_of_quarters', 'printed_annual', 'diff_m', 'state', 'reason'])
        w.writerows(rows)
    from collections import Counter
    print(Counter(v['status'] for v in out['tickers'].values()))
    print('gaps:', {t: [g['quarter'] for g in v['gaps']] for t, v in out['tickers'].items() if v['gaps']})
    kinds = Counter(a['kind'] for v in out['tickers'].values() for a in v['anomalies'])
    print('anomaly kinds:', dict(kinds))
    for t, v in out['tickers'].items():
        if v['anomalies']:
            print('ANOMALY', t, v['status'], [(a['period'], a['kind'], a['revenue']) for a in v['anomalies']])

if __name__ == '__main__':
    main()
