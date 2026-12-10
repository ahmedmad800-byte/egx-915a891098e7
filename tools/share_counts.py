# -*- coding: utf-8 -*-
"""سجل عدد الأسهم + القيمة السوقية المحسوبة (قرار 10 ديسمبر 2026).

قواعد:
1. القيمة السوقية تتُحسب: سعر الجلسة × عدد الأسهم القائمة، والاتنين بنفس الجلسة. ممنوع استيرادها.
2. العدد: القائمة (outstanding) بتاريخها، من البيان. الوزني مينفعش يدخل قيمة سوقية — بيستخدم بس
   لإعادة إنتاج EPS مطبوع.
3. القيمة السوقية الموردة (market.json) تفضل فحص: اختلاف > 2% ⇒ «عدد الأسهم ممكن يكون قديم» في
   قائمة جودة البيانات، بالاسم والعددين.
4. ADIB: مفيش ملاحظة EPS أصلًا ⇒ EPS المطبوع بتاعه مينفعش يبقى فحص لأي حاجة.
"""
import json, os, csv
BASE = os.path.join(os.path.dirname(__file__), '..', 'p', '7720a1c09b6aea13dc735626')
TOL = 0.02
# مصدر تاني للعدد (قرار 10 ديسمبر 2026): لو مصدرين للعدد المفروض يتفقوا واختلفوا > 10%، العدد نفسه مش موثوق
# والسهم يروح «بيانات تحت التحقق». لو اتفقوا، الخلية هي الغلط والسهم يفضل في الترتيب. الحد 10% مش 2%:
# 2% بتقيس تقريب تقرير، و10% بتقيس إن الاتنين بيتكلموا عن نفس العدد أصلًا.
SECOND_TOL = 10.0
SECOND = json.load(open(os.path.join(os.path.dirname(__file__), 'count_second.json'), encoding='utf-8'))['tickers']

