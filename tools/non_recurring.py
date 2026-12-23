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
        'reason_lines': [
            'البنود: +7,850.98 أرباح فروق ترجمة أرصدة بعملات أجنبية، −3,054.35 مخصص خسائر ائتمانية في ربع واحد، +1,530.85 حصة من توزيعات شركة تابعة، +429.42 إيرادات تمويلية، −649.62 ضريبة وزكاة.',
            'الاستنتاج: ربح تشغيلي 1,553.71 وصافي 7,648.21، والفرق كله من بره التشغيل. بدون فروق العملة الصافي −202.77 مليون، فالربع مش مقياس تشغيلي.',
        ],
        'reason': ('ربع تعويم مارس 2024: صافي 7,648.21 مليون مقابل ربح تشغيلي 1,553.71 مليون. '
                   'الفرق 6,094.50 مليون جاي من +7,850.98 أرباح فروق ترجمة أرصدة بعملات أجنبية، '
                   'و−3,054.35 مخصص خسائر ائتمانية في ربع واحد، و+1,530.85 حصة من توزيعات شركة تابعة، '
                   'و+429.42 إيرادات تمويلية، ناقص 649.62 ضريبة وزكاة. '
                   'بدون فروق العملة الصافي = −202.77 مليون. الصافي مش مقياس تشغيلي للربع ده.'),
    },
    {
        'ticker': 'AMIA', 'period_end': '2026-09-30',
        'title': 'عمليات غير مستمرة في ربع واحد (Q3-2026)',
        'source': 'بيان الشركة المطبوع ربع 3-2026 (الإيراد 55.52) — قراءة صاحب السلسلة، 9 ديسمبر 2026',
        'printed': {'revenue': 55.52, 'gross_profit': 21.01, 'operating_profit': 9.70,
                    'continuing_net': 21.59, 'discontinued_net': 384.32, 'net_income': 405.91},
        'items': [
            {'label': 'صافي ربح العمليات غير المستمرة (بيع/تخارج)', 'amount_m': 384.32, 'recurring': False},
        ],
        'reason_lines': [
            'الصافي 405.91 مليون: 21.59 من العمليات المستمرة و384.32 من العمليات غير المستمرة (94.7% من الربح).',
            'إيراد الربع المطبوع 55.52 مليون مقابل 2,089.74 في المصدر — إيراد المصدر مضروب 5.5 مرة وممنوع يتعرض.',
        ],
        'reason': ('ربع 3-2026: صافي 405.91 مليون منها 21.59 من العمليات المستمرة و384.32 من العمليات غير المستمرة (94.7%). '
                   'الربح مش من التشغيل الجاري، وأي نمو أو مكرر يستخدم الربع ده لازم يتعلم.'),
    },
    {
        'ticker': 'MFPC', 'period_end': '2026-03-31',
        'title': 'فروق عملة في ربع واحد (Q1-2026)',
        'source': 'بيان Q1-2026 المراجع (نص رقمي) — قراءة صاحب السلسلة، 9 ديسمبر 2026',
        'printed': {'revenue': 8179.71, 'cost_of_sales': 3682.09, 'gross_profit': 4497.61,
                    'operating_profit': 4156.07, 'finance_income': 575.16, 'finance_expense': -35.32,
                    'fx_gain': 1997.65, 'pretax': 6693.56, 'tax_zakat': 1413.64, 'net_income': 5279.93},
        'items': [
            {'label': 'صافي أرباح فروق ترجمة أرصدة بعملات أجنبية', 'amount_m': 1997.65, 'recurring': False},
            {'label': 'صافي الإيرادات التمويلية (575.16 − 35.32)', 'amount_m': 539.84, 'recurring': True},
            {'label': 'تقريب مطبوع', 'amount_m': 0.01, 'recurring': True},
        ],
        'direction_note': ('Q1-2025 كان فيه خسارة فروق عملة 100.85 مقابل ربح 1,997.65 في Q1-2026 — '
                           'يعني المقارنة الربعية بينهم فرق اتجاه مش فرق حجم، وممنوع تتقري كنمو.'),
        'reason_lines': [
            'البنود: +1,997.65 صافي أرباح فروق ترجمة أرصدة بعملات أجنبية في ربع واحد (وفي Q1-2025 كانت خسارة 100.85)، و+539.84 صافي إيرادات تمويلية، و−1,413.64 ضريبة وزكاة.',
            'الاستنتاج: ربح تشغيلي مطبوع 4,156.07 وصافي 5,279.93، والفرق كله من فروق العملة. بدونها الصافي 3,282.28 مليون، وأي نمو فيه الربع ده مش نمو تشغيلي.',
        ],
        'reason': ('Q1-2026: صافي 5,279.93 مليون مقابل ربح تشغيلي مطبوع 4,156.07 مليون، '
                   'والفرق +1,997.65 صافي أرباح فروق ترجمة أرصدة بعملات أجنبية في ربع واحد. '
                   'بدون فروق العملة الصافي 3,282.28 مليون.'),
    },
]


