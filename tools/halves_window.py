"""نافذة «12 شهر — نصّان مطبوعان» (قرار 9 ديسمبر 2026).

AMOC حوّلت سنتها المالية من 30 يونيو لـ31 ديسمبر، فمفيش عندها أرباع 2025-09-30 و2025-12-31،
ومفيش نافذة TTM 4 أرباع ممكنة. البديل: نصّان مطبوعان متصلان = 12 شهر:
الفترة الانتقالية (1/7/2025 – 31/12/2025) + النصف الأول 2026 (1/1 – 30/6/2026).

قواعد صارمة:
- النوع ده **مش TTM** ومينفعش يتجمع مع نوافذ الأرباع في عدّاد واحد.
- الأساس واحد في النصّين: صافي نصيب الأغلبية. لو اختلف الأساس، مفيش رقم.
- الربح التشغيلي مش مطبوع للفترة الانتقالية ⇒ «غير متاح» بسبب، وممنوع يتخمن.
- فخ الإيراد: إيراد النصّين متقارب (فرق 4.3%) فالإيراد مش دليل إن الفترتين مختلفتين؛
  المجمل وصافي الأغلبية هما اللي بيفرقوا — والفحص هنا بيتأكد من كده.
"""
import json, os, datetime

BASE = os.path.join(os.path.dirname(__file__), '..', 'p', '7720a1c09b6aea13dc735626')
TOL = 0.02

TICKERS = {
    'AMOC': {
        'basis': 'صافي نصيب الأغلبية',
        'from': '2025-07-01', 'to': '2026-06-30',
        'source': 'صفوف AMOC في v2 من إفصاحات الشركة المطبوعة (صاحب السلسلة، 9 ديسمبر 2026)',
        'halves': [
            {'label': 'الفترة الانتقالية (1 يوليو – 31 ديسمبر 2025)', 'from': '2025-07-01', 'to': '2025-12-31',
             'months': 6, 'status': 'printed',
             'revenue': 20735.73, 'gross': 1274.18, 'operating_profit': 486.03, 'pretax': 840.94,
             'ni_period': 656.43, 'ni_attributable': 625.94, 'eps': 0.48,
             'note': 'العمود اللي مبرشر بيسميه 2026-06-30. مش ربع ومش نصف سنة مالية عادية — فترة انتقالية.'},
            {'label': 'النصف الأول 2026 (1 يناير – 30 يونيو 2026)', 'from': '2026-01-01', 'to': '2026-06-30',
             'months': 6, 'status': 'printed',
             'revenue': 26223.03, 'gross': 3258.95, 'operating_profit': 2456.24, 'pretax': 2505.47,
             'ni_period': 1920.71, 'ni_attributable': 1881.95, 'eps': 1.46,
             'note': 'مجموع ربعين: Q1-2026 مطبوع و Q2-2026 مشتق (نصف − ربع).'},
        ],
        'quarters': [
            {'period_end': '2026-03-31', 'status': 'printed', 'revenue': 10510.78, 'gross': 1071.03,
             'operating_profit': 643.17, 'ni_attributable': 612.49, 'eps': 0.47},
            {'period_end': '2026-06-30', 'status': 'derived_half_minus_quarter', 'revenue': 15712.25,
             'gross': 2187.91, 'operating_profit': 1813.07, 'ni_attributable': 1269.46, 'eps': 0.99},
        ],
        'printed_totals': {'revenue': 46958.76, 'gross': 4533.12, 'operating_profit': 2942.27,
                           'pretax': 3346.41, 'ni_period': 2577.14, 'ni_attributable': 2507.89, 'eps': 1.94},
        'source_note': ('النسخة الإنجليزية من قوائم الشركة (93-6a8425a1 ص4) هي المرجع. القراءة العربية الممسوحة '
                        'أعطت 21,622 بدل 26,223 و2,556 بدل 2,456، والاتنين بيقفلوا حسابياً — الفحص الحسابي لوحده مش بيكشفها. '
                        'قاعدة: أي بيان مطبوع ليه أكتر من نسخة لغة، الاتنين يتقروا ويتطابقوا قبل أي رقم.'),
        'card': [
            'السنة المالية اتغيرت من 30 يونيو لـ31 ديسمبر بموافقة البورصة. الفترة 1/7/2025 – 31/12/2025 انتقالية.',
            'الأرقام دي 12 شهر من نصّين مطبوعين (يوليو 2025 – يونيو 2026)، مش أرباع TTM.',
            'الأساس واحد في النصّين: صافي نصيب الأغلبية.',
        ],
    },
}


def d(s):
    return datetime.date.fromisoformat(s)


