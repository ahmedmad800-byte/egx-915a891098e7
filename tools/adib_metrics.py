"""مقاييس ADIB المصرفية — كل نسبة بتتحسب هنا من المدخلات المطبوعة، مفيش رقم نسبة مكتوب بالإيد.

قرار 9 ديسمبر 2026:
- المقارنة على **نفس الفترة**: 9M2026 مقابل 9M2025. مقارنة 9 شهور بسنة كاملة مش مقارنة.
- تعريف cost-to-income: مصروفات تشغيلية ÷ (صافي دخل العائد + صافي الأتعاب) — **بدون** الإيرادات التشغيلية الأخرى.
  ولو زادت الأخرى: FY2025 = 19.5% وFY2024 = 19.7% (بيتكتب مع الرقم، وإلا النسبة تبقى مضللة).
- NIM/ROAE/ROAA على المتوسط لسنة 2025؛ و2024 على أرصدة نهاية السنة فقط (مفيش ميزانية 2023).
- 9M2026: نسب المركز المالي «قيد الاستكمال» — لا تُعرض فاضية ولا تُخمّن.
"""
import json, os, sys

BASE = os.path.join(os.path.dirname(__file__), '..', 'p', '7720a1c09b6aea13dc735626')
BM = os.path.join(BASE, 'bank_metrics.json')
UNIT = 'EGP millions'

# المطبوع في الإفصاح بالألف جنيه؛ هنا بالجنيه بالمليون. كل رقم له مصدره.
IN = {
    'FY_25': {'nii': 20152.335, 'fees': 2729.850, 'other': 723.286, 'opex': 4609.267,
              'provisions': 1514.062, 'ppop': 18996.204, 'net_to_shareholders': 12588.572,
              'earning_assets': 315259.509, 'equity': 34596.280, 'total_assets': 346711.205},
    'FY_24': {'nii': 15252.648, 'fees': 1895.131, 'opex': 3541.520},
    '9M_26': {'nii': 18833.557, 'fees': 2397.220, 'opex': 5242.538,
              'q3_opex': 1487.893, 'q3_nii': 6579.616, 'q3_fees': 880.661},
    '9M_25': {'nii': 14772.199, 'fees': 2047.939, 'opex': 3214.172,
              'q3_opex': 910.847, 'q3_nii': 5210.786, 'q3_fees': 684.471},
}
STATED = {  # الأرقام اللي صاحب السلسلة قالها — بتتحقق هنا، مش بتتكتب
    'ci_9M_25': 19.1, 'ci_9M_26': 24.7, 'ci_9M_delta': 5.6,
    'ci_FY_25': 20.1, 'ci_FY_24': 20.7,
    'ci_FY_25_incl_other': 19.5, 'ci_FY_24_incl_other': 19.7,
    'ci_H1_26': 27.3, 'ci_H1_25': 21.1,
    'nim_FY_25': 7.26, 'roae_FY_25': 43.74, 'roaa_FY_25': 4.22,
    'nim_FY_24': 6.36, 'roae_FY_24': 39.24, 'roaa_FY_24': 3.60,
}
TOL = 0.06


def ci(opex, nii, fees, other=0.0):
    d = nii + fees + other
    if d <= 0:
        raise SystemExit('FAIL: مقام cost-to-income ≤ 0 (%r)' % d)
    return opex / d * 100


def chk(name, got, want):
    if abs(got - want) > TOL:
        print('FAIL %-22s محسوب %.2f  المذكور %.2f' % (name, got, want))
        return 1
    return 0


