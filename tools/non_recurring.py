"""سجل البنود غير المتكررة — أساسه البيان المراجع نفسه، مش الفرق بين رقمين.

قرار 9 ديسمبر 2026 (بعد MFPC 2024-03-31): «صافي الربح أكبر من الإيراد» مش تناقض دايماً.
- لو البند مفسّر من المطبوع بند بند ⇒ الصف **مقبول** ومعلّم non_recurring، وأي نمو أو تقييم
  بيستخدمه لازم يظهر على الشاشة «فيه بند غير متكرر» وممنوع يتعرض كنمو تشغيلي.
- لو مفيش تفسير موثّق ⇒ الصف **مرفوض** زي ما هو (BONY).
الفرق بين الرقمين لوحده ميثبتش حاجة: لازم كل بند ورقمه من البيان.

كل صف هنا بيتحقق منه حسابياً قبل ما يتكتب: البنود لازم تجمّع للصافي المطبوع،
والصافي لازم يكون فعلاً أكبر من الإيراد (وإلا مكنش محتاج استثناء)، والإيراد لازم يطابق الكانوني.
"""
import json, os

BASE = os.path.join(os.path.dirname(__file__), '..', 'p', '7720a1c09b6aea13dc735626')
Q = json.load(open(os.path.join(BASE, 'quarterly_all.json'), encoding='utf-8'))

TOL = 0.05  # مليون — التقريب المطبوع

# كل بند: (الاسم زي ما هو في البيان، القيمة بالمليون، متكرر؟)
ROWS = [
    {
        'ticker': 'MFPC', 'period_end': '2024-03-31',
        'title': 'ربع تعويم مارس 2024',
        'source': 'البيان المراجع ص7–8 (قراءة صاحب السلسلة، 9 ديسمبر 2026)',
        'printed': {'revenue': 4796.73, 'gross_profit': 2139.73, 'operating_profit': 1553.71,
                    'net_income': 7648.21, 'tax_zakat': 649.62},
        'items': [
            {'label': 'أرباح فروق ترجمة أرصدة بعملات أجنبية', 'amount_m': 7850.98, 'recurring': False},
            {'label': 'مخصص خسائر ائتمانية (في ربع واحد)', 'amount_m': -3054.35, 'recurring': False},
            {'label': 'حصة من توزيعات شركة تابعة', 'amount_m': 1530.85, 'recurring': False},
            {'label': 'إيرادات تمويلية', 'amount_m': 429.42, 'recurring': False},
            {'label': 'بنود أخرى لم تُفصّل في الملخص', 'amount_m': -12.79, 'recurring': False},
        ],
        'reason': ('ربع تعويم مارس 2024: صافي 7,648.21 مليون مقابل ربح تشغيلي 1,553.71 مليون. '
                   'الفرق 6,094.50 مليون جاي من +7,850.98 أرباح فروق ترجمة أرصدة بعملات أجنبية، '
                   'و−3,054.35 مخصص خسائر ائتمانية في ربع واحد، و+1,530.85 حصة من توزيعات شركة تابعة، '
                   'و+429.42 إيرادات تمويلية، ناقص 649.62 ضريبة وزكاة. '
                   'بدون فروق العملة الصافي = −202.77 مليون. الصافي مش مقياس تشغيلي للربع ده.'),
    },
]