# العدد المطبوع: kind = outstanding | weighted_average | issued_and_paid_up
PRINTED = {
    'ADIB': [{'asof': '2025-12-31', 'shares_m': 1200.0, 'kind': 'outstanding', 'note': 'مطبوع في ملاحظة EPS'},
             {'asof': '2026-09-30', 'shares_m': 1500.0, 'kind': 'outstanding', 'note': 'مطبوع في ملاحظة EPS'}],
    'LCSW': [{'asof': '2026-09-30', 'shares_m': 80.0, 'kind': 'outstanding', 'note': '80,000,000 — «عدد الأسهم القائمة خلال الفترة»، ثابت على أربع أعمدة'}],
    'ISPH': [{'asof': '2026-09-30', 'shares_m': 1008.0, 'kind': 'weighted_average', 'note': 'متوسط وزني (ملاحظات 23 و30) — مينفعش يدخل قيمة سوقية'}],
    # ORAS: عدد قائم مطبوع - ملاحظة 15 من القوائم المجمعة 30/06/2026، صفحة 25. أسهم بقيمة اسمية دولار،
    # مدفوعة بالكامل، نفس العدد في 1 يناير وآخر الفترة وعمود 31/12/2025 المقارن. وربحية السهم المطبوعة
    # بتتعاد من العدد ده في الأربع أعمدة (115.3/110.243935 = 1.046 مقابل مطبوع 1.05).
    # VLMRA: العدد المُصدر من ملاحظة رأس المال في القوائم المجمعة - 295,807,387.75 دولار رأس مال مُصدر
    # بقيمة اسمية 25 سنت، بعد منحة 5% (56,344,264 سهم) معتمدة 8/4/2025 ومسجلة 25/6/2025، ومفيش تغيير بعدها.
    # المتوسط الوزني 1,174.5 أقل بسبب أسهم خزينة، وبيستخدم بس لإعادة إنتاج EPS مطبوع.
    # FAIT: العدد المُصدر من ملاحظة رأس المال 29 ص52 في القوائم - رأس مال مدفوع 7,214,428 ألف جنيه بقيمة
    # اسمية دولار أمريكي واحد للسهم، 637,845,023 سهم، ثابت خلال الفترة، وأسهم خزينة غير مؤثرة.
    # العدد اللي كان مستخدم 225.91 جه من قيمة المورّد السوقية ÷ سعره، وكان ناقص 2.82 مرة.
    'FAIT': [{'asof': '2026-06-30', 'shares_m': 637.845023, 'kind': 'outstanding',
              'note': 'ملاحظة رأس المال 29 ص52 — قيمة اسمية دولار واحد للسهم، والعدد ثابت خلال الفترة'}],
    'VLMRA': [{'asof': '2025-06-25', 'shares_m': 1183.229551, 'kind': 'outstanding',
               'note': 'ملاحظة رأس المال، قوائم مجمعة: رأس مال مُصدر 295,807,387.75 دولار / 0.25 = 1,183.23م سهم بعد منحة 5%'}],
    'ORAS': [{'asof': '2026-06-30', 'shares_m': 110.243935, 'kind': 'outstanding',
              'note': 'ملاحظة 15، قوائم مجمعة 30/06/2026 ص25 — عدد قائم، والأربع أعمدة بتتعاد منه'}],
}
NUMERATOR = {
    'ADIB': {'basis': 'none', 'why': 'مفيش ملاحظة EPS أصلًا — EPS المطبوع بتاعه مينفعش يبقى فحص لأي حاجة'},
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
    out = {'at': last, 'session': last, 'rule': 'قيمة سوقية = سعر الجلسة × العدد القائم؛ الموردة فحص بحد 2%.',
           'tickers': {}, 'flags': []}
    for t in sorted(rows):
        v = rows[t]
        printed = PRINTED.get(t) or []
        out_l = [p for p in printed if p['kind'] == 'outstanding']
        last_p = out_l[-1] if out_l else None
        count, csrc, casof = None, None, None
        if last_p:
            count, csrc, casof = last_p['shares_m'], 'printed_outstanding', last_p['asof']
        elif v['cap_vendor'] and v['close_vendor']:
            count, csrc, casof = round(v['cap_vendor'] / v['close_vendor'], 2), 'vendor_cap_implied', mk['asof']
        p = px.get(t)
        cap_ours = round(p * count, 2) if (p and count) else None
        # الفحص على العدد مش على السعر: الموردة ÷ إغلاق الجلسة الموردة = العدد اللي ورا القيمة السوقية.
        # مقارنة القيمة الموردة بقيمتنا بسعر النهارده بتقيس حركة السعر، مش العدد (POUL −2.25% = حركة السعر وخلاص).
        diff = None
        if count and v['cap_vendor'] and v['close_vendor']:
            vcount = v['cap_vendor'] / v['close_vendor']
            diff = round((count / vcount - 1) * 100, 2)
            if abs(diff) > TOL * 100:
                out['flags'].append({'ticker': t, 'why': 'عدد الأسهم ممكن يكون قديم', 'ours_cap': cap_ours,
                                     'vendor_cap': v['cap_vendor'], 'vendor_count_m': round(vcount, 2), 'diff_pct': diff,
                                     'count_m': count, 'count_asof': casof, 'count_src': csrc})
        sec = SECOND.get(t)
        sec_pct = round((count / sec['count_m'] - 1) * 100, 2) if (sec and count) else None
        out['tickers'][t] = {'price': p, 'price_session': last, 'count_m': count, 'count_asof': casof,
                             'count_src': csrc, 'cap_ours': cap_ours, 'cap_vendor': v['cap_vendor'],
                             'vendor_session': mk['asof'], 'count_vs_vendor_pct': diff,
                             'printed': printed, 'eps_note_numerator': (NUMERATOR.get(t) or {}).get('basis', 'unknown'),
                             'eps_note_why': (NUMERATOR.get(t) or {}).get('why'),
                             'count_second_m': sec['count_m'] if sec else None,
                             'count_second_src': sec['src'] if sec else None,
                             'count_second_kind': sec.get('kind') if sec else None,
                             'count_second_status': sec.get('status') if sec else None,
                             'count_second_note': sec.get('note') if sec else None,
                             'count_second_vs_count_pct': sec_pct}
    json.dump(out, open(os.path.join(BASE, 'share_counts.json'), 'w'), ensure_ascii=False, indent=1)
    print('session', last, 'tickers', len(out['tickers']), 'flags', len(out['flags']))
    print('second-source names', len(SECOND))
    for t, sec in sorted(SECOND.items()):
        c = out['tickers'].get(t, {}).get('count_m')
        pc = out['tickers'].get(t, {}).get('count_second_vs_count_pct')
        if c is None:
            print('  ', t, 'no trusted count'); continue
        verdict = 'contradicted' if (pc is not None and abs(pc) > SECOND_TOL) else 'agrees'
        print('  SEC', t, 'trusted', c, '| second', sec['count_m'], '|', pc, '%', '->', verdict)
    for f in out['flags'][:10]:
        print('  FLAG', f['ticker'], 'our count', f['count_m'], f['count_asof'], '| vendor-implied', f['vendor_count_m'], '|', f['diff_pct'], '%')

if __name__ == '__main__':
    main()
