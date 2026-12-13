# -*- coding: utf-8 -*-
"""سجل عدد الأسهم + القيمة السوقية المحسوبة (قرار 10 ديسمبر 2026، نسخة العددين).

قواعد:
1. القيمة السوقية تتُحسب: سعر الجلسة × العدد المُصدر، والاتنين بنفس الجلسة. ممنوع استيرادها.
2. عددان لكل سهم، وكل واحد بيسأل سؤال مختلف:
   - المُصدر (issued): ده اللي السوق بيقيّم عليه ⇒ القيمة السوقية.
   - المتوسط الوزني (weighted average): ده اللي EPS المطبوع اتضرب عليه ⇒ القسمة في EPS بتاعنا.
   الفرق بينهم ممكن يكون 0.7% (VLMRA) أو صفر (SAUD)، وممكن يكون أكبر، فمينفعش عدد واحد للاتنين.
3. لما المتوسط الوزني مش مطبوع، EPS بيستخدم المُصدر وبيقول كده على الشاشة — مفيش سكوت.
4. القيمة السوقية الموردة (market.json) تفضل فحص: اختلاف > 2% ⇒ سطر في قائمة جودة البيانات.
"""
import json, os, csv
BASE = os.path.join(os.path.dirname(__file__), '..', 'p', '7720a1c09b6aea13dc735626')
TOL = 0.02
SECOND_TOL = 10.0
SECOND = json.load(open(os.path.join(os.path.dirname(__file__), 'count_second.json'), encoding='utf-8'))['tickers']