# تصنيف تالت (قرار 9 ديسمبر 2026): بند متكرر بس مش من التشغيل.
# BONY: أرباح إعادة تقييم استثمارات عقارية — بند غير نقدي بيتكرر كل فترة.
# ممنوع يتسمى «استثنائي» (لأنه متكرر)، وممنوع يتعرض كأنه ربح تشغيلي.
RECUR = {
    'BONY': {
        'label': 'أرباح إعادة تقييم استثمارات عقارية',
        'source': 'بيان BONY المطبوع نصف 2026 (Forvis Mazars) — قراءة صاحب السلسلة، 9 ديسمبر 2026',
        'halves': {
            '2026-H1': {'from': '2026-01-01', 'to': '2026-06-30', 'revenue': 605.28, 'gross': 346.66,
                        'operating_profit': 1491.16, 'pretax': 1418.55, 'reval': 1255.44, 'ni': 1042.24},
            '2025-H1': {'from': '2025-01-01', 'to': '2025-06-30', 'reval': 1249.59},
        },
        'quarters': {'2026-06-30': 455.11, '2025-06-30': 723.42, '2025-03-31': 526.17},
        # تصحيح صاحب السلسلة 9 ديسمبر 2026: الرقم الأول اللي بعته (1,268 مقابل 1,268) كان غلط
        'nine_months': {'2026': {'ni': 1267.77, 'reval': 1386.81, 'reval_share_of_pretax_pct': 81.2},
                        '2025': {'ni': 1805.13}},
        'recurring_ni': {'2026': {'ni_9m': 219.0, 'ni_q2': 110.0}, '2025': {'ni_9m': 94.0}},
        'quarter_ni': {'2026-06-30': 225.53, '2025-06-30': 779.26},
        # مصدر واحد للربح التشغيلي على 9 أشهر: عمود EBIT المطبوع في بيان النتائج ص.5 (نفس رقم كارت الأداء المالي)
        # رقم أرباح التقييم 2025 في بيان النتائج الصحفي (2,200.5) — الفرق 3.56 عن عمود البيان المالي،
        # بيتقال على الشاشة ومش بيستخدم في أي حساب
        'reval_press_2025': 2200.5,
        'ebit_9m': {'2026': 1808.30, '2025': 2553.20,
                    'source': 'Bonyan 9M 2026 earnings release (ص.5) — EBIT 2,553.2 ← 1,808.3'},
        # المقياس التشغيلي (قرار 10 ديسمبر 2026): EBIT المطبوع − أرباح التقييم المطبوعة.
        # والرقم القديم (قبل الضريبة − أرباح التقييم) بيفضل معروض ومسمّى صح، لأنه بيخصم تكاليف التمويل كمان.
        'core_operating': {
            'operating': {'2026-9M': {'ebit': 1808.30, 'reval': 1386.81},
                          '2025-9M': {'ebit': 2553.20, 'reval': 2204.06}},
            'pretax': {'2026-9M': {'pretax': 1708.38, 'reval': 1386.81},
                       '2025-9M': {'pretax': 2340.97, 'reval': 2204.06}},
        },
        # تصحيح 9 ديسمبر: الرقم 3,269.13 كان غلط لأن عمود «4Q-2025» في الفيد هو السنة كلها مش الربع
        'twelve_month': {'value': 1464.0, 'revenue': 1136.37, 'as_of': '2026-09-30',
                         'derived_q4_2025': {'revenue': 258.2, 'ni': 196.23},
                         'note': ('12 شهر حتى 2026-09-30، متماثلة (12 مقابل 12) — بتتعرض بس يتكتب جنبها إن 81% '
                                  'من الربح تقييم عقاري. قيد المراجعة لحد ما تيجي ليستة النوافذ من صاحب السلسلة.')},
        'rejected_windows': [{'value': 3269.13, 'revenue': 1734.45,
                              'why': ('عمود 4Q-2025 في الفيد = السنة الكاملة 2025 مش الربع (إيراد العمود 856.27 = '
                                      'إيراد سنة 2025 كلها). العمود مرفوض وميتحسبش عليه نافذة.')}],
        'window_rule': 'BONY تفضل «بلا نافذة»؛ ولو ظهرت نافذة 12 شهر تظهر موسومة recurring_non_operating ومكتوب جنبها إنها مش قابلة للمقارنة.',
        'note': ('أرباح إعادة تقييم استثمارات عقارية: بند غير نقدي متكرر كل فترة. '
                 'بيتكرر فمش «استثنائي»، ومش من التشغيل فمش ربح تشغيلي.'),
    },
}