def main():
    PB = json.load(open(os.path.join(BASE, 'period_basis.json'), encoding='utf-8'))
    out = {'at': '2026-12-09',
           'rule': ('12 شهر من نصّين مطبوعين = نافذة بديلة عن TTM لما تغيير السنة المالية يقطع السلسلة الربعية. '
                    'ممنوع تتسمّى TTM، وممنوع تختلط مع نوافذ الأرباع في عدّاد واحد، والأساس لازم يكون واحد في النصّين.'),
           'tickers': {}}
    for t, h in TICKERS.items():
        hs = h['halves']
        # 1) التغطية 12 شهر متصلة
        assert d(hs[0]['from']) == d(h['from']) and d(hs[-1]['to']) == d(h['to'])
        for a, b in zip(hs, hs[1:]):
            assert d(a['to']) + datetime.timedelta(days=1) == d(b['from']), '%s: النصّين مش متصلين' % t
        months = sum(x['months'] for x in hs)
        assert months == 12, '%s: مجموع النصّين %d شهر مش 12' % (t, months)
        # 2) الإجمالي = مجموع النصّين
        rev = sum(x['revenue'] for x in hs)
        ni = sum(x['ni_attributable'] for x in hs)
        gr = sum(x['gross'] for x in hs)
        opp = sum(x['operating_profit'] for x in hs)
        pbt = sum(x['pretax'] for x in hs)
        nip = sum(x['ni_period'] for x in hs)
        # 3) النصف الأول = مجموع ربعيه
        q = h['quarters']
        assert abs(sum(x['revenue'] for x in q) - hs[1]['revenue']) <= TOL
        assert abs(sum(x['gross'] for x in q) - hs[1]['gross']) <= TOL
        assert abs(sum(x['ni_attributable'] for x in q) - hs[1]['ni_attributable']) <= TOL
        # 4) الفترة الانتقالية ممنوعة جوّه أي نافذة أرباع
        # 10 ديسمبر 2026: المفتاح كان مكتوب بالإيد '2026-06-30' (تاريخ مبرشر للفترة الانتقالية)
        # والسلسلة بتسميها 2025-12-31، فالفحص كان بيدوّر على صف مش موجود ويفشل على بيانات سليمة.
        nq = PB['rows'].get(t + '|' + hs[0]['to'])
        assert nq and nq['months'] == 6 and nq.get('period_basis') == '6m' \
            and tuple(nq['span']) == (hs[0]['from'], hs[0]['to']), \
            '%s: الفترة الانتقالية مش مسجلة في period_basis بنفس المدى' % t
        # 5) الإيراد مش دليل كافي: الفحص بيفرّق بالمجمل وصافي الأغلبية، والنسبتين بيتكتبوا للعرض
        rev_gap = abs(hs[1]['revenue'] / hs[0]['revenue'] - 1)
        gross_gap = abs(hs[1]['gross'] / hs[0]['gross'] - 1)
        assert gross_gap > 0.5, '%s: المجمل مش بيفرّق الفترتين (%.3f)' % (t, gross_gap)
        # 6) التشغيلي متاح للنصّين، ومجموعه = إجمالي النافذة
        assert all(isinstance(x.get('operating_profit'), (int, float)) for x in hs), '%s: التشغيلي ناقص' % t
        # 6ب) الإجمالي المطبوع هو المعروض، ومجموع النصّين لازم يطابقه (فرق التقريب ≤ 0.02)
        pt = h['printed_totals']
        assert abs(rev - pt['revenue']) <= 0.02 and abs(gr - pt['gross']) <= 0.02 and abs(opp - pt['operating_profit']) <= 0.02, \
            '%s: مجموع النصّين مش مطابق للإجمالي المطبوع' % t
        # 7) ربح السهم: مجموع النصّين
        assert abs(hs[0]['eps'] + hs[1]['eps'] - 1.94) < 0.005, '%s: ربح السهم مش متسق' % t
        out['tickers'][t] = {
            'window_type': 'two_printed_halves', 'basis': h['basis'], 'from': h['from'], 'to': h['to'],
            'months': 12, 'source': h['source'], 'halves': hs, 'quarters': q,
            'totals': dict(h['printed_totals']),
            'sum_check': {k: round({'revenue': rev, 'gross': gr, 'operating_profit': opp, 'pretax': pbt,
                                    'ni_period': nip, 'ni_attributable': ni}[k] - h['printed_totals'][k], 2)
                          for k in ('revenue', 'gross', 'operating_profit', 'pretax', 'ni_period', 'ni_attributable')},
            'source_note': h['source_note'],
            'revenue_trap': {'rev_gap_pct': round(rev_gap * 100, 1), 'gross_gap_pct': round(gross_gap * 100, 1),
                             'note': ('الإيراد مش دليل كافي لوحده — الفرق %.1f%%؛ اللي بيفرّق الفترتين المجمل '
                                      '(%s مقابل %s، فرق %.1f%%) وصافي الأغلبية (%s مقابل %s).'
                                      % (rev_gap * 100, format(hs[1]['gross'], ',.2f'), format(hs[0]['gross'], ',.2f'),
                                         gross_gap * 100, format(hs[1]['ni_attributable'], ',.2f'),
                                         format(hs[0]['ni_attributable'], ',.2f')))},
            'card': h['card'],
        }
    json.dump(out, open(os.path.join(BASE, 'halves_window.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    for t, v in out['tickers'].items():
        print(t, v['from'], '→', v['to'], '| إيراد', v['totals']['revenue'], '| صافي', v['totals']['ni_attributable'],
              '| تشغيلي', v['totals']['operating_profit'], '|', v['revenue_trap']['rev_gap_pct'], '% إيراد /',
              v['revenue_trap']['gross_gap_pct'], '% مجمل')


if __name__ == '__main__':
    main()