# الأعداد المطبوعة من البيان: issued_m = المُصدر (للقيمة السوقية)، wa_m = المتوسط الوزني (للـEPS).
# كل صف بيقول مرجعه. اللي مالوش صف هنا عدده من المورّد ومعلّم.
PRINTED = {
    # EFIH: قيد أسهم زيادة رأس المال المصدر والمدفوع بالمبادلة (استحواذ على 99.32% من «تمويلي»)
    # — لجنة القيد 13/12/2026 خبر 299392: 146,082,338 سهم × 0.5 ج، والمقيد من افتتاح 14/12/2026.
    # العدد قبل قيد زيادة المبادلة — مستخرج من القيمة الموردة (80,080.0 ÷ إقفال 09/12 = 3,466.666667م)،
    # وبيفضل هو عدد السقف لحد جلسة 13/12، وهو نفسه مقام EPS لفترات ما قبل 14/12/2026.
    'EFIH': [{'asof': '2026-12-09', 'issued_m': 3466.666667,
              'note': 'العدد قبل قيد زيادة المبادلة — مستخرج من القيمة السوقية الموردة ÷ إقفال 09/12 (80,080.0 ÷ 23.10)'},
             {'asof': '2026-12-14', 'issued_m': 3612.749005,
              'note': 'قيد أسهم زيادة بالمبادلة (لجنة القيد 13/12/2026، خبر 299392) — 146,082,338 سهم، والمقيد من 14/12/2026'}],
    'ADIB': [{'asof': '2025-12-31', 'issued_m': 1200.0, 'note': 'مطبوع في ملاحظة EPS'},
             {'asof': '2026-09-30', 'issued_m': 1500.0, 'note': 'مطبوع في ملاحظة EPS'}],
    'LCSW': [{'asof': '2026-09-30', 'issued_m': 80.0, 'note': '80,000,000 — «عدد الأسهم القائمة خلال الفترة»، ثابت على أربع أعمدة'}],
    # ORAS: ملاحظة 15، قوائم مجمعة 30/06/2026 ص25 — عدد قائم، والأربع أعمدة بتتعاد منه.
    'ORAS': [{'asof': '2026-06-30', 'issued_m': 110.243935, 'note': 'ملاحظة 15 ص25 — عدد قائم، ربحية السهم بتتعاد منه في الأربع أعمدة'}],
    # VLMRA: ملاحظة رأس المال المجمعة ص15 — رأس مال مُصدر 295,807,387.75 دولار / 0.25 = المُصدر،
    # والمتوسط الوزني من ملاحظة الأرباح (أسهم خزينة).
    'VLMRA': [{'asof': '2025-06-25', 'issued_m': 1183.229551, 'wa_m': 1174.532098,
               'note': 'ملاحظة رأس المال ص15 (منحة 5% مسجلة 25/6/2025) · المتوسط الوزني 1,174.532098'}],
    # FAIT: ملاحظة 29 ص52 — قيمة اسمية دولار واحد، والعدد ثابت خلال الفترة. المكرر لسه غير محسوم (المجموع).
    'FAIT': [{'asof': '2026-06-30', 'issued_m': 637.845023,
              'note': 'ملاحظة 29 ص52 — قيمة اسمية دولار واحد · المجموع الربعي لسه غير متحقق'}],
    # SAUD: المُصدر = المتوسط الوزني (727,139,143). بس بسط EPS بتاعه ربح مستقل مش منسوب مجمّع،
    # وعليه خمس استقطاعات قانونية — الصف محتاج فلاج مش عدد.
    'SAUD': [{'asof': '2026-06-30', 'issued_m': 727.139143, 'wa_m': 727.139143,
              'note': 'ملاحظة 12 ص26 و26 ص40 — 5,089,974 ألف جنيه / 7 = 727.14م · بسط EPS ربح مستقل باستقطاعات قانونية'}],
    # POUL: 1,789 مليون — العدد المطبوع في ملاحظة رأس المال، وهو نفسه اللي التطبيق بيقسم عليه.
    'POUL': [{'asof': '2026-09-30', 'issued_m': 1789.35, 'wa_m': 1789.35,
              'note': 'ملاحظة رأس المال — 1,789 مليون سهم، مطبوع ومتحقق'}],
    # MFPC: متوسط وزني 2,868,140,263، وملاحظة رأس المال تتفق معاه لحد 40 ألف سهم.
    'MFPC': [{'asof': '2026-06-30', 'issued_m': 2868.140263, 'wa_m': 2868.140263,
              'note': 'متوسط وزني من ملاحظة الأرباح · ملاحظة رأس المال تتفق لحد 40 ألف سهم'}],
    # JUFO: 1,470,945,441 بعد المنحة، ومطبّق بأثر رجعي على 2025. خلايا EPS المخزنة في 2025 مضروبة
    # على عدد ما قبل المنحة فهي أعلى 25% — عيب عرض، مش عيب مكرر (المكرر بيجمع أرباح مش خلايا EPS).
    'JUFO': [{'asof': '2026-09-30', 'issued_m': 1470.945441, 'wa_m': 1470.945441,
              'note': 'العدد بعد المنحة، مطبّق بأثر رجعي على 2025 · خلايا EPS لـ2025 على عدد ما قبل المنحة (أعلى 25%)'}],
    # EFID: العدد المطبوع 1,400,027,310 — أكبر خطأ عدد لقيناه. ملاحظة رأس المال 8 ص12: رأس مال مدفوع
    # 280,005,462 جنيه بقيمة اسمية 0.20 جنيه (مكتوبة مرتين: «0.20» و«عشرين قرش» في سطر زيادة رأس المال
    # اللي فيه 140,002,731 جنيه اشترت 700,013,656 سهم بـ0.20 بالظبط). ومطابقة من اتجاه تاني: ربح نصف سنة
    # 1,515,542,650 على EPS مطبوع 1.03 = 1,471 مليون، والربع = 1,498 مليون. والمورّد 2,094.54 أعلى 50%.
    # العدد «بتاريخه»: 419,404,907 سهم خزينة اتشروا في 2022 و2023 و2025، و36,355,417 اتلغوا في تلات جلسات.
    # 10 ديسمبر 2026: لغز المورّد 2,094.54 انحل — ده عدد ما بعد منحة 29/9/2026، مش خطأ مورّد.
    # المنحة التانية (0.5 لكل سهم، انفصال 29/9/2026): رأس المال 280,005,462.4 ← 418,907,576.4 جنيه،
    # 694,510,570 سهم مجاني بعد استبعاد 11,006,173 سهم خزينة. 418,907,576.4 / 0.20 = 2,094,537,882.
    # تحقق مستقل: المورّد بيستنتج 2,094.54 من قيمته السوقية ÷ سعره — مطابق للقرش.
    'EFID': [{'asof': '2026-09-29', 'issued_m': 2094.537882, 'wa_m': 2094.537882,
              'note': 'منحة 0.5 لكل سهم انفصالها 29/9/2026 (إفصاح 14/9/2026): 418,907,576.4 جنيه / 0.20 = 2,094,537,882 · مطابق لعدد المورّد المستنتج 2,094.54 · المنحة الأولى 1:1 في 2025 (140,002,731 ← 280,005,462) داخل في الرقم ده'},
             {'asof': '2026-06-30', 'issued_m': 1400.02731,
              'note': 'ملاحظة رأس المال 8 ص12 — 280,005,462 جنيه / 0.20 · مطابق من EPS مطبوع 1.03 على ربح 1,515,542,650 · فيه سجل خزينة وإلغاء، فده عدد بتاريخه'}],
    # ISPH: العدد المطبوع 1,008,000,000 — المورّد 1,120,000,000 أعلى 11.1%.
    'ISPH': [{'asof': '2026-09-30', 'issued_m': 1008.0,
              'note': 'ملاحظة عدد الأسهم — 1,008,000,000 · المورّد 1,120,000,000 أعلى 11.1%'}],
    # SWDY: المُصدر 2,140,777,876 ناقص 1,422,160 سهم عمال غير مخصصة = المتوسط الوزني.
    'SWDY': [{'asof': '2026-06-30', 'issued_m': 2140.777876, 'wa_m': 2139.355716,
              'note': 'ملاحظة 38 ص42 — المُصدر ناقص 1,422,160 سهم عمال غير مخصصة'}],
    # TMGH / RMDA: المتوسط الوزني مطبوع والمُصدر مش في الملاحظة ⇒ القيمة السوقية على المتوسط الوزني ومعلّم.
    'TMGH': [{'asof': '2026-06-30', 'wa_m': 2060.653786, 'note': 'ملاحظة 38 ص49 — متوسط وزني، والمُصدر مش في الملاحظة'}],
    'RMDA': [{'asof': '2026-06-30', 'wa_m': 2001.367389, 'diluted_m': 2021.465552,
              'note': 'ملاحظة 30 ص29 — متوسط وزني · المخفف 2,021,465,552 بعد 20,098,163 خيار عمال'}],
}
# أسماء موقوفة بقرار: العدد مش محسوم (أكتر من عدد مرشح) أو المدخل لسه غير متحقق.
# فاضي دلوقتي: ISPH اتقرأ عدده (1,008,000,000) وFAIT اتأكد مجموع أرباعه (10,256.31).
# اللي بيفضل في القايمة لازم يكون عنده سبب مكتوب، مش رقم مرشح.
HELD = {}
NUMERATOR = {
    'ADIB': {'basis': 'none', 'why': 'مفيش ملاحظة EPS أصلًا — EPS المطبوع بتاعه مينفعش يبقى فحص لأي حاجة'},
    'SAUD': {'basis': 'standalone', 'why': 'بسط EPS ربح مستقل باستقطاعات قانونية، مش الربح المنسوب المجمّع'},
}