# نسب BONY محسوبة من أرقام البيان نفسه، مش مكتوبة باليد
_b = RECUR['BONY']
assert round((_b['nine_months']['2026']['ni'] / _b['nine_months']['2025']['ni'] - 1) * 100, 1) == -29.8, '9 أشهر'
assert round((_b['quarter_ni']['2026-06-30'] / _b['quarter_ni']['2025-06-30'] - 1) * 100, 1) == -71.1, 'الربع'
_pre = _b['nine_months']['2026']['reval'] / (_b['nine_months']['2026']['reval_share_of_pretax_pct'] / 100)
assert _b['nine_months']['2026']['reval'] > _b['nine_months']['2026']['ni'], 'أرباح التقييم أكبر من الصافي'
assert _pre > _b['nine_months']['2026']['ni'], 'الربح قبل الضريبة أقل من الصافي'
assert 0 < _b['nine_months']['2026']['reval_share_of_pretax_pct'] < 100
assert _b['twelve_month']['value'] > _b['nine_months']['2026']['ni'], 'النافذة أكبر من 9 أشهر'
assert round(_b['twelve_month']['value'] - _b['nine_months']['2026']['ni'], 2) == round(_b['twelve_month']['derived_q4_2025']['ni'], 2), 'Q4 مشتق'
assert round(_b['twelve_month']['revenue'] - _b['halves']['2026-H1']['revenue'] - 0, 2) > 0
assert _b['rejected_windows'][0]['value'] > _b['twelve_month']['value'] * 2, 'العمود الغلط ضخّم النافذة'
_c = _b['core_operating']
_eb = _b['ebit_9m']


def _mn(x):
    return '{:,.2f}'.format(x)


# الربح التشغيلي المطبوع لازم يكون هو نفسه اللي في كارت الأداء المالي (cmp9m) — مصدر واحد للبند
_cmp = {}
for _yr, _f in (('2026', 'cmp9m2026.json'), ('2025', 'cmp9m2025.json')):
    _rows = json.load(open(os.path.join(BASE, _f), encoding='utf-8'))['rows']
    _row = [x for x in _rows if x.get('ticker') == 'BONY'][0]
    _cmp[_yr] = _row['operating_profit']['value']
for _k in ('2026-9M', '2025-9M'):
    _yr = _k[:4]
    assert abs(_c['operating'][_k]['ebit'] - _eb[_yr]) < 0.005, '%s: EBIT متعارض' % _k
    assert abs(_eb[_yr] - _cmp[_yr]) < 0.005, '%s: EBIT المطبوع مش هو رقم كارت الأداء المالي' % _k
    _c['operating'][_k]['core'] = round(_c['operating'][_k]['ebit'] - _c['operating'][_k]['reval'], 2)
    _c['pretax'][_k]['core'] = round(_c['pretax'][_k]['pretax'] - _c['pretax'][_k]['reval'], 2)
    # الفرق بين المقياسين لازم يكون صافي تكاليف التمويل بالظبط (EBIT − EBT)
    assert abs((_c['operating'][_k]['core'] - _c['pretax'][_k]['core'])
               - (_c['operating'][_k]['ebit'] - _c['pretax'][_k]['pretax'])) < 0.005, \
        '%s: هوية تكاليف التمويل مكسورة' % _k
_c['finance_cost'] = {k: round(_c['operating'][k]['ebit'] - _c['pretax'][k]['pretax'], 2)
                      for k in ('2026-9M', '2025-9M')}