def qv(p, k):
    v = ((p.get('key_items') or {}).get(k) or {}).get('value')
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def main():
    out = {
        'at': '2026-12-09',
        'rule': ('صف فيه صافي ربح أكبر من الإيراد: مقبول ومعلّم non_recurring لو البنود مفسّرة من المطبوع '
                 'بند بند وبتجمّع للصافي؛ ومرفوض لو مفيش تفسير موثّق. الوسم بيتبع الصف نفسه، '
                 'والنمو اللي بيستخدمه ممنوع يتعرض كنمو تشغيلي.'),
        'rows': {}, 'rejected_undocumented': [],
    }
    for r in ROWS:
        t, pe = r['ticker'], r['period_end']
        o = Q.get(t) or {}
        p = next((x for x in (o.get('periods') or []) if x.get('period_end') == pe), None)
        assert p is not None, '%s %s مش في الكانوني' % (t, pe)
        rev, op, ni = qv(p, 'revenue'), qv(p, 'operating_profit'), qv(p, 'net_income')
        assert rev is not None and op is not None and ni is not None, '%s %s أرقام ناقصة' % (t, pe)
        # 1) الأرقام المطبوعة لازم تطابق الكانوني (مصدر واحد للرقم)، والفرق لو موجود لازم يكون مفسّر برقم
        gp_gap = None
        for k, want in r['printed'].items():
            if k == 'tax_zakat':
                continue
            got = qv(p, k)
            assert got is not None, '%s %s: %s ناقص في الكانوني' % (t, pe, k)
            if abs(got - want) <= TOL:
                continue
            if k == 'gross_profit':
                # مبرشر مش بيخصم الإهلاك من المجمل، والمطبوع بيخصمه — الفرق لازم يساوي الإهلاك بالظبط
                dep = abs(p.get('depreciation_m') or 0)
                assert dep > 0 and abs(abs(got - want) - dep) <= TOL, \
                    '%s %s: فرق المجمل %.2f مش مفسّر بالإهلاك %.2f' % (t, pe, abs(got - want), dep)
                gp_gap = {'mubasher_gross': got, 'printed_gross': want,
                          'diff': round(abs(got - want), 2), 'why': 'الإهلاك %.2f — مجمل مبرشر مش خصمه والمطبوع خصمه' % dep}
                continue
            raise AssertionError('%s %s: %s في الكانوني %r ومطبوع %r' % (t, pe, k, got, want))
        # 2) الصافي لازم يكون أكبر من الإيراد فعلاً — وإلا مش محتاج استثناء
        assert rev > 0 and ni > rev, '%s %s: الصافي مش أكبر من الإيراد — الصف مش محتاج استثناء' % (t, pe)
        # 3) البنود لازم تجمّع: تشغيلي + بنود − ضريبة = الصافي المطبوع
        s_items = sum(i['amount_m'] for i in r['items'])
        calc = op + s_items - r['printed']['tax_zakat']
        assert abs(calc - ni) <= TOL, '%s %s: البنود مش بتجمّع للصافي: %.2f مقابل %.2f' % (t, pe, calc, ni)
        # 4) لازم يبقى فيه بند واحد على الأقل غير متكرر ورقمه مكتوب
        nonrec = [i for i in r['items'] if not i['recurring']]
        assert nonrec and all(isinstance(i['amount_m'], (int, float)) for i in nonrec), \
            '%s %s: مفيش بند غير متكرر برقم' % (t, pe)
        assert r.get('reason'), '%s %s: مفيش سبب مكتوب' % (t, pe)
        core = next(i for i in nonrec if i['label'].startswith('أرباح فروق'))
        out['rows']['%s|%s' % (t, pe)] = {
            'ticker': t, 'period_end': pe, 'title': r['title'], 'source': r['source'],
            'reason': r['reason'], 'items': r['items'],
            'printed': r['printed'],
            'ni_printed': ni, 'op_printed': op, 'revenue_printed': rev,
            'nonrec_net_m': round(s_items, 2), 'gp_gap_explained': gp_gap,
            'core_item': core['label'], 'core_m': core['amount_m'],
            'ni_ex_nonrec': round(ni - core['amount_m'], 2),
        }
    # كل صف مرفوض لازم يظهر هنا بسبب — مش يسكت
    banks = {'COMI', 'BQDC', 'HDBK', 'CANA', 'ADIB', 'CIEB', 'EXPA', 'SAUD', 'UBEE', 'FAIT', 'QNBE', 'EGBE', 'FAITA'}
    for t, o in Q.items():
        if str(t).startswith('__') or t in banks:
            continue
        for p in (o.get('periods') or []):
            pe = p.get('period_end')
            if ('%s|%s' % (t, pe)) in out['rows']:
                continue
            rev, ni = qv(p, 'revenue'), qv(p, 'net_income')
            if rev and ni and rev > 0 and ni > rev:
                out['rejected_undocumented'].append({'ticker': t, 'period_end': pe, 'revenue': rev, 'net_income': ni})
    out['rejected_undocumented'].sort(key=lambda x: (x['ticker'], x['period_end']))
    json.dump(out, open(os.path.join(BASE, 'non_recurring.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print('documented non-recurring rows:', len(out['rows']))
    print('rejected without documentation:', len(out['rejected_undocumented']),
          sorted({x['ticker'] for x in out['rejected_undocumented']}))
    for k, v in out['rows'].items():
        print(' ', k, '| صافي', v['ni_printed'], '| بدون', v['core_item'], '=', v['ni_ex_nonrec'])


if __name__ == '__main__':
    main()