def main():
    mk = json.load(open(os.path.join(BASE, 'market.json'), encoding='utf-8'))
    pr = json.load(open(os.path.join(BASE, 'prices.json'), encoding='utf-8'))['days']
    last = sorted(pr)[-1]
    px = {t: v['c'] for t, v in pr[last]['s'].items()}
    rows = {}
    for r in mk['rows']:
        if len(r) > 5:
            rows[r[0]] = {'close_vendor': r[3], 'cap_vendor': r[5]}
    out = {'at': last, 'session': last,
           'rule': 'قيمة سوقية = سعر الجلسة × العدد المُصدر؛ EPS = الربح ÷ المتوسط الوزني. الموردة فحص بحد 2%.',
           'tickers': {}, 'flags': [], 'held': HELD}
    for t in sorted(rows):
        v = rows[t]
        printed = PRINTED.get(t) or []
        # الأحدث بالتاريخ هو المستخدم — ترتيب السطور في السجل مالوش معنى (قرار 10 ديسمبر 2026).
        # فحص تاريخ السريان (13 ديسمبر 2026): العدد لا يُستخدم قبل تاريخ سريانه — السقف يفضل على
        # العدد القديم لحد جلسة سريانه، والعدد الجديد بيتسجل في count_next_* للعرض والتنبيه.
        _due = [r for r in printed if r['asof'] <= last]
        _nxt = sorted([r for r in printed if r['asof'] > last], key=lambda r: r['asof'])
        p = max(_due, key=lambda r: r['asof']) if _due else None
        issued = p.get('issued_m') if p else None
        wa = p.get('wa_m') if p else None
        count, csrc, casof, basis = None, None, None, None
        if issued:
            count, csrc, casof, basis = issued, 'printed_issued', p['asof'], 'issued'
        elif wa:
            count, csrc, casof, basis = wa, 'printed_weighted_average', p['asof'], 'wa_fallback'
        elif v['cap_vendor'] and v['close_vendor']:
            count, csrc, casof, basis = round(v['cap_vendor'] / v['close_vendor'], 2), 'vendor_cap_implied', mk['asof'], 'vendor'
        price = px.get(t)
        cap_ours = round(price * count, 2) if (price and count) else None
        diff = None
        if count and v['cap_vendor'] and v['close_vendor']:
            vcount = v['cap_vendor'] / v['close_vendor']
            diff = round((count / vcount - 1) * 100, 2)
            if abs(diff) > TOL * 100:
                out['flags'].append({'ticker': t, 'why': 'العدد المستخدم مختلف عن عدد المورّد', 'ours_cap': cap_ours,
                                     'vendor_cap': v['cap_vendor'], 'vendor_count_m': round(vcount, 2), 'diff_pct': diff,
                                     'count_m': count, 'count_asof': casof, 'count_src': csrc})
        sec = SECOND.get(t)
        sec_pct = round((count / sec['count_m'] - 1) * 100, 2) if (sec and count) else None
        wa_vs_issued = round((wa / issued - 1) * 100, 2) if (wa and issued) else None
        out['tickers'][t] = {'price': price, 'price_session': last,
                             'count_m': count, 'count_asof': casof, 'count_src': csrc, 'count_basis': basis,
                             'count_issued_m': issued, 'count_wa_m': wa, 'count_wa_vs_issued_pct': wa_vs_issued,
                             'cap_ours': cap_ours, 'cap_vendor': v['cap_vendor'], 'vendor_session': mk['asof'],
                             'count_vs_vendor_pct': diff, 'printed': printed,
                             'eps_note_numerator': (NUMERATOR.get(t) or {}).get('basis', 'unknown'),
                             'eps_note_why': (NUMERATOR.get(t) or {}).get('why'),
                             'count_second_m': sec['count_m'] if sec else None,
                             'count_second_src': sec['src'] if sec else None,
                             'count_second_kind': sec.get('kind') if sec else None,
                             'count_second_status': sec.get('status') if sec else None,
                             'count_second_note': sec.get('note') if sec else None,
                             'count_second_vs_count_pct': sec_pct,
                             'count_next_m': _nxt[0].get('issued_m') if _nxt else None,
                             'count_next_from': _nxt[0].get('asof') if _nxt else None,
                             'count_next_note': _nxt[0].get('note') if _nxt else None,
                             'held_why': HELD.get(t)}
    json.dump(out, open(os.path.join(BASE, 'share_counts.json'), 'w'), ensure_ascii=False, indent=1)
    print('session', last, 'tickers', len(out['tickers']), 'flags', len(out['flags']))
    two = [(t, d['count_issued_m'], d['count_wa_m'], d['count_wa_vs_issued_pct']) for t, d in out['tickers'].items() if d['count_wa_m']]
    print('two-count names:', len(two))
    for x in two:
        print('  ', x)
    print('held:', list(HELD))


if __name__ == '__main__':
    main()