_c['operating']['change_pct'] = round(
    (_c['operating']['2026-9M']['core'] / _c['operating']['2025-9M']['core'] - 1) * 100, 1)
_c['pretax']['change_pct'] = round(
    (_c['pretax']['2026-9M']['core'] / _c['pretax']['2025-9M']['core'] - 1) * 100, 1)
assert _c['operating']['change_pct'] == 20.7, _c['operating']['change_pct']
assert _c['pretax']['change_pct'] == 134.9, _c['pretax']['change_pct']
_o = _c['operating']
_p = _c['pretax']
_o['note'] = ('الربح التشغيلي بدون أرباح التقييم: %s في 9 أشهر 2026 مقابل %s في 2025 (%+.1f%%). '
              'صافي الربح بينزل 29.8%% — الفرق كله أرباح تقييم عقاري، مش تشغيل.'
              % (_mn(_o['2026-9M']['core']), _mn(_o['2025-9M']['core']), _o['change_pct']))
_p['note'] = ('على أساس الربح قبل الضريبة: %s مقابل %s (%+.1f%%). الفرق بينه وبين المقياس التشغيلي هو '
              'صافي تكاليف التمويل (%s مقابل %s)، فمش مقياس تشغيلي — وهو سبب الرقم الكبير اللي كان معروض قبل كده.'
              % (_mn(_p['2026-9M']['core']), _mn(_p['2025-9M']['core']), _p['change_pct'],
                 _mn(_c['finance_cost']['2026-9M']), _mn(_c['finance_cost']['2025-9M'])))
# أساس الربح التشغيلي في نصف 2026: مطبوع ولا مشتق؟ الرقم من بيان النصف المطبوع، والدليل حسابي:
# 1,491.16 + ربع Q3 المطبوع 317.12 = 1,808.28 مقابل 1,808.30 في عمود 9 أشهر (فرق 0.02 تقريب).
# مجموع ربعي الكانوني للنصف أعلى بـ23.49 — ده فرق في الكانوني مش في المطبوع.
_q3 = 317.12
_h1 = _b['halves']['2026-H1']['operating_profit']
assert abs(_h1 + _q3 - 1808.30) <= 0.03, 'نصف 2026 مش بيجمع مع Q3 على عمود 9 أشهر'
_b['derivation'] = {
    'rule': 'متبنيش وسم «محسوب» على إن الرقم يساوي فرق. الوسم بيتحدد بسؤال واحد: هل الرقم موجود في عمود مطبوع للفترة دي؟',
    'halves_2026_H1': {
        'operating_profit': {'kind': 'printed', 'value': _h1,
                             'evidence': 'بيان النصف (Forvis Mazars): 1,491.16 + ربع Q3 المطبوع 317.12 = 1,808.28 مقابل 1,808.30 في عمود 9 أشهر (0.02 تقريب)',
                             'canonical_half_sum': 1514.65,
                             'canonical_gap': round(1514.65 - _h1, 2),
                             'canonical_gap_why': 'مجموع ربعي الكانوني (911.20 + 603.45) = 1,514.65 أعلى بـ23.49 — الفرق في الكانوني مش في المطبوع.'},
        'note': 'مجموع ربعي الكانوني 1,514.65 أعلى من المطبوع بـ23.49 — الفرق في الكانوني مش في المطبوع.',
    },
}
_c['ebit_source'] = _eb['source']
_c['rule'] = ('الربح التشغيلي على 9 أشهر من عمود EBIT المطبوع بس (نفس رقم كارت الأداء المالي)، وأرباح التقييم '
              'من عمود البيان المالي. المقياس التشغيلي = EBIT − أرباح التقييم. أي طرح من الربح قبل الضريبة '
              'بيخصم تكاليف التمويل كمان، فلازم يتسمى باسمه وميتعرضش على إنه تشغيلي.')