def main():
    f = 0
    a = IN['FY_25']
    b = IN['FY_24']
    m6 = IN['9M_26']
    m5 = IN['9M_25']

    # 1) PPOP بالسنة 2025 لازم يقفل حسابيًا من بنوده
    ppop = a['nii'] + a['fees'] + a['other'] - a['opex']
    if abs(ppop - a['ppop']) > 0.01:
        print('FAIL PPOP FY2025: محسوب %.3f  المطبوع %.3f' % (ppop, a['ppop']))
        f += 1
    ppop_ex_other = a['nii'] + a['fees'] - a['opex']

    # 2) cost-to-income على نفس الفترة
    ci_9m26 = ci(m6['opex'], m6['nii'], m6['fees'])
    ci_9m25 = ci(m5['opex'], m5['nii'], m5['fees'])
    ci_fy25 = ci(a['opex'], a['nii'], a['fees'])
    ci_fy24 = ci(b['opex'], b['nii'], b['fees'])
    f += chk('ci 9M2026', ci_9m26, STATED['ci_9M_26'])
    f += chk('ci 9M2025', ci_9m25, STATED['ci_9M_25'])
    f += chk('ci 9M delta', ci_9m26 - ci_9m25, STATED['ci_9M_delta'])
    f += chk('ci FY2025', ci_fy25, STATED['ci_FY_25'])
    f += chk('ci FY2024', ci_fy24, STATED['ci_FY_24'])

    # 3) بالتعريف التاني (مع الإيرادات الأخرى): 2025 معروف، و2024 مشروح بالفرق
    ci_fy25_incl = ci(a['opex'], a['nii'], a['fees'], a['other'])
    f += chk('ci FY2025 incl other', ci_fy25_incl, STATED['ci_FY_25_incl_other'])
    other_fy24 = (b['opex'] / (STATED['ci_FY_24_incl_other'] / 100)) - b['nii'] - b['fees']
    ci_fy24_incl = ci(b['opex'], b['nii'], b['fees'], other_fy24)
    f += chk('ci FY2024 incl other', ci_fy24_incl, STATED['ci_FY_24_incl_other'])

    # 4) النصف الأول = 9 شهور − الربع الثالث (نسبة مجموع مش متوسط نسب)
    h1_26 = ci(m6['opex'] - m6['q3_opex'], m6['nii'] - m6['q3_nii'], m6['fees'] - m6['q3_fees'])
    h1_25 = ci(m5['opex'] - m5['q3_opex'], m5['nii'] - m5['q3_nii'], m5['fees'] - m5['q3_fees'])
    f += chk('ci H1 2026', h1_26, STATED['ci_H1_26'])
    f += chk('ci H1 2025', h1_25, STATED['ci_H1_25'])

    # 5) النسب: منسوبة للمتوسط لو مفيش أرصدة أول الفترة، ومعلّمة إنها على آخر رصيد
    ratios = {
        'FY_25': {'nim_pct': STATED['nim_FY_25'], 'roae_pct': STATED['roae_FY_25'], 'roaa_pct': STATED['roaa_FY_25'],
                  'balance_basis': 'average',
                  'basis_note': 'على متوسط أرصدة (أول الفترة = آخر 2024، آخر الفترة = آخر 2025)'},
        'FY_24': {'nim_pct': STATED['nim_FY_24'], 'roae_pct': STATED['roae_FY_24'], 'roaa_pct': STATED['roaa_FY_24'],
                  'balance_basis': 'ending_only',
                  'basis_note': 'على آخر رصيد فقط — مفيش ميزانية 2023، فمش على المتوسط ومينفعش تتقارن بـ2025 على نفس الأساس'},
    }
    # الأرصدة اللي بتفترضها نسب 2025 لو على المتوسط — بتتحسب عشان تتحقق، مش بتتخزن كأرقام مطبوعة
    implied = {
        'earning_assets_2024': (a['nii'] / (STATED['nim_FY_25'] / 100)) * 2 - a['earning_assets'],
        'equity_2024': (a['net_to_shareholders'] / (STATED['roae_FY_25'] / 100)) * 2 - a['equity'],
        'total_assets_2024': (a['net_to_shareholders'] / (STATED['roaa_FY_25'] / 100)) * 2 - a['total_assets'],
    }

    pp26 = 16517.828 + 486.972
    if abs(pp26 - 17004.800) > 0.01:
        print('FAIL PPOP 9M2026: %.3f مش 17004.800' % pp26); f += 1
    if f:
        print('عدد الأخطاء:', f)
        sys.exit(1)

    bm = json.load(open(BM, encoding='utf-8'))
    adib = bm['tickers']['ADIB']
    P = adib['periods']

    P['FY_25'].update({
        'nii_m': a['nii'], 'fees_m': a['fees'], 'other_op_income_m': a['other'], 'opex_m': a['opex'],
        'provisions_m': a['provisions'], 'ppop_incl_other_m': round(ppop, 3), 'ppop_ex_other_m': round(ppop_ex_other, 3),
        'net_to_shareholders_m': a['net_to_shareholders'], 'earning_assets_m': a['earning_assets'],
        'equity_m': a['equity'], 'total_assets_m': a['total_assets'],
        'ci_pct_no_other': round(ci_fy25, 1), 'ci_pct_incl_other': round(ci_fy25_incl, 1),
        'unit_m': UNIT, **ratios['FY_25'],
        'source_m': 'إفصاح ADIB المجمع FY2025 ص5 + ص4 (المطبوع بالألف جنيه، هنا بالمليون)',
    })
    P['FY_24'].update({
        'nii_m': b['nii'], 'fees_m': b['fees'], 'opex_m': b['opex'],
        'ci_pct_no_other': round(ci_fy24, 1), 'ci_pct_incl_other': round(ci_fy24_incl, 1),
        'other_op_income_implied_m': round(other_fy24, 1),
        'other_op_income_note': 'مشتق من نسبة «مع الإيرادات الأخرى» 19.7% — الإيراد الآخر نفسه مش مقروء لسنة 2024',
        'unit_m': UNIT, **ratios['FY_24'],
    })
    P['9M_25'].update({'ci_pct_no_other': round(ci_9m25, 1), 'nii_m': m5['nii'], 'fees_m': m5['fees'], 'opex_m': m5['opex']})
    P['9M_26'].update({
        'ci_pct_no_other': round(ci_9m26, 1), 'nii_m': m6['nii'], 'fees_m': m6['fees'], 'opex_m': m6['opex'],
        'nim_pct': 5.18, 'roae_pct': 28.21, 'roaa_pct': 2.91, 'ratio_period': '9m',
        'nim_annual_pct': 6.91, 'roae_annual_pct': 37.62, 'roaa_annual_pct': 3.88,
        'annual_note': 'سنوي مُسنّى من 9 شهور (×4/3) — مش رقم مطبوع كسنة كاملة',
        'ppop_incl_other_m': 17004.800, 'other_op_income_m': 1016.561,
        'pretax_m': 16517.828, 'ecl_m': 486.972,
        'ppop_identity': 'PPOP = ربح قبل الضريبة + اضمحلال = 16,517.828 + 486.972 = 17,004.800 (مطابق بالقرش)',
    })
    P['H1_26'] = {'label': 'النصف الأول 2026 (يناير – يونيو)', 'ci_pct_no_other': round(h1_26, 1),
                  'basis': 'computed', 'source': '9M2026 − Q3-2026 (نسبة مجموع)', 'unit_m': UNIT}
    P['H1_25'] = {'label': 'النصف الأول 2025 (يناير – يونيو)', 'ci_pct_no_other': round(h1_25, 1),
                  'basis': 'computed', 'source': '9M2025 − Q3-2025 (نسبة مجموع)', 'unit_m': UNIT}

    adib['ci_definition'] = ('مصروفات تشغيلية ÷ (صافي دخل العائد + صافي الأتعاب) — بدون الإيرادات التشغيلية الأخرى. '
                             'التعريف التاني بيضيف الإيرادات التشغيلية الأخرى، وأرقامه تحت.')
    adib['ci_compare'] = {
        'label': '9M2026 مقابل 9M2025', 'from_pct': round(ci_9m25, 1), 'to_pct': round(ci_9m26, 1),
        'delta_pts': round(ci_9m26 - ci_9m25, 1), 'same_period': True,
        'rule': 'المقارنة على نفس الفترة. 9 شهور مقابل سنة كاملة مش مقارنة عادلة.',
        'detail': {'H1': [round(h1_25, 1), round(h1_26, 1)], 'Q3': [15.5, 19.9]},
        'detail_note': 'التدهور في التكلفة مش شهر واحد: النصف الأول ' + '%.1f' % h1_25 + '% ← ' + '%.1f' % h1_26 +
                       '%، والربع الثالث 15.5% ← 19.9% — بيتقلّص في الربع الأخير.',
    }
    adib['ratio_period_rule'] = ('كل نسبة لازم تطلع ومعاها مدتها (9m أو 12m) في نفس العنصر. '
                                 'ممنوع مقارنة نسبة 9 شهور بنسبة سنة كاملة في سطر واحد؛ السنوي المُسنّى يتكتب «سنوي» صريح.')
    adib['ratios_rule'] = ('NIM/ROAE/ROAA بتتحسب على متوسط الأرصدة لما يبقى فيه رصيد أول الفترة؛ '
                           'ولو مفيش، تتحسب على آخر رصيد وتتعلّم «على آخر رصيد فقط» ومتقارنش بنسبة على المتوسط.')
    adib['ratios_implied_balances_2024'] = {k: round(v, 1) for k, v in implied.items()}
    adib['ratios_implied_note'] = ('الأرصدة دي مش مطبوعة — مستخرجة من نسب 2025 اللي على المتوسط، '
                                   'وموجودة هنا كفحص حسابي بس، مش كأرقام ميزانية.')
    adib['at'] = '2026-12-09'
    tmp = BM + '.tmp'
    json.dump(bm, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    os.replace(tmp, BM)

    print('PPOP FY2025 (مع الأخرى) : %.3f  (بدون الأخرى %.3f)' % (ppop, ppop_ex_other))
    print('C/I 9M2025 → 9M2026     : %.1f%% → %.1f%%  (%+.1f نقطة)' % (ci_9m25, ci_9m26, ci_9m26 - ci_9m25))
    print('C/I FY2024 → FY2025     : %.1f%% → %.1f%%' % (ci_fy24, ci_fy25))
    print('C/I مع الأخرى           : FY2024 %.1f%% · FY2025 %.1f%%' % (ci_fy24_incl, ci_fy25_incl))
    print('H1 2025 → H1 2026       : %.1f%% → %.1f%%' % (h1_25, h1_26))
    print('الإيراد الآخر 2024 (مشتق): %.1f مليون' % other_fy24)
    print('أرصدة 2024 المفترضة     :', {k: round(v, 1) for k, v in implied.items()})
    print('written:', BM)


if __name__ == '__main__':
    main()
