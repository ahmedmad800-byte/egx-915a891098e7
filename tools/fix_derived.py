"""الربع المشتق ميتحسبش إلا لو التراكمي بيزيد.
قاعدة 9 ديسمبر 2026: التراكمي بينزل ⇒ الطرح غير صالح ⇒ الربع مش مشتق، يتجاب من الإفصاح،
ولو مش موجود يتسجل «غير متاح» وميتحسبش. صفر ربع مشتق بتراكمي نازل.
"""
import json, os, collections
import sys as _sys
_Q0 = json.load(open(os.path.join(os.path.dirname(__file__), '..', 'p', '7720a1c09b6aea13dc735626', 'quarterly_all.json'), encoding='utf-8')) if 'json' in dir() else {}
if isinstance(_Q0, dict) and (_Q0.get('__meta__') or {}).get('canonical'):
    print('SUPERSEDED: السلسلة كانونية — الحارس ده اتنقل لمصدر البيانات')
    raise SystemExit(0)


BASE = os.path.join(os.path.dirname(__file__), '..', 'p', '7720a1c09b6aea13dc735626')
PATH = os.path.join(BASE, 'quarterly_all.json')

def num(x):
    return x if isinstance(x, (int, float)) and not isinstance(x, bool) else None


def contaminate(data):
    """التراكمي الملوّث بيلوّث كل ربع مشتق منه، مش الربع اللي إيراده طلع سالب بس.
    قاعدة 9 ديسمبر 2026: أول ربع تراكمي إيراده نزل ⇒ كل الأرباع المشتقة من التراكميات اللي بعده
    لحد آخر السنة المالية تبقى «غير متاح — تراكمي غير موثوق»، ما عدا ربع إيراده مقروء من إفصاح.
    """
    stats = collections.Counter()
    removed = []
    for t, o in data.items():
        periods = [p for p in (o.get('periods') or []) if p.get('months') == 3]
        periods.sort(key=lambda p: p['period_end'])
        by_fy = collections.OrderedDict()
        for p in periods:
            by_fy.setdefault(p.get('fiscal_year') or str(p['period_end'])[:4], []).append(p)
        for fy, plist in by_fy.items():
            bad_from = None
            for p in plist:
                a = ((p.get('derivation') or {}).get('anchors') or {}).get('revenue') or {}
                cb, ct = num(a.get('cumulative_before_period')), num(a.get('cumulative_to_period'))
                if bad_from is None and cb is not None and ct is not None and ct < cb:
                    bad_from = p['period_end']
                    p['column_kind'] = 'standalone'
                    p['column_note'] = 'العمود ده مش تراكمي على نفس الأساس — الربع اللي بعده بينتفخ فورًا، وده توقيع عمود standalone/فترة بطول مختلف'
                if bad_from is None:
                    continue
                if p['period_end'] < bad_from:
                    continue
                ki = (p.get('key_items') or {}).get('revenue') or {}
                if ki.get('source') == 'disclosure' or p.get('status') == 'reported':
                    p['in_contaminated_window'] = True
                    stats['reported_kept'] += 1
                    continue
                if p.get('status') in ('derived', 'derived_partial'):
                    p.setdefault('column_kind', 'period_unknown')
                    p['status'] = 'unavailable'
                    p['unavailable_reason'] = 'تراكمي غير موثوق — التلوث بدأ من %s' % bad_from
                    p['contaminated_from'] = bad_from
                    for k, v in (p.get('key_items') or {}).items():
                        if isinstance(v, dict) and v.get('value') is not None:
                            v['derived_value_rejected'] = v['value']
                            v['value'] = None
                            v['status'] = 'unavailable'
                    stats['quarter_removed'] += 1
                    removed.append((t, p['period_end'], bad_from))
                elif p.get('status') == 'unavailable':
                    p.setdefault('contaminated_from', bad_from)
    # column_kind لكل صف: المطبوع 3 شهور أولوية، والمشتق تراكمي، والسنوي سنوي
    kinds = collections.Counter()
    for t, o in data.items():
        for p in (o.get('periods') or []):
            if p.get('column_kind') is None:
                if p.get('months') == 12 or p.get('status') == 'annual_not_quarter':
                    p['column_kind'] = 'annual'
                elif p.get('status') == 'reported':
                    p['column_kind'] = 'three_months'
                elif p.get('status') in ('derived', 'derived_partial'):
                    p['column_kind'] = 'cumulative'
                elif p.get('status') == 'unavailable':
                    p['column_kind'] = 'period_unknown'
                else:
                    p['column_kind'] = 'period_unknown'
            kinds[p['column_kind']] += 1
    print('column_kind:', dict(kinds))
    # التحقق: ممنوع خلط standalone مع cumulative في نفس السنة المالية
    mixed = []
    for t, o in data.items():
        by = collections.defaultdict(list)
        for p in (o.get('periods') or []):
            if p.get('months') == 3:
                by[p.get('fiscal_year') or str(p['period_end'])[:4]].append(p)
        for fy, plist in by.items():
            ks = set(x.get('column_kind') for x in plist)
            if 'standalone' in ks and 'cumulative' in ks:
                mixed.append((t, fy, sorted(ks)))
                for x in plist:
                    x['basis_mixed'] = True
                    x['basis_mixed_note'] = 'السنة فيها عمود standalone وعمود تراكمي — الأساسين مختلطين فمفيش مقارنة على سنة واحدة'
    print('MIXED fiscal years:', len(mixed))
    for m in mixed:
        print('  ', m[0], m[1], m[2])
    # الوحدة والعملة: مفيش افتراضي «مليون»
    med = {}
    for t, o in data.items():
        vals = sorted(v for p in (o.get('periods') or []) for v in [num(((p.get('key_items') or {}).get('revenue') or {}).get('value'))] if v)
        if vals:
            med[t] = vals[len(vals) // 2]
    ucount = collections.Counter()
    far = []
    for t, o in data.items():
        for p in (o.get('periods') or []):
            if p.get('unit') is None:
                p['unit'] = 'unknown'
                p['currency'] = 'EGP'
                p['unit_source'] = 'not recorded in the source row'
            ucount[p['unit']] += 1
            v = num(((p.get('key_items') or {}).get('revenue') or {}).get('value'))
            if v and med.get(t) and (v > med[t] * 100 or v < med[t] / 100):
                far.append((t, p['period_end'], v, med[t]))
    print('unit:', dict(ucount), '· rows off the ticker median by >100x:', len(far), far[:5])
    print('contamination: quarters removed', stats['quarter_removed'], '· reported kept inside the window', stats['reported_kept'])
    per = collections.Counter((r[0], r[2]) for r in removed)
    for k, v in sorted(per.items()):
        print('  %s from %s: %d quarter(s)' % (k[0], k[1], v))
    return stats

def main():
    data = json.load(open(PATH, encoding='utf-8'))
    try:
        SM = json.load(open(os.path.join(BASE, 'source_map.json'), encoding='utf-8'))
    except FileNotFoundError:
        SM = {}
    stats = collections.Counter()
    log = []
    for t, o in data.items():
        for p in o.get('periods') or []:
            if p.get('status') != 'derived':
                continue
            stats['derived_seen'] += 1
            der = p.get('derivation') or {}
            anchors = der.get('anchors') or {}
            bad = []
            for k, a in anchors.items():
                ct, cb, v = num(a.get('cumulative_to_period')), num(a.get('cumulative_before_period')), num(a.get('value'))
                if ct is None or cb is None:
                    stats['no_anchor'] += 1
                    continue
                if ct < cb and k == 'revenue':
                    # الإيراد التراكمي بينزل؟ مستحيل من التشغيل ⇒ الطرح غير صالح
                    bad.append((k, ct, cb))
                elif ct < cb:
                    # التشغيلي والصافي ممكن ينزلوا فعلًا (ربع خسارة) — الطرح سليم، بس نوسمه
                    a['cumulative_fell'] = True
                    if isinstance(p.get('key_items', {}).get(k), dict):
                        p['key_items'][k]['cumulative_fell'] = True
                    stats['negative_quarter_kept'] += 1
            if not bad:
                continue
            # الطرح غير صالح: البنود اللي تراكميها نزل بتتشال، والباقي يفضل مشتق
            for k, ct, cb in bad:
                der['anchors'][k]['invalid'] = 'التراكمي نزل من %s إلى %s — الطرح غير صالح' % (cb, ct)
                der['anchors'][k]['value'] = None
                ki = (p.get('key_items') or {}).get(k)
                if isinstance(ki, dict):
                    ki['derived_value_rejected'] = ki.get('value')
                    ki['value'] = None
                    ki['status'] = 'unavailable'
                stats['item_rejected'] += 1
                log.append((t, p['period_end'], k, cb, ct))
            rev = ((p.get('key_items') or {}).get('revenue') or {}).get('value')
            if num(rev) is None:
                p['status'] = 'unavailable'
                p['unavailable_reason'] = 'التراكمي نزل — الربع مش مشتق ومحتاج الإفصاح'
                stats['period_unavailable'] += 1
            else:
                p['status'] = 'derived_partial'
                stats['period_partial'] += 1
    contaminate(data)
    json.dump(data, open(PATH, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    # طابور الإفصاح: كل ربع اترفض بيتسجل بسببه — إعادة عرض ≠ بيانات تالفة ≠ ترقيم أعمدة
    PRIORITY = ['EGAL', 'SWDY', 'MTIE', 'MFPC', 'ORWE', 'FAIT', 'MPCI', 'VLMRA']
    req = []
    for t, o in data.items():
        for p in o.get('periods') or []:
            if p.get('status') != 'unavailable':
                continue
            _cont = p.get('contaminated_from')
            a = ((p.get('derivation') or {}).get('anchors') or {}).get('revenue') or {}
            cb, ct = num(a.get('cumulative_before_period')), num(a.get('cumulative_to_period'))
            ratio = round(ct / cb, 4) if (cb and ct is not None) else None
            # هل الرقم اللي قبله يساوي إجمالي سنة مالية سابقة في نفس السلسلة؟
            prev_year_total = None
            y = str(p['period_end'])[:4]
            for q in o.get('periods') or []:
                if q.get('months') == 3 and str(q.get('period_end',''))[:4] == str(int(y) - 1):
                    v = ((q.get('key_items') or {}).get('revenue') or {}).get('value')
                    if num(v) is not None:
                        prev_year_total = round((prev_year_total or 0) + v, 2)
            if cb is not None and prev_year_total is not None and abs(cb - prev_year_total) <= 0.5:
                reason = 'period_mapping: العمود اللي قبله إجمالي سنة كاملة مش تراكمي نفس السنة'
            elif (o.get('restated_years') or []) and y in [str(x) for x in (o.get('restated_years') or [])]:
                reason = 'restatement: الأساس اتغير — يتقارن على أساس واحد'
            elif ratio is not None and ratio < 0.5:
                reason = 'needs_disclosure_large: نزل أكتر من النص — محتاج إفصاح لتحديد السبب (إعادة عرض أو عمودين مختلفين)، مش خطأ ترحيل'
            else:
                reason = 'needs_disclosure_small: نزل بنسبة صغيرة — محتاج إفصاح'
            if _cont and _cont != p['period_end']:
                reason = 'contaminated_follower: مش أصل التلوث — بيتشال مع سلسلة %s' % _cont
            HYP = {('EGAL','2023-12-31'): 'تغيير نطاق تجميع أو إعادة تصنيف بند كبير — النسبة 22% من التراكمي',
                   ('SWDY','2025-06-30'): 'العمود اللي قبله إجمالي سنة مش تراكمي نفس السنة — النسبة 0.8%',
                   ('MTIE','2024-09-30'): 'أرباع 2024 متعارضة أصلًا (أرباع متعاكسة) — إعادة عرض محتملة',
                   ('MFPC','2020-09-30'): 'إعادة عرض أو تغيير أساس في 2020 — النسبة 49%',
                   ('MFPC','2023-12-31'): 'إعادة عرض أو تغيير أساس في 2023 — النسبة 45%',
                   ('VLMRA','2022-09-30'): 'إعادة عرض أو تغيير نطاق — النسبة 47%'}
            req.append({'ticker': t, 'period_end': p['period_end'], 'cumulative_before': cb,
                        'cumulative_to': ct, 'ratio': ratio, 'reason_class': reason,
                        'likely_cause': HYP.get((t, p['period_end']), 'نزول بسيط — يحتمل خطأ ترحيل بين الأعمدة'),
                        'question_to_answer': 'هل الرقمين على نفس الأساس ولا أساسين؟ لو أساسين: إيه الفرق المسمّى (إعادة عرض/تغيير نطاق/إعادة تصنيف)؟ مش «إيه الرقم الصح» بس.',
                        'ask': 'إيراد الربع من الإفصاح المنشور نفسه (مش بالطرح)، مع تكلفة الإيراد والمجمل والتشغيلي والصافي لو متاحين',
                        'contaminated_from': _cont,
                        'priority': PRIORITY.index(t) if t in PRIORITY else 99})
    # أولوية أولى: حدود السنة المالية المفترضة — بتغيّر حدود الحساب كله مش رقمًا واحدًا
    fy_req = []
    FYC = {}
    try:
        FYC = json.load(open(os.path.join(BASE, 'fy_end_check.json'), encoding='utf-8')).get('tickers', {})
    except FileNotFoundError:
        pass
    for t, o in data.items():
        src = str(o.get('fiscal_year_end_source') or '')
        _f = FYC.get(t) or {}
        if _f.get('strength') == 'within_interval':
            fy_req.append({'ticker': t, 'kind': 'fiscal_year_end', 'assumed_end_month': o.get('fiscal_year_end_month'),
                           'stored_source': src,
                           'reason_class': 'fy_end_within_interval: السلسلة بتحصر الحد في فترة مش شهر — محتاج ترويسة الإفصاح',
                           'ask': 'ترويسة الإفصاح: الشهر اللي بتخلص فيه السنة المالية، وهل العمود اللي في الصفحة تراكمي من أول السنة المالية دي',
                           'priority': -1})
    pu_req = []
    for t, o in data.items():
        for p2 in o.get('periods') or []:
            if p2.get('column_kind') == 'period_unknown' and p2.get('months') == 3:
                pu_req.append({'ticker': t, 'period_end': p2['period_end'], 'kind': 'period_unknown',
                               'reason_class': 'period_unknown: طول الفترة مش معروف فالرقم ميدخلش أي مقارنة',
                               'ask': 'الفترة الفعلية للعمود (3 شهور؟ تراكمي؟ من تاريخ كام لتاريخ كام)',
                               'priority': 0})
    req = fy_req + pu_req + req
    req.sort(key=lambda r: (r['priority'], r['ticker'], str(r.get('period_end') or '')))
    json.dump({'at': '2026-12-09', 'count': len(req), 'fiscal_year_checks': len(fy_req), 'period_unknown': len(pu_req),
               'rule': 'الربع غير المتاح بيتجاب من الإفصاح، وميتسجلش خطأ بيانات إلا لو الإفصاح أثبت كده.',
               'requests': req},
              open(os.path.join(BASE, 'disclosure_requests.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('disclosure queue:', len(req))
    print('REPORT LINE: disclosure_direct=%d disclosure_rebuilt=%d inherited=%d disclosure_total=%d' % (
        sum(1 for t in (SM.get('rows') or {}).values() for v in t.values() if v == 'disclosure_direct'),
        sum(1 for t in (SM.get('rows') or {}).values() for v in t.values() if v == 'disclosure_rebuilt'),
        sum(1 for t in (SM.get('rows') or {}).values() for v in t.values() if v == 'inherited'),
        sum(1 for t in (SM.get('rows') or {}).values() for v in t.values() if v in ('disclosure_direct', 'disclosure_rebuilt'))))
    for r in req:
        print(' ', r['ticker'], r['period_end'], r['reason_class'], r['ratio'])
    print(dict(stats))
    print('rejected anchors:', len(log))
    for r in log[:40]:
        print(' ', r)
    # تحقق: صفر ربع مشتق بإيراد سالب أو صفر
    bad_rev = [(t, p['period_end'], p['status']) for t, o in data.items() for p in (o.get('periods') or [])
               if p.get('months') == 3 and p.get('status') in ('derived', 'derived_partial')
               and num(((p.get('key_items') or {}).get('revenue') or {}).get('value')) is not None
               and ((p['key_items']['revenue']['value']) <= 0)]
    print('derived with revenue <= 0:', len(bad_rev), bad_rev[:5])
    st = collections.Counter(p.get('status') for o in data.values() for p in (o.get('periods') or []))
    print('period statuses:', dict(st), 'sum', sum(st.values()))

if __name__ == '__main__':
    main()