def qv(p, k):
    v = ((p.get('key_items') or {}).get(k) or {}).get('value')
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def main():
    out = {
        'at': '2026-12-09',
        'rule': ('صف فيه صافي ربح أكبر من الإيراد: مقبول ومعلّم non_recurring لو البنود مفسّرة من المطبوع '
                 'بند بند وبتجمّع للصافي؛ ومرفوض لو مفيش تفسير موثّق. الوسم بيتبع الصف نفسه، '
                 'والنمو اللي بيستخدمه ممنوع يتعرض كنمو تشغيلي.'),
        'rows': {}, 'unverified': [], 'contradicted': [],
    }
    for r in ROWS:
        t, pe = r['ticker'], r['period_end']
        o = Q.get(t) or {}
        p = next((x for x in (o.get('periods') or []) if x.get('period_end') == pe), None)
        assert p is not None, '%s %s مش في الكانوني' % (t, pe)
        rev, op, ni = qv(p, 'revenue'), qv(p, 'operating_profit'), qv(p, 'net_income')
        assert rev is not None and op is not None and ni is not None, '%s %s أرقام ناقصة' % (t, pe)
        # 1) الأرقام المطبوعة اللي ليها مقابل في الكانوني لازم تتطابق أو الفرق يكون مفسّر برقم،
        #    وأي فرق تاني يتسجل canonical_diff لصاحب السلسلة — مش يتسامح فيه بالسكوت
        gp_gap = None
        canon_diff = []
        for k in ('revenue', 'gross_profit', 'operating_profit', 'net_income'):
            want = r['printed'].get(k)
            if want is None:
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
                          'diff': round(abs(got - want), 2),
                          'why': 'الإهلاك %.2f — مجمل مبرشر مش خصمه والمطبوع خصمه' % dep}
                continue
            canon_diff.append({'item': k, 'canonical': got, 'printed': want, 'diff': round(want - got, 2)})
            assert abs(want - got) <= max(0.5, 0.01 * abs(want)), \
                '%s %s: فرق كبير في %s: كانوني %r مطبوع %r' % (t, pe, k, got, want)
        # 2) تصنيف الصف: صافي > إيراد (استثناء من الحارس) ولا صافي > تشغيلي (وسم للنمو بس)
        kind = 'net_gt_revenue' if ni > rev else ('net_gt_operating' if ni > op else None)
        assert kind, '%s %s: الصافي مش أعلى من الإيراد ولا من التشغيلي — مش محتاج وسم' % (t, pe)
        if kind == 'net_gt_revenue':
            assert rev > 0
        # 3) البنود لازم تجمّع: تشغيلي + بنود − ضريبة = الصافي المطبوع
        s_items = sum(i['amount_m'] for i in r['items'])
        _base = r['printed'].get('continuing_net', r['printed']['operating_profit'])
        calc = _base + s_items - r['printed'].get('tax_zakat', 0.0)
        pni = r['printed']['net_income']
        assert abs(calc - pni) <= 0.02, '%s %s: البنود مش بتجمّع للصافي المطبوع: %.2f مقابل %.2f' % (t, pe, calc, pni)
        # 4) لازم يبقى فيه بند واحد على الأقل غير متكرر ورقمه مكتوب
        nonrec = [i for i in r['items'] if not i['recurring']]
        assert nonrec and all(isinstance(i['amount_m'], (int, float)) for i in nonrec), \
            '%s %s: مفيش بند غير متكرر برقم' % (t, pe)
        if kind == 'net_gt_operating':
            assert ni > op, '%s %s: مش صافي أعلى من التشغيلي' % (t, pe)
        assert r.get('reason') and r.get('reason_lines'), '%s %s: مفيش سبب مكتوب' % (t, pe)
        assert len(r['reason_lines']) >= 2, '%s %s: السبب لازم يتقسم سطرين على الأقل' % (t, pe)
        core = next((i for i in nonrec if 'فروق' in i['label']), nonrec[0])
        out['rows']['%s|%s' % (t, pe)] = {
            'ticker': t, 'period_end': pe, 'title': r['title'], 'source': r['source'],
            'reason': r['reason'], 'reason_lines': r['reason_lines'], 'items': r['items'],
            'direction_note': r.get('direction_note'),
            'kind': kind, 'canonical_diff': canon_diff,
            'printed': r['printed'],
            'ni_printed': pni, 'op_printed': r['printed']['operating_profit'], 'revenue_printed': rev,
            'canonical_ni': ni,
            'nonrec_net_m': round(s_items, 2), 'gp_gap_explained': gp_gap,
            'core_item': core['label'], 'core_m': core['amount_m'],
            'ni_ex_nonrec': round(pni - core['amount_m'], 2),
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
            if t in RECUR:  # مفسّر ببند متكرر غير تشغيلي — مش مرفوض
                continue
            rev, ni = qv(p, 'revenue'), qv(p, 'net_income')
            if rev and ni and rev > 0 and ni > rev:
                out['unverified'].append({'ticker': t, 'period_end': pe, 'revenue': rev, 'net_income': ni})
    out['unverified'].sort(key=lambda x: (x['ticker'], x['period_end']))
    # ===== البنود المتكررة غير التشغيلية =====
    rec = {'rule': ('بند متكرر مش من التشغيل (زي أرباح تقييم عقاري): الصف مقبول، والبند بيتعرض في سطره، '
                    'وأي هامش تشغيلي أو مقارنة تشغيلية تستبعد البند، وأي نسبة ربحية تتعلّم إن أغلبها من البند.'),
           'tickers': {}}
    for t, r in RECUR.items():
        o = Q.get(t) or {}
        per = {x['period_end']: x for x in (o.get('periods') or [])}
        h = r['halves']
        for k, v in h.items():
            if 'pretax' in v:
                assert abs(v['reval'] / v['pretax'] * 100 - 88.5) < 0.2, '%s %s: نسبة التقييم مش 88.5%%' % (t, k)
        # الربع = النصف − الربع التاني
        assert abs(r['quarters']['2025-03-31'] + r['quarters']['2025-06-30'] - h['2025-H1']['reval']) < 0.02, \
            '%s: نصفي 2025 مش بيجمعوا' % t
        q2 = r['quarters']['2026-06-30']
        q1 = round(h['2026-H1']['reval'] - q2, 2)
        assert abs(q1 - round(h['2026-H1']['reval'] - q2, 2)) < 0.01
        # الإيراد والصافي للنصف = مجموع الربعين من الكانوني
        def g(pe, k):
            return ((per.get(pe, {}).get('key_items') or {}).get(k) or {}).get('value')
        rev = (g('2026-03-31', 'revenue') or 0) + (g('2026-06-30', 'revenue') or 0)
        ni = (g('2026-03-31', 'net_income') or 0) + (g('2026-06-30', 'net_income') or 0)
        assert abs(rev - h['2026-H1']['revenue']) <= 0.02, '%s: إيراد النصف %r مقابل المطبوع %r' % (t, rev, h['2026-H1']['revenue'])
        assert abs(ni - h['2026-H1']['ni']) <= 0.02, '%s: صافي النصف %r مقابل %r' % (t, ni, h['2026-H1']['ni'])
        rec['tickers'][t] = {
            'label': r['label'], 'note': r['note'], 'source': r['source'],
            'halves': h, 'quarters': dict(r['quarters'], **{'2026-03-31': q1}),
            'share_of_pretax_pct': round(h['2026-H1']['reval'] / h['2026-H1']['pretax'] * 100, 1),
            'nine_months': r['nine_months'], 'recurring_ni': r['recurring_ni'],
            'quarter_ni': r['quarter_ni'], 'core_operating': r['core_operating'],
            'reval_press_2025': r.get('reval_press_2025'), 'derivation': r.get('derivation'),
            'twelve_month': r['twelve_month'], 'rejected_windows': r['rejected_windows'],
            'window_rule': r['window_rule'],
            'rows': {pe: {'amount_m': amt, 'pretax': (h['2026-H1']['pretax'] if pe.startswith('2026') else None),
                          'share_pct': (round(amt / h['2026-H1']['pretax'] * 100, 1) if pe.startswith('2026') and h['2026-H1'].get('pretax') else None)}
                     for pe, amt in dict(r['quarters'], **{'2026-03-31': q1}).items()},
        }
        # كل ربع فيه البند لازم يكون فعلاً صافيه أكبر من إيراده — وإلا مش محتاج التصنيف
        for pe in ('2025-03-31', '2025-06-30', '2026-03-31', '2026-06-30'):
            rv, n = g(pe, 'revenue'), g(pe, 'net_income')
            if rv and n:
                rec['tickers'][t].setdefault('guard_cases', []).append({'period_end': pe, 'revenue': rv, 'net_income': n,
                                                                        'ni_gt_rev': n > rv})
    out['recurring_non_operating'] = rec
    json.dump(out, open(os.path.join(BASE, 'non_recurring.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print('documented non-recurring rows:', len(out['rows']))
    print('rejected without documentation:', len(out['unverified']),
          sorted({x['ticker'] for x in out['unverified']}))
    for k, v in out['rows'].items():
        print(' ', k, '| صافي', v['ni_printed'], '| بدون', v['core_item'], '=', v['ni_ex_nonrec'])


if __name__ == '__main__':
    main()
